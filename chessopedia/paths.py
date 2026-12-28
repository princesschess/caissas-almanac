"""Path-safe helpers for local Chessopedia storage."""

from __future__ import annotations

import os
import sys
from pathlib import Path


class PathSafetyError(ValueError):
    """Raised when a requested path would escape the allowed root."""


def resolve_root(root: str | Path) -> Path:
    return Path(root).expanduser().resolve()


def default_packaged_data_dir() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "org.chessopedia.desktop.test072w12"
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg).expanduser() / "chessopedia"
    return Path.home() / ".local" / "share" / "chessopedia"


def looks_packaged(data_root: str | Path) -> bool:
    if os.environ.get("CHESSOPEDIA_PACKAGED") == "1":
        return True
    text = str(Path(data_root).expanduser().resolve()).replace("\\", "/")
    return ".app/Contents/Resources" in text


def resolve_runtime_root(data_root: str | Path) -> Path:
    """Return the writable runtime directory for SQLite and local backups."""
    override = os.environ.get("CHESSOPEDIA_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    if looks_packaged(data_root):
        return default_packaged_data_dir().resolve()
    return (Path(data_root) / "runtime").resolve()


def is_within_root(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def safe_join(root: str | Path, *parts: str) -> Path:
    """Join path parts under root, rejecting traversal and absolute segments."""
    base = resolve_root(root)
    if not parts:
        return base

    cleaned: list[str] = []
    for raw in parts:
        if raw is None:
            raise PathSafetyError("empty path segment")
        text = str(raw).replace("\\", "/")
        if text.startswith("/") or (len(text) >= 2 and text[1] == ":"):
            raise PathSafetyError(f"absolute path segment rejected: {raw!r}")
        for segment in text.split("/"):
            if segment in ("", "."):
                continue
            if segment == ".." or segment.startswith(".."):
                raise PathSafetyError(f"parent traversal rejected: {raw!r}")
            if os.path.isabs(segment):
                raise PathSafetyError(f"absolute path segment rejected: {raw!r}")
            cleaned.append(segment)

    candidate = base.joinpath(*cleaned).resolve()
    if not is_within_root(base, candidate):
        raise PathSafetyError(f"path escapes storage root: {candidate}")
    return candidate


def reject_symlink_escape(root: str | Path, path: str | Path) -> Path:
    """Resolve a path and ensure it remains inside root even after symlink expansion."""
    base = resolve_root(root)
    resolved = Path(path).resolve()
    if not is_within_root(base, resolved):
        raise PathSafetyError(f"symlink escape rejected: {resolved}")
    return resolved
