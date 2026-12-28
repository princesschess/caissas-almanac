"""Backup, integrity checks, and rollback for the local Chessopedia store."""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from chessopedia import __version__ as APP_VERSION
from chessopedia.db import connect, init_schema, load_seed, replace_entries
from chessopedia.paths import PathSafetyError, safe_join
from chessopedia.storage import load_manifest, sha256_file, verify_manifest, write_manifest

BACKUP_SCHEMA_VERSION = 3
LEGACY_BACKUP_SCHEMA_VERSION = 1
PREVIOUS_BACKUP_SCHEMA_VERSION = 2
SUPPORTED_BACKUP_SCHEMA_VERSIONS = (
    LEGACY_BACKUP_SCHEMA_VERSION,
    PREVIOUS_BACKUP_SCHEMA_VERSION,
    BACKUP_SCHEMA_VERSION,
)
PREFERENCE_KEYS = (
    "chessopedia-text",
    "chessopedia-board-theme",
    "chessopedia-piece-set",
    "chessopedia-board-size",
)
TEXT_SIZES = ("normal", "large")
BOARD_THEMES = ("slate", "walnut", "green", "contrast")
PIECE_SETS = ("classic", "bold", "editorial")
BOARD_MIN = 280
BOARD_MAX = 640


class IntegrityError(RuntimeError):
    """Raised when the local store fails an integrity check."""


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_preferences(raw: Any) -> dict[str, str]:
    prefs: dict[str, str] = {}
    if not isinstance(raw, dict):
        return prefs
    text = raw.get("chessopedia-text")
    if text is not None and str(text) in TEXT_SIZES:
        prefs["chessopedia-text"] = str(text)
    theme = raw.get("chessopedia-board-theme")
    if theme is not None and str(theme) in BOARD_THEMES:
        prefs["chessopedia-board-theme"] = str(theme)
    pieces = raw.get("chessopedia-piece-set")
    if pieces is not None and str(pieces) in PIECE_SETS:
        prefs["chessopedia-piece-set"] = str(pieces)
    size_raw = raw.get("chessopedia-board-size")
    if size_raw is not None and size_raw != "":
        try:
            size = float(size_raw)
        except (TypeError, ValueError):
            size = None
        if size is not None and size.is_integer() and BOARD_MIN <= int(size) <= BOARD_MAX:
            prefs["chessopedia-board-size"] = str(int(size))
    return prefs


def preferences_checksum(preferences: dict[str, str] | None) -> str:
    canonical = json.dumps(
        normalize_preferences(preferences or {}),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def sqlite_backup(source_db: Path, dest_db: Path) -> None:
    """Copy a live SQLite database with the online backup API, including WAL pages."""
    dest_db.parent.mkdir(parents=True, exist_ok=True)
    if dest_db.exists():
        dest_db.unlink()
    source = sqlite3.connect(str(source_db))
    dest = sqlite3.connect(str(dest_db))
    try:
        source.backup(dest)
        dest.commit()
    finally:
        dest.close()
        source.close()


def sqlite_integrity_ok(db_path: Path) -> bool:
    if not db_path.is_file():
        return False
    try:
        conn = sqlite3.connect(str(db_path))
    except sqlite3.Error:
        return False
    try:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        return bool(row) and row[0] == "ok"
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def _iter_asset_files(assets_root: Path) -> list[Path]:
    if not assets_root.is_dir():
        return []
    files = [path for path in assets_root.rglob("*") if path.is_file()]
    files.sort()
    return files


def _relative_asset_key(assets_root: Path, path: Path) -> str:
    return "assets/" + path.relative_to(assets_root).as_posix()


def build_file_manifest(backup_dir: Path) -> dict[str, dict[str, Any]]:
    files: dict[str, dict[str, Any]] = {}
    for name in ("chessopedia.sqlite", "manifest.json"):
        path = backup_dir / name
        if path.is_file():
            files[name] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
    assets_root = backup_dir / "assets"
    for path in _iter_asset_files(assets_root):
        key = _relative_asset_key(assets_root, path)
        files[key] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
    imports_root = backup_dir / "imports"
    if imports_root.is_dir():
        for path in _iter_asset_files(imports_root):
            key = "imports/" + path.relative_to(imports_root).as_posix()
            files[key] = {"sha256": sha256_file(path), "bytes": path.stat().st_size}
    return files


def write_backup_metadata(
    backup_dir: Path,
    *,
    preferences: dict[str, str] | None = None,
    source: str = "",
) -> dict[str, Any]:
    payload = {
        "schema_version": BACKUP_SCHEMA_VERSION,
        "app_version": APP_VERSION,
        "created_at": utc_now_iso(),
        "created_utc": utc_stamp(),
        "preferences": normalize_preferences(preferences or {}),
        "preferences_sha256": preferences_checksum(preferences or {}),
        "files": build_file_manifest(backup_dir),
        "offline": True,
        "source": source,
    }
    (backup_dir / "backup.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def _cleanup_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def _unique_backup_dir(backup_root: Path) -> Path:
    stamp = utc_stamp()
    dest = safe_join(backup_root, f"backup-{stamp}")
    suffix = 1
    while dest.exists():
        dest = safe_join(backup_root, f"backup-{stamp}-{suffix}")
        suffix += 1
    dest.mkdir(parents=True, exist_ok=False)
    return dest


def _copy_backup_payload(
    dest: Path,
    *,
    db_path: Path,
    manifest_path: Path,
    assets_path: Path,
) -> None:
    if db_path.exists():
        sqlite_backup(db_path, dest / "chessopedia.sqlite")
    if manifest_path.exists():
        shutil.copy2(manifest_path, dest / "manifest.json")
    if assets_path.exists():
        shutil.copytree(assets_path, dest / "assets")


def _copy_imports(dest: Path, runtime_root: Path) -> None:
    source = runtime_root / "imports"
    if source.is_dir():
        shutil.copytree(source, dest / "imports")


def validate_backup(backup_dir: Path) -> dict[str, Any]:
    """Validate backup metadata, checksums, sizes, and SQLite integrity."""
    backup_dir = Path(backup_dir)
    meta_path = backup_dir / "backup.json"
    if not meta_path.is_file():
        raise IntegrityError("backup.json is missing")
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IntegrityError(f"backup.json could not be parsed: {exc}") from exc
    if not isinstance(meta, dict):
        raise IntegrityError("backup.json must contain an object")
    version = meta.get("schema_version")
    if version not in SUPPORTED_BACKUP_SCHEMA_VERSIONS:
        raise IntegrityError(f"unsupported backup schema_version {version!r}")
    files = meta.get("files")
    if not isinstance(files, dict) or not files:
        raise IntegrityError("backup.json is missing the files manifest")
    if "chessopedia.sqlite" not in files:
        raise IntegrityError("backup is missing chessopedia.sqlite")
    for relative, record in files.items():
        if not isinstance(record, dict):
            raise IntegrityError(f"invalid file record for {relative}")
        try:
            path = safe_join(backup_dir, *str(relative).split("/"))
        except PathSafetyError as exc:
            raise IntegrityError(f"backup path rejected: {relative}") from exc
        if not path.is_file():
            raise IntegrityError(f"backed-up file missing: {relative}")
        expected_hash = str(record.get("sha256") or "")
        expected_bytes = record.get("bytes")
        actual_hash = sha256_file(path)
        actual_bytes = path.stat().st_size
        if actual_hash != expected_hash:
            raise IntegrityError(f"checksum mismatch for {relative}")
        if expected_bytes != actual_bytes:
            raise IntegrityError(f"size mismatch for {relative}")
    db_path = backup_dir / "chessopedia.sqlite"
    if not sqlite_integrity_ok(db_path):
        raise IntegrityError("backed-up SQLite database failed PRAGMA integrity_check")
    stored_prefs = meta.get("preferences") or {}
    if not isinstance(stored_prefs, dict):
        raise IntegrityError("backup preferences must be an object")
    expected_prefs_hash = str(meta.get("preferences_sha256") or "")
    if version in {PREVIOUS_BACKUP_SCHEMA_VERSION, BACKUP_SCHEMA_VERSION} and not expected_prefs_hash:
        raise IntegrityError("backup.json is missing preferences_sha256")
    if expected_prefs_hash:
        actual_prefs_hash = preferences_checksum(stored_prefs)
        if actual_prefs_hash != expected_prefs_hash:
            raise IntegrityError("preferences checksum mismatch")
    meta["preferences"] = normalize_preferences(stored_prefs)
    return meta


def verify_written_backup(backup_dir: Path) -> dict[str, Any]:
    return validate_backup(backup_dir)


def backup_store(
    data_root: Path,
    backup_root: Path,
    preferences: dict[str, str] | None = None,
) -> Path:
    dest = _unique_backup_dir(backup_root)
    try:
        _copy_backup_payload(
            dest,
            db_path=data_root / "chessopedia.sqlite",
            manifest_path=data_root / "manifest.json",
            assets_path=data_root / "assets",
        )
        _copy_imports(dest, data_root)
        write_backup_metadata(dest, preferences=preferences, source=str(data_root))
        verify_written_backup(dest)
        return dest
    except Exception:
        _cleanup_dir(dest)
        raise


def _runtime_manifest_and_assets(data_root: Path, runtime_root: Path) -> tuple[Path, Path]:
    manifest_path = runtime_root / "manifest.json"
    assets_path = runtime_root / "assets"
    if not manifest_path.is_file():
        manifest_path = data_root / "manifest.json"
    if not assets_path.is_dir():
        assets_path = data_root / "assets"
    return manifest_path, assets_path


def backup_runtime_store(
    data_root: Path,
    runtime_root: Path,
    backup_root: Path,
    preferences: dict[str, str] | None = None,
) -> Path:
    """Copy the live SQLite store plus manifest and assets into a verified local backup."""
    dest = _unique_backup_dir(backup_root)
    try:
        manifest_path, assets_path = _runtime_manifest_and_assets(data_root, runtime_root)
        _copy_backup_payload(
            dest,
            db_path=runtime_root / "chessopedia.sqlite",
            manifest_path=manifest_path,
            assets_path=assets_path,
        )
        _copy_imports(dest, runtime_root)
        write_backup_metadata(dest, preferences=preferences, source=str(runtime_root))
        verify_written_backup(dest)
        return dest
    except Exception:
        _cleanup_dir(dest)
        raise


def list_backups(backup_root: Path) -> list[dict[str, Any]]:
    if not backup_root.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    candidates = [path for path in backup_root.iterdir() if path.is_dir() and path.name.startswith("backup-")]
    candidates.sort(key=lambda path: path.name, reverse=True)
    for path in candidates:
        if not path.is_dir() or not path.name.startswith("backup-"):
            continue
        record = {
            "id": path.name,
            "timestamp": "",
            "schema_version": None,
            "verified": False,
        }
        try:
            meta = validate_backup(path)
            record["timestamp"] = str(meta.get("created_at") or meta.get("created_utc") or "")
            record["schema_version"] = meta.get("schema_version")
            record["verified"] = True
        except IntegrityError:
            meta_path = path / "backup.json"
            if meta_path.is_file():
                try:
                    raw = json.loads(meta_path.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        record["timestamp"] = str(raw.get("created_at") or raw.get("created_utc") or "")
                        record["schema_version"] = raw.get("schema_version")
                except (OSError, json.JSONDecodeError):
                    pass
        rows.append(record)
    return rows


def _stage_restore(backup_dir: Path, staging: Path) -> None:
    staging.mkdir(parents=True, exist_ok=False)
    sqlite_backup(backup_dir / "chessopedia.sqlite", staging / "chessopedia.sqlite")
    manifest_src = backup_dir / "manifest.json"
    assets_src = backup_dir / "assets"
    if manifest_src.is_file():
        shutil.copy2(manifest_src, staging / "manifest.json")
    if assets_src.is_dir():
        shutil.copytree(assets_src, staging / "assets")
    imports_src = backup_dir / "imports"
    if imports_src.is_dir():
        shutil.copytree(imports_src, staging / "imports")
    if not sqlite_integrity_ok(staging / "chessopedia.sqlite"):
        raise IntegrityError("staged SQLite database failed PRAGMA integrity_check")


def _move_aside(live: Path, rollback: Path) -> None:
    if live.exists():
        live.rename(rollback)


def _verify_restored_runtime(runtime_dir: Path) -> None:
    if not sqlite_integrity_ok(runtime_dir / "chessopedia.sqlite"):
        raise IntegrityError("restored SQLite database failed PRAGMA integrity_check")
    manifest_path = runtime_dir / "manifest.json"
    assets_path = runtime_dir / "assets"
    if manifest_path.is_file() and assets_path.is_dir():
        problems = verify_manifest(assets_path, load_manifest(manifest_path))
        if problems:
            raise IntegrityError("restored assets failed integrity check: " + "; ".join(problems))


def restore_store(
    backup_dir: Path,
    runtime_dir: Path,
    post_check: Any = None,
) -> dict[str, str]:
    """Validate a backup, stage restored files, then swap them into runtime_dir."""
    backup_dir = Path(backup_dir)
    runtime_dir = Path(runtime_dir)
    meta = validate_backup(backup_dir)
    runtime_dir.parent.mkdir(parents=True, exist_ok=True)
    stamp = utc_stamp()
    staging = runtime_dir.parent / f".{runtime_dir.name}.restore-{stamp}"
    rollback = runtime_dir.parent / f".{runtime_dir.name}.rollback-{stamp}"
    _cleanup_dir(staging)
    _cleanup_dir(rollback)
    try:
        _stage_restore(backup_dir, staging)
        runtime_dir.mkdir(parents=True, exist_ok=True)
        rollback.mkdir(parents=True, exist_ok=False)
        live_names = (
            "chessopedia.sqlite",
            "chessopedia.sqlite-wal",
            "chessopedia.sqlite-shm",
            "manifest.json",
            "assets",
            "imports",
        )
        moved_live: list[str] = []
        moved_new: list[str] = []
        try:
            for name in live_names:
                live = runtime_dir / name
                if live.exists():
                    _move_aside(live, rollback / name)
                    moved_live.append(name)
            for name in ("chessopedia.sqlite", "manifest.json", "assets", "imports"):
                staged = staging / name
                if staged.exists():
                    staged.rename(runtime_dir / name)
                    moved_new.append(name)
            _verify_restored_runtime(runtime_dir)
            if post_check is not None:
                post_check()
        except Exception:
            for name in moved_new:
                dest = runtime_dir / name
                if dest.is_dir():
                    shutil.rmtree(dest, ignore_errors=True)
                elif dest.exists():
                    dest.unlink()
            for name in moved_live:
                source = rollback / name
                if source.exists():
                    source.rename(runtime_dir / name)
            raise
        return dict(meta.get("preferences") or {})
    except Exception:
        _cleanup_dir(staging)
        raise
    finally:
        _cleanup_dir(staging)
        _cleanup_dir(rollback)


def check_store(data_root: Path) -> list[str]:
    problems: list[str] = []
    manifest_path = data_root / "manifest.json"
    assets_root = data_root / "assets"
    db_path = data_root / "chessopedia.sqlite"
    if not manifest_path.is_file():
        problems.append("missing manifest.json")
        return problems
    manifest = load_manifest(manifest_path)
    problems.extend(verify_manifest(assets_root, manifest))
    if not db_path.is_file():
        problems.append("missing chessopedia.sqlite")
        return problems
    conn = connect(db_path)
    try:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        if not row or row[0] != "ok":
            problems.append(f"sqlite integrity_check failed: {row}")
        fts = conn.execute(
            "SELECT count(*) FROM sqlite_master WHERE name = 'entries_fts'"
        ).fetchone()
        if not fts or fts[0] != 1:
            problems.append("FTS5 table entries_fts is missing")
    finally:
        conn.close()
    return problems


def apply_seed_with_rollback(data_root: Path, seed_path: Path, backup_root: Path) -> dict[str, Any]:
    """Replace indexed content; restore the previous store if the new seed fails checks."""
    backup_dir = backup_store(data_root, backup_root)
    db_path = data_root / "chessopedia.sqlite"
    try:
        conn = connect(db_path)
        try:
            init_schema(conn)
            seed = load_seed(seed_path)
            replace_entries(conn, seed["entries"])
        finally:
            conn.close()
        problems = check_store(data_root)
        if problems:
            raise IntegrityError("; ".join(problems))
        return {"ok": True, "backup": str(backup_dir), "problems": []}
    except Exception as exc:
        restore_store(backup_dir, data_root)
        return {
            "ok": False,
            "backup": str(backup_dir),
            "rolled_back": True,
            "error": str(exc),
        }


def write_runtime_manifest(data_root: Path, manifest: dict[str, Any]) -> None:
    write_manifest(data_root / "manifest.json", manifest)
