"""Load the decoupled Stage 0 content pack."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from chessopedia.paths import PathSafetyError, safe_join
from chessopedia.pgn import replay_pgn

ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = ROOT / "data"
CONTENT_ROOT = DATA_ROOT / "content"

CONTENT_FILES = (
    "bibliography.json",
    "entities.json",
    "articles.json",
    "world_notes.json",
    "images.json",
    "games.json",
    "timeline.json",
    "books.json",
    "press.json",
    "achievements.json",
    "catalog.json",
    "media.json",
)


def read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return data


def load_content(data_root: Path | None = None) -> dict[str, Any]:
    root = Path(data_root) if data_root else DATA_ROOT
    content_root = root / "content"
    pack: dict[str, Any] = {"data_root": str(root)}
    for name in CONTENT_FILES:
        pack[name.removesuffix(".json")] = read_json(content_root / name)
    pack["manifest"] = read_json(root / "manifest.json")
    pack["pgn_root"] = str(root / "pgn")
    pack["assets_root"] = str(root / "assets")
    return pack


def search_entries(data_root: Path | None = None) -> list[dict[str, Any]]:
    pack = load_content(data_root)
    entries = []
    for item in pack["entities"].get("entries") or []:
        entries.append(
            {
                "id": item["id"],
                "kind": item["kind"],
                "title": item["title"],
                "aliases": item.get("aliases") or [],
                "summary": item.get("summary") or "",
                "body": item.get("body") or "",
                "route": item["route"],
            }
        )
    return entries


def ui_payload(data_root: Path | None = None) -> dict[str, Any]:
    root = Path(data_root) if data_root else DATA_ROOT
    pack = load_content(root)
    sources = {item["id"]: item for item in pack["bibliography"].get("sources") or []}
    entities = {item["id"]: item for item in pack["entities"].get("entries") or []}
    images = {item["id"]: item for item in pack["images"].get("images") or []}
    notes = {item["id"]: item for item in pack["world_notes"].get("notes") or []}
    games = {}
    pgn_root = root / "pgn"
    for item in pack["games"].get("games") or []:
        game = dict(item)
        pgn_file = game.get("pgn_file")
        if pgn_file:
            try:
                pgn_path = safe_join(pgn_root, pgn_file)
                text = pgn_path.read_text(encoding="utf-8")
            except (OSError, PathSafetyError) as exc:
                game["pgn_text"] = ""
                game["replay"] = {"ok": False, "error": str(exc), "plies": []}
            else:
                game["pgn_text"] = text
                game["replay"] = replay_pgn(text)
        games[game["id"]] = game
    return {
        "bibliography": pack["bibliography"],
        "sources": sources,
        "source_pages": pack["bibliography"].get("pages") or {},
        "entities": entities,
        "articles": pack["articles"],
        "images": images,
        "world_notes": notes,
        "games": games,
        "timeline": pack["timeline"].get("events") or [],
        "books": pack["books"].get("books") or [],
        "press": pack.get("press") or {},
        "achievements": (pack.get("achievements") or {}).get("achievements") or [],
        "catalog": (pack.get("catalog") or {}).get("entries") or [],
        "plates": (pack.get("media") or {}).get("plates") or [],
        "audio": (pack.get("media") or {}).get("audio") or [],
    }
