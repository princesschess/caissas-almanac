"""Hashed local asset store with a provenance manifest."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from chessopedia.paths import PathSafetyError, safe_join


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    with manifest_path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if "assets" not in data or not isinstance(data["assets"], list):
        raise ValueError("manifest must contain an assets list")
    return data


def write_manifest(manifest_path: Path, data: dict[str, Any]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = manifest_path.with_suffix(manifest_path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    tmp.replace(manifest_path)


def asset_record_by_id(manifest: dict[str, Any], asset_id: str) -> dict[str, Any]:
    for item in manifest["assets"]:
        if item.get("id") == asset_id:
            return item
    raise KeyError(asset_id)


def resolve_asset(assets_root: Path, relative_name: str) -> Path:
    return safe_join(assets_root, relative_name)


def verify_manifest(assets_root: Path, manifest: dict[str, Any]) -> list[str]:
    """Return a list of integrity problems; empty means the store is intact."""
    problems: list[str] = []
    seen_ids: set[str] = set()
    for item in manifest["assets"]:
        asset_id = item.get("id")
        filename = item.get("filename")
        expected = item.get("sha256")
        if not asset_id or not filename or not expected:
            problems.append(f"incomplete manifest row: {item!r}")
            continue
        if asset_id in seen_ids:
            problems.append(f"duplicate asset id: {asset_id}")
        seen_ids.add(asset_id)
        try:
            path = resolve_asset(assets_root, filename)
        except PathSafetyError as exc:
            problems.append(f"{asset_id}: {exc}")
            continue
        if not path.is_file():
            problems.append(f"{asset_id}: missing file {filename}")
            continue
        actual = sha256_file(path)
        if actual != expected:
            problems.append(
                f"{asset_id}: checksum mismatch for {filename} "
                f"(expected {expected}, got {actual})"
            )
        required = ("creator", "archive", "license", "caption")
        for field in required:
            if not item.get(field):
                problems.append(f"{asset_id}: missing provenance field {field}")
    return problems


def install_asset(
    assets_root: Path,
    source_file: Path,
    filename: str,
) -> tuple[Path, str]:
    dest = resolve_asset(assets_root, filename)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_file, dest)
    return dest, sha256_file(dest)
