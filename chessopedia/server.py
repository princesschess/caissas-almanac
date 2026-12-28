"""Localhost-only HTTP server for the Chessopedia shell. No outbound network use."""

from __future__ import annotations

import json
import mimetypes
import posixpath
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from chessopedia.content import ui_payload
from chessopedia.db import (
    connect,
    get_entry,
    group_typeahead,
    list_entries,
    migrate_to_v3,
    populate_extra_search,
    read_schema_state,
    rebuild_database,
    refresh_search_index,
    schema_version_of,
    search,
)
from chessopedia.pgn_collection import MAX_IMPORT_BYTES, CollectionParseError
from chessopedia.pgn_store import (
    cancel_preview,
    cleanup_pending,
    collections_for_player,
    collections_for_tournament,
    confirm_import,
    game_payload,
    list_collections,
    load_bundled_collections,
    player_playlist,
    preview_import,
    sidecar_for_ids,
    tournament_playlist,
)
from chessopedia.integrity import (
    PREFERENCE_KEYS,
    IntegrityError,
    backup_runtime_store,
    list_backups,
    restore_store,
    sqlite_integrity_ok,
)
from chessopedia.paths import PathSafetyError, resolve_runtime_root, safe_join
from chessopedia.storage import load_manifest

ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = ROOT / "web"
STATIC_ROOT = ROOT / "static"
DATA_ROOT = ROOT / "data"
SEED_PATH = DATA_ROOT / "content" / "entities.json"
SHIPPED_MANIFEST_PATH = DATA_ROOT / "manifest.json"
SHIPPED_ASSETS_ROOT = DATA_ROOT / "assets"

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/woff", ".woff")
mimetypes.add_type("audio/mpeg", ".mp3")

RECOVERY_MODE = False
RECOVERY_MESSAGE = (
    "The local encyclopedia database failed its integrity check. "
    "Restore a verified backup from Reference Library."
)


def recovery_mode() -> bool:
    return RECOVERY_MODE


def set_recovery_mode(active: bool, message: str | None = None) -> None:
    global RECOVERY_MODE, RECOVERY_MESSAGE
    RECOVERY_MODE = active
    if message:
        RECOVERY_MESSAGE = message
    elif not active:
        RECOVERY_MESSAGE = (
            "The local encyclopedia database failed its integrity check. "
            "Restore a verified backup from Reference Library."
        )


def health_payload() -> dict[str, Any]:
    payload = {"ok": True, "offline": True, "stage": 0, "recovery_mode": recovery_mode()}
    if recovery_mode():
        payload["message"] = RECOVERY_MESSAGE
    return payload


def reject_if_recovering(handler: "Handler") -> bool:
    if not recovery_mode():
        return False
    handler._send(
        *json_bytes(
            {
                "ok": False,
                "recovery_mode": True,
                "error": RECOVERY_MESSAGE,
            },
            503,
        )
    )
    return True


def runtime_root() -> Path:
    return resolve_runtime_root(DATA_ROOT)


def db_path() -> Path:
    return runtime_root() / "chessopedia.sqlite"


def backups_root() -> Path:
    return runtime_root() / "backups"


def active_manifest_path() -> Path:
    runtime_manifest = runtime_root() / "manifest.json"
    if runtime_manifest.is_file():
        return runtime_manifest
    return SHIPPED_MANIFEST_PATH


def active_assets_root() -> Path:
    runtime_assets = runtime_root() / "assets"
    if runtime_assets.is_dir():
        return runtime_assets
    return SHIPPED_ASSETS_ROOT


def sync_new_shipped_assets() -> None:
    """Add newly shipped archival files to an existing runtime store without replacing live files."""
    runtime_assets = runtime_root() / "assets"
    runtime_manifest = runtime_root() / "manifest.json"
    if not runtime_assets.is_dir() or not runtime_manifest.is_file() or not SHIPPED_MANIFEST_PATH.is_file():
        return
    shipped = load_manifest(SHIPPED_MANIFEST_PATH)
    current = load_manifest(runtime_manifest)
    known = {item.get("filename") for item in current.get("assets") or [] if item.get("filename")}
    changed = False
    for item in shipped.get("assets") or []:
        filename = item.get("filename")
        if not filename or filename in known:
            continue
        source = SHIPPED_ASSETS_ROOT / filename
        dest = runtime_assets / filename
        if source.is_file() and not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
        if dest.is_file():
            current.setdefault("assets", []).append(item)
            known.add(filename)
            changed = True
    if changed:
        runtime_manifest.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ensure_runtime() -> None:
    root = runtime_root()
    root.mkdir(parents=True, exist_ok=True)
    sync_new_shipped_assets()
    problems = []
    manifest_path = active_manifest_path()
    assets_root = active_assets_root()
    if manifest_path.is_file():
        from chessopedia.storage import verify_manifest

        problems.extend(verify_manifest(assets_root, load_manifest(manifest_path)))
    if problems:
        set_recovery_mode(
            True,
            "Local asset files failed the integrity check: "
            + "; ".join(problems)
            + ". Restore a verified backup from Reference Library.",
        )
        return
    database = db_path()
    if database.is_file() and not sqlite_integrity_ok(database):
        set_recovery_mode(True)
        return
    if not database.is_file():
        rebuild_database(database, SEED_PATH).close()
    else:
        state = read_schema_state(database, SEED_PATH)
        version = str(state.get("version") or "")
        if version not in {"2", "3"} or not state.get("has_aliases"):
            rebuild_database(database, SEED_PATH).close()
        else:
            if version != "3":
                backup_root = backups_root()
                backup_root.mkdir(parents=True, exist_ok=True)
                backup_runtime_store(DATA_ROOT, root, backup_root)
                conn = connect(database)
                try:
                    migrate_to_v3(conn)
                finally:
                    conn.close()
            if not state.get("seed_matches"):
                refresh_search_index(database, SEED_PATH)
    conn = connect(database)
    try:
        if schema_version_of(conn) != "3":
            migrate_to_v3(conn)
        populate_extra_search(conn, DATA_ROOT)
        load_bundled_collections(conn, DATA_ROOT)
    finally:
        conn.close()
    cleanup_pending(root)
    if not sqlite_integrity_ok(database):
        set_recovery_mode(True)
        return
    set_recovery_mode(False)


def json_bytes(payload: Any, status: int = 200) -> tuple[int, bytes, str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return status, body, "application/json; charset=utf-8"


def read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length") or 0)
    if length <= 0:
        return {}
    raw = handler.rfile.read(min(length, 1_000_000))
    if not raw:
        return {}
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid JSON body: {exc}") from exc
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise ValueError("JSON body must be an object")
    return payload


class Handler(BaseHTTPRequestHandler):
    server_version = "ChessopediaStage0/0.1"

    def log_message(self, format: str, *args: Any) -> None:
        # Keep the local console quiet unless a request fails.
        if args and str(args[1]).startswith("4"):
            super().log_message(format, *args)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path == "/api/health":
                self._send(*json_bytes(health_payload()))
                return
            if path == "/api/search":
                if reject_if_recovering(self):
                    return
                params = parse_qs(parsed.query)
                query = params.get("q", [""])[0]
                limit_raw = params.get("limit", ["20"])[0]
                try:
                    limit = max(1, min(int(limit_raw), 40))
                except ValueError:
                    limit = 20
                conn = connect(db_path())
                try:
                    results = search(conn, query, limit=limit)
                finally:
                    conn.close()
                payload = {
                    "query": query,
                    "results": results,
                    "groups": group_typeahead(results),
                }
                self._send(*json_bytes(payload))
                return
            if path == "/api/entries":
                if reject_if_recovering(self):
                    return
                conn = connect(db_path())
                try:
                    entries = list_entries(conn)
                finally:
                    conn.close()
                self._send(*json_bytes({"entries": entries}))
                return
            if path.startswith("/api/entries/"):
                if reject_if_recovering(self):
                    return
                entry_id = path.split("/api/entries/", 1)[1]
                conn = connect(db_path())
                try:
                    entry = get_entry(conn, entry_id)
                finally:
                    conn.close()
                if not entry:
                    self._send(*json_bytes({"error": "not found"}, 404))
                    return
                self._send(*json_bytes(entry))
                return
            if path == "/api/manifest":
                self._send(*json_bytes(load_manifest(active_manifest_path())))
                return
            if path == "/api/content":
                payload = ui_payload(DATA_ROOT)
                payload["tournaments"] = list(sidecar_for_ids(DATA_ROOT).values())
                # sidecar_for_ids maps several keys to the same sidecar; unique by id.
                unique = {}
                for item in payload["tournaments"]:
                    unique[item.get("id")] = item
                payload["tournaments"] = list(unique.values())
                self._send(*json_bytes(payload))
                return
            if path == "/api/collections":
                if reject_if_recovering(self):
                    return
                conn = connect(db_path())
                try:
                    rows = list_collections(conn)
                finally:
                    conn.close()
                self._send(*json_bytes({"ok": True, "collections": rows}))
                return
            if path.startswith("/api/tournaments/") and path.endswith("/playlist"):
                if reject_if_recovering(self):
                    return
                tournament_id = unquote(path[len("/api/tournaments/") : -len("/playlist")])
                params = parse_qs(parsed.query)
                conn = connect(db_path())
                try:
                    collections = collections_for_tournament(conn, tournament_id)
                    if not collections:
                        # Also accept catalog/article aliases stored as tournament_id.
                        collections = [
                            item
                            for item in list_collections(conn)
                            if item.get("tournament_id") == tournament_id
                        ]
                    collection_id = params.get("collection", [collections[0]["id"] if collections else ""])[0]
                    sidecar = sidecar_for_ids(DATA_ROOT).get(tournament_id) or {}
                    section = params.get("section", [""])[0]
                    default_sections = None
                    if section == "all":
                        section = ""
                    elif not section:
                        default_sections = sidecar.get("main_event_labels")
                    payload = tournament_playlist(
                        conn,
                        collection_id,
                        round_filter=params.get("round", [""])[0],
                        section=section,
                        player=params.get("player", [""])[0],
                        query=params.get("q", [""])[0],
                        default_sections=default_sections,
                    )
                    payload["sidecar"] = sidecar
                except KeyError:
                    self._send(*json_bytes({"error": "not found"}, 404))
                    return
                finally:
                    conn.close()
                self._send(*json_bytes(payload))
                return
            if path.startswith("/api/players/") and path.endswith("/collections"):
                if reject_if_recovering(self):
                    return
                player_id = unquote(path[len("/api/players/") : -len("/collections")])
                conn = connect(db_path())
                try:
                    rows = collections_for_player(conn, player_id)
                finally:
                    conn.close()
                self._send(*json_bytes({"ok": True, "collections": rows}))
                return
            if path.startswith("/api/collections/") and path.endswith("/playlist"):
                if reject_if_recovering(self):
                    return
                collection_id = unquote(path[len("/api/collections/") : -len("/playlist")])
                params = parse_qs(parsed.query)
                conn = connect(db_path())
                try:
                    kind = params.get("kind", [""])[0]
                    if kind == "player":
                        payload = player_playlist(
                            conn,
                            collection_id,
                            year=params.get("year", [""])[0],
                            opponent=params.get("opponent", [""])[0],
                            color=params.get("color", [""])[0],
                            eco=params.get("eco", [""])[0],
                            result=params.get("result", [""])[0],
                            sort=params.get("sort", ["chrono"])[0],
                            query=params.get("q", [""])[0],
                        )
                    else:
                        section = params.get("section", [""])[0]
                        sidecar = {}
                        collection_row = conn.execute(
                            "SELECT tournament_id FROM pgn_collections WHERE id = ?",
                            (collection_id,),
                        ).fetchone()
                        if collection_row:
                            sidecar = sidecar_for_ids(DATA_ROOT).get(collection_row["tournament_id"]) or {}
                        default_sections = None
                        if section == "all":
                            section = ""
                        elif not section:
                            default_sections = sidecar.get("main_event_labels")
                        payload = tournament_playlist(
                            conn,
                            collection_id,
                            round_filter=params.get("round", [""])[0],
                            section=section,
                            player=params.get("player", [""])[0],
                            query=params.get("q", [""])[0],
                            default_sections=default_sections,
                        )
                        payload["sidecar"] = sidecar
                except KeyError:
                    self._send(*json_bytes({"error": "not found"}, 404))
                    return
                finally:
                    conn.close()
                self._send(*json_bytes(payload))
                return
            if path.startswith("/api/tournament-games/"):
                if reject_if_recovering(self):
                    return
                game_id = unquote(path.split("/api/tournament-games/", 1)[1])
                params = parse_qs(parsed.query)
                conn = connect(db_path())
                try:
                    payload = game_payload(conn, game_id, params.get("c", [None])[0])
                finally:
                    conn.close()
                if not payload:
                    self._send(*json_bytes({"error": "not found"}, 404))
                    return
                self._send(*json_bytes(payload))
                return
            if path == "/api/integrity":
                problems = check_store_for_runtime()
                self._send(*json_bytes({"ok": not problems, "problems": problems}))
                return
            if path == "/api/backup":
                self._send(*json_bytes({"error": "POST required"}, 405))
                return
            if path == "/api/backups":
                self._send(*json_bytes({"ok": True, "offline": True, "backups": list_backups(backups_root())}))
                return
            if path.startswith("/assets/"):
                self._serve_asset(path[len("/assets/") :])
                return
            if path.startswith("/static/"):
                self._serve_static(path[len("/static/") :])
                return
            self._serve_web(path)
        except PathSafetyError:
            self._send(*json_bytes({"error": "path rejected"}, 400))
        except Exception as exc:  # pragma: no cover - last-resort local error
            self._send(*json_bytes({"error": str(exc)}, 500))

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path == "/api/pgn-import/preview":
                self._handle_pgn_preview(parsed)
                return
            payload = read_json_body(self)
            if path == "/api/pgn-import/confirm":
                self._handle_pgn_confirm(payload)
                return
            if path == "/api/pgn-import/cancel":
                self._handle_pgn_cancel(payload)
                return
            if path == "/api/backup":
                if reject_if_recovering(self):
                    return
                backup_root = backups_root()
                backup_root.mkdir(parents=True, exist_ok=True)
                raw_prefs = payload.get("preferences")
                if not isinstance(raw_prefs, dict):
                    raw_prefs = {key: payload[key] for key in PREFERENCE_KEYS if key in payload}
                dest = backup_runtime_store(
                    DATA_ROOT,
                    runtime_root(),
                    backup_root,
                    preferences=raw_prefs,
                )
                self._send(
                    *json_bytes(
                        {
                            "ok": True,
                            "offline": True,
                            "backup": dest.name,
                            "verified": True,
                        }
                    )
                )
                return
            if path == "/api/restore":
                backup_id = str(payload.get("backup_id") or "").strip()
                if not backup_id:
                    self._send(*json_bytes({"error": "backup_id required"}, 400))
                    return
                if any(token in backup_id for token in ("/", "\\", "..")):
                    raise PathSafetyError("backup_id path rejected")
                backup_dir = safe_join(backups_root(), backup_id)
                if not backup_dir.is_dir():
                    self._send(*json_bytes({"error": "backup not found"}, 404))
                    return
                def verify_after_restore() -> None:
                    problems = check_store_for_runtime()
                    if problems:
                        raise IntegrityError(
                            "restored store failed verification: " + "; ".join(problems)
                        )
                    ensure_runtime()
                    if recovery_mode():
                        raise IntegrityError(RECOVERY_MESSAGE)

                try:
                    preferences = restore_store(
                        backup_dir,
                        runtime_root(),
                        post_check=verify_after_restore,
                    )
                except Exception:
                    # restore_store rolls files back; refresh recovery from the live store.
                    ensure_runtime()
                    raise
                self._send(
                    *json_bytes(
                        {
                            "ok": True,
                            "offline": True,
                            "backup": backup_id,
                            "preferences": preferences,
                        }
                    )
                )
                return
            self._send(*json_bytes({"error": "not found"}, 404))
        except PathSafetyError:
            self._send(*json_bytes({"error": "path rejected"}, 400))
        except IntegrityError as exc:
            self._send(*json_bytes({"error": str(exc), "ok": False}, 400))
        except ValueError as exc:
            self._send(*json_bytes({"error": str(exc), "ok": False}, 400))
        except Exception as exc:  # pragma: no cover - last-resort local error
            self._send(*json_bytes({"error": str(exc)}, 500))

    def _loopback_ok(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0].strip().lower()
        if host not in {"127.0.0.1", "localhost"}:
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if (parsed.hostname or "").lower() not in {"127.0.0.1", "localhost"}:
                return False
        return True

    def _read_raw_body(self, limit: int) -> bytes:
        length_header = self.headers.get("Content-Length")
        if length_header:
            try:
                length = int(length_header)
            except ValueError as exc:
                raise ValueError("invalid Content-Length") from exc
            if length > limit:
                raise OverflowError("PGN file is larger than 25 MB")
            remaining = length
            chunks: list[bytes] = []
            while remaining > 0:
                chunk = self.rfile.read(min(65536, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            data = b"".join(chunks)
            if len(data) > limit:
                raise OverflowError("PGN file is larger than 25 MB")
            return data
        chunks = []
        total = 0
        while True:
            chunk = self.rfile.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise OverflowError("PGN file is larger than 25 MB")
            chunks.append(chunk)
        return b"".join(chunks)

    def _handle_pgn_preview(self, parsed) -> None:
        if reject_if_recovering(self):
            return
        if not self._loopback_ok():
            self._send(*json_bytes({"error": "import is limited to the local Chessopedia server"}, 403))
            return
        params = parse_qs(parsed.query)
        strip = params.get("strip_annotations", ["0"])[0] in {"1", "true", "yes"}
        header_strip = (self.headers.get("X-Chessopedia-Strip-Annotations") or "").strip()
        if header_strip:
            strip = header_strip in {"1", "true", "yes"}
        filename = Path(self.headers.get("X-Chessopedia-Filename") or "import.pgn").name
        try:
            data = self._read_raw_body(MAX_IMPORT_BYTES)
        except OverflowError as exc:
            self._send(*json_bytes({"error": str(exc), "ok": False}, 413))
            return
        conn = connect(db_path())
        try:
            payload = preview_import(
                data,
                runtime_root=runtime_root(),
                data_root=DATA_ROOT,
                filename=filename,
                strip_annotations=strip,
                conn=conn,
            )
        except CollectionParseError as exc:
            self._send(*json_bytes({"error": str(exc), "ok": False}, 400))
            return
        finally:
            conn.close()
        self._send(*json_bytes(payload))

    def _handle_pgn_confirm(self, payload: dict[str, Any]) -> None:
        if reject_if_recovering(self):
            return
        if not self._loopback_ok():
            self._send(*json_bytes({"error": "import is limited to the local Chessopedia server"}, 403))
            return
        preview_id = str(payload.get("preview_id") or "").strip()
        if not preview_id or any(token in preview_id for token in ("/", "\\", "..")):
            self._send(*json_bytes({"error": "preview_id required"}, 400))
            return
        conn = connect(db_path())
        try:
            result = confirm_import(
                conn=conn,
                runtime_root=runtime_root(),
                data_root=DATA_ROOT,
                preview_id=preview_id,
                target=payload.get("target") or {},
                strip_annotations=bool(payload.get("strip_annotations")),
                disclaimer_accepted=bool(payload.get("local_import_disclaimer_accepted")),
            )
        except FileNotFoundError as exc:
            self._send(*json_bytes({"error": str(exc), "ok": False}, 404))
            return
        except ValueError as exc:
            self._send(*json_bytes({"error": str(exc), "ok": False}, 400))
            return
        finally:
            conn.close()
        self._send(*json_bytes(result))

    def _handle_pgn_cancel(self, payload: dict[str, Any]) -> None:
        if not self._loopback_ok():
            self._send(*json_bytes({"error": "import is limited to the local Chessopedia server"}, 403))
            return
        preview_id = str(payload.get("preview_id") or "").strip()
        if preview_id and not any(token in preview_id for token in ("/", "\\", "..")):
            cancel_preview(runtime_root(), preview_id)
        self._send(*json_bytes({"ok": True}))

    def _serve_asset(self, relative: str) -> None:
        target = safe_join(active_assets_root(), relative)
        if not target.is_file():
            self._send(*json_bytes({"error": "asset not found"}, 404))
            return
        self._send_file(target)

    def _serve_static(self, relative: str) -> None:
        target = safe_join(STATIC_ROOT, relative)
        if not target.is_file():
            self._send(*json_bytes({"error": "static file not found"}, 404))
            return
        self._send_file(target)

    def _serve_web(self, path: str) -> None:
        relative = path.lstrip("/") or "index.html"
        if relative.endswith("/"):
            relative += "index.html"
        # Normalize and keep inside web root.
        normalized = posixpath.normpath(relative)
        if normalized.startswith(".."):
            raise PathSafetyError("web path rejected")
        target = safe_join(WEB_ROOT, normalized)
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            # SPA fallback
            target = WEB_ROOT / "index.html"
        self._send_file(target)

    def _send_file(self, path: Path) -> None:
        mime, _ = mimetypes.guess_type(str(path))
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Chessopedia-Offline", "1")
        self.end_headers()
        self.wfile.write(data)

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def check_store_for_runtime() -> list[str]:
    problems: list[str] = []
    manifest_path = active_manifest_path()
    assets_root = active_assets_root()
    if not manifest_path.is_file():
        return ["missing manifest"]
    from chessopedia.storage import verify_manifest

    problems.extend(verify_manifest(assets_root, load_manifest(manifest_path)))
    database = db_path()
    if not database.is_file():
        problems.append("missing runtime database")
        return problems
    if not sqlite_integrity_ok(database):
        problems.append("sqlite integrity_check failed")
        return problems
    conn = connect(database)
    try:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        if not row or row[0] != "ok":
            problems.append("sqlite integrity_check failed")
    finally:
        conn.close()
    return problems


class LocalThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64


def serve(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    ensure_runtime()
    httpd = LocalThreadingHTTPServer((host, port), Handler)
    return httpd


# Backwards-compatible names used by older tests and launch notes.
RUNTIME_ROOT = runtime_root()
DB_PATH = db_path()
MANIFEST_PATH = SHIPPED_MANIFEST_PATH
ASSETS_ROOT = SHIPPED_ASSETS_ROOT
