"""Load bundled PGN collections and manage local user imports."""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from chessopedia.db import migrate_to_v3
from chessopedia.integrity import utc_now_iso
from chessopedia.pgn import replay_pgn
from chessopedia.pgn_collection import (
    PARSER_VERSION,
    CollectionParseError,
    detect_dominant_player,
    filename_player_hint,
    matching_fold,
    parse_collection_bytes,
    parse_collection_file,
    person_candidates,
    player_perspective,
)
from chessopedia.storage import sha256_file

PENDING_TTL = timedelta(minutes=30)
LOCAL_IMPORT_DISCLAIMER = (
    "This file will be copied only into Chessopedia's library on this Mac. "
    "Chessopedia does not upload or share it. Chessopedia does not check who owns "
    "the comments, analysis, or notes inside files you import. If you export or share "
    "annotated games, you are responsible for having the rights to that commentary."
)


def tournaments_root(data_root: Path) -> Path:
    return Path(data_root) / "tournaments"


def imports_root(runtime_root: Path) -> Path:
    return Path(runtime_root) / "imports"


def pending_root(runtime_root: Path) -> Path:
    return imports_root(runtime_root) / ".pending"


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return data


def list_bundled_sidecars(data_root: Path) -> list[tuple[Path, dict[str, Any]]]:
    root = tournaments_root(data_root)
    if not root.is_dir():
        return []
    rows: list[tuple[Path, dict[str, Any]]] = []
    for sidecar in sorted(root.glob("*/*.json")):
        if sidecar.name.endswith(".rounds.json") or sidecar.name.endswith(".games.json"):
            continue
        payload = load_json(sidecar)
        if not payload.get("filename") or not payload.get("id"):
            continue
        rows.append((sidecar, payload))
    return rows


def stage1_link_index(data_root: Path) -> list[dict[str, Any]]:
    games_path = Path(data_root) / "content" / "games.json"
    pgn_root = Path(data_root) / "pgn"
    if not games_path.is_file():
        return []
    pack = load_json(games_path)
    rows: list[dict[str, Any]] = []
    for game in pack.get("games") or []:
        pgn_file = game.get("pgn_file")
        if not pgn_file:
            continue
        path = pgn_root / pgn_file
        if not path.is_file():
            continue
        replay = replay_pgn(path.read_text(encoding="utf-8"))
        if not replay.get("ok"):
            continue
        tags = replay.get("tags") or {}
        sans = " ".join(ply["san"] for ply in replay.get("plies") or [] if ply.get("san"))
        rows.append(
            {
                "slug": game.get("slug"),
                "round": game.get("round"),
                "white": tags.get("White") or game.get("white_name"),
                "black": tags.get("Black") or game.get("black_name"),
                "mainline_san": sans,
                "result": game.get("result") or tags.get("Result"),
            }
        )
    return rows


def match_stage1(game: dict[str, Any], index: list[dict[str, Any]]) -> dict[str, Any] | None:
    white = matching_fold(game.get("white_name") or "")
    black = matching_fold(game.get("black_name") or "")
    mainline = game.get("mainline_san") or ""
    for row in index:
        if matching_fold(row["white"]) == white and matching_fold(row["black"]) == black and row["mainline_san"] == mainline:
            return row
    return None


def game_row_id(game: dict[str, Any], tournament_id: str) -> str:
    basis = game.get("dedupe_key") or f"{tournament_id}:{game.get('raw_game_sha256')}:{game.get('game_index')}"
    return "tg." + hashlib.sha256(str(basis).encode("utf-8")).hexdigest()[:16]


def catalog_people(data_root: Path) -> list[dict[str, Any]]:
    catalog_path = Path(data_root) / "content" / "catalog.json"
    if not catalog_path.is_file():
        return []
    pack = load_json(catalog_path)
    return person_candidates(pack.get("entries") or [])


def user_player_candidates(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT id, display_name, aliases_json FROM user_players").fetchall()
    extra = []
    for row in rows:
        try:
            aliases = json.loads(row["aliases_json"] or "[]")
        except json.JSONDecodeError:
            aliases = []
        extra.append(
            {
                "player_id": row["id"],
                "display_name": row["display_name"],
                "aliases": aliases,
            }
        )
    return extra


def all_candidates(conn: sqlite3.Connection, data_root: Path) -> list[dict[str, Any]]:
    return catalog_people(data_root) + user_player_candidates(conn)


def _insert_collection(conn: sqlite3.Connection, record: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO pgn_collections(
            id, tournament_id, collection_kind, player_id, dominant_player_name, title,
            source_type, source_filename, stored_relpath, source_sha256, source_bytes,
            encoding, line_endings, provenance, rights_note, rights_status,
            annotations_stripped, annotations_cleared, annotations_rights_basis,
            cleaning_policy_applied, local_import_disclaimer_accepted, game_count,
            imported_at, parser_version
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["id"],
            record.get("tournament_id"),
            record.get("collection_kind") or "tournament",
            record.get("player_id"),
            record.get("dominant_player_name"),
            record["title"],
            record["source_type"],
            record["source_filename"],
            record["stored_relpath"],
            record["source_sha256"],
            record["source_bytes"],
            record["encoding"],
            record["line_endings"],
            record.get("provenance") or "",
            record.get("rights_note") or "",
            record.get("rights_status") or "facts_only",
            int(record.get("annotations_stripped", 1)),
            int(record.get("annotations_cleared", 0)),
            record.get("annotations_rights_basis"),
            record.get("cleaning_policy_applied") or "clean_room_v1",
            int(record.get("local_import_disclaimer_accepted", 0)),
            int(record.get("game_count") or 0),
            record.get("imported_at") or utc_now_iso(),
            record.get("parser_version") or PARSER_VERSION,
        ),
    )


def _upsert_game(
    conn: sqlite3.Connection,
    *,
    tournament_id: str,
    game: dict[str, Any],
    linked_slug: str | None,
    completeness: str,
) -> tuple[str, bool]:
    existing = None
    if game.get("dedupe_key"):
        existing = conn.execute(
            "SELECT id FROM tournament_games WHERE tournament_id = ? AND dedupe_key = ?",
            (tournament_id, game["dedupe_key"]),
        ).fetchone()
    if existing:
        return existing["id"], True
    game_id = game_row_id(game, tournament_id)
    conn.execute(
        """
        INSERT OR IGNORE INTO tournament_games(
            id, tournament_id, white_name, black_name, event_label, site_label, date_tag,
            round_label, result, eco, headers_json, clean_pgn, mainline_san, move_hash,
            dedupe_key, linked_game_slug, replay_ok, replay_error, completeness, warnings_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            game_id,
            tournament_id,
            game.get("white_name") or "",
            game.get("black_name") or "",
            game.get("event_label"),
            game.get("site_label"),
            game.get("date_tag"),
            game.get("round_label"),
            game.get("result"),
            game.get("eco"),
            json.dumps(game.get("kept_headers") or {}, ensure_ascii=False),
            game.get("clean_pgn") or "",
            game.get("mainline_san") or "",
            game.get("move_hash"),
            game.get("dedupe_key"),
            linked_slug,
            1 if game.get("replay_ok") else 0,
            game.get("replay_error"),
            completeness,
            json.dumps(game.get("warnings") or [], ensure_ascii=False),
        ),
    )
    return game_id, False


def _round_source(game: dict[str, Any], linked: dict[str, Any] | None) -> tuple[str, str]:
    if linked and linked.get("round") not in (None, "", "?"):
        return str(linked["round"]), "stage1_record"
    label = str(game.get("round_label") or "").strip()
    if label and label not in {"?", "-"}:
        return label, "pgn_header"
    return label or "?", "unknown"


def load_bundled_collections(conn: sqlite3.Connection, data_root: Path) -> dict[str, Any]:
    migrate_to_v3(conn)
    index = stage1_link_index(data_root)
    loaded = 0
    for sidecar_path, sidecar in list_bundled_sidecars(data_root):
        filename = sidecar.get("filename")
        pgn_path = sidecar_path.parent / filename
        collection_id = sidecar.get("id") or f"col.bundled.{sidecar_path.parent.name}"
        existing = conn.execute(
            "SELECT source_sha256, game_count FROM pgn_collections WHERE id = ?",
            (collection_id,),
        ).fetchone()
        games_cache = sidecar_path.parent / f"{sidecar_path.parent.name}.games.json"
        if (
            existing
            and existing["source_sha256"] == sidecar.get("source_sha256")
            and int(existing["game_count"] or 0) == int(sidecar.get("game_count") or 0)
        ):
            loaded += 1
            continue
        if games_cache.is_file():
            cached = load_json(games_cache)
            parsed = {
                "source_sha256": cached.get("source_sha256") or sha256_file(pgn_path),
                "source_bytes": pgn_path.stat().st_size,
                "encoding": sidecar.get("encoding") or "utf-8",
                "line_endings": sidecar.get("line_endings") or "crlf",
                "game_count": cached.get("game_count") or len(cached.get("games") or []),
                "games": cached.get("games") or [],
                "parser_version": PARSER_VERSION,
            }
        else:
            parsed = parse_collection_file(pgn_path, strip_annotations=True, preserve_local_view=False)
        tournament_id = sidecar.get("tournament_id") or "unassigned"
        _insert_collection(
            conn,
            {
                "id": collection_id,
                "tournament_id": tournament_id,
                "collection_kind": sidecar.get("collection_kind") or "tournament",
                "player_id": sidecar.get("player_id"),
                "dominant_player_name": sidecar.get("dominant_player_name"),
                "title": sidecar.get("title") or sidecar_path.parent.name,
                "source_type": "bundled_archive",
                "source_filename": filename,
                "stored_relpath": f"tournaments/{sidecar_path.parent.name}/{filename}",
                "source_sha256": parsed["source_sha256"],
                "source_bytes": parsed["source_bytes"],
                "encoding": parsed["encoding"],
                "line_endings": parsed["line_endings"],
                "provenance": sidecar.get("provenance") or sidecar.get("attribution_credit_line") or "",
                "rights_note": sidecar.get("rights_note") or "Moves and factual headers only; annotations removed.",
                "rights_status": sidecar.get("rights_status") or "facts_only",
                "annotations_stripped": 1,
                "annotations_cleared": int(sidecar.get("annotations_cleared") or 0),
                "cleaning_policy_applied": "clean_room_v1",
                "game_count": parsed["game_count"],
                "imported_at": sidecar.get("access_verified_date") or utc_now_iso(),
                "parser_version": parsed["parser_version"],
            },
        )
        conn.execute("DELETE FROM collection_games WHERE collection_id = ?", (collection_id,))
        conn.execute("DELETE FROM collection_name_variants WHERE collection_id = ?", (collection_id,))
        for game in parsed["games"]:
            linked = match_stage1(game, index)
            game_id, duplicate = _upsert_game(
                conn,
                tournament_id=tournament_id,
                game=game,
                linked_slug=(linked or {}).get("slug"),
                completeness="verified" if linked else "unverified",
            )
            round_label, round_source = _round_source(game, linked)
            conn.execute(
                """
                INSERT OR REPLACE INTO collection_games(
                    collection_id, game_id, game_index, round_label, round_source, round_sort_key,
                    raw_game_sha256, annotations_stripped, stripped_comment_count,
                    stripped_variation_count, stripped_nag_count, stripped_glyph_count,
                    stripped_tag_count, duplicate_of_existing, year, eco, result, date_sort_key
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    collection_id,
                    game_id,
                    game["game_index"],
                    round_label,
                    round_source,
                    game["round_sort_key"] if round_source != "stage1_record" else f"{int(linked['round']):04d}",
                    game["raw_game_sha256"],
                    game["annotations_stripped"],
                    game["stripped_comment_count"],
                    game["stripped_variation_count"],
                    game["stripped_nag_count"],
                    game["stripped_glyph_count"],
                    game["stripped_tag_count"],
                    1 if duplicate or linked else 0,
                    game.get("year") or "",
                    game.get("eco") or "",
                    game.get("result") or "",
                    game.get("date_sort_key") or "",
                ),
            )
        loaded += 1
    conn.commit()
    return {"ok": True, "collections": loaded}


def collection_public(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    item = dict(row)
    return {
        "id": item["id"],
        "title": item["title"],
        "collection_kind": item["collection_kind"],
        "tournament_id": item["tournament_id"],
        "player_id": item["player_id"],
        "dominant_player_name": item["dominant_player_name"],
        "source_type": item["source_type"],
        "source_filename": item["source_filename"],
        "source_sha256": item["source_sha256"],
        "game_count": item["game_count"],
        "rights_note": item["rights_note"],
        "provenance": item["provenance"],
        "cleaning_policy_applied": item["cleaning_policy_applied"],
        "main_event_labels": [],
    }


def list_collections(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM pgn_collections ORDER BY title").fetchall()
    return [collection_public(row) for row in rows]


def collections_for_tournament(conn: sqlite3.Connection, tournament_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM pgn_collections WHERE tournament_id = ? ORDER BY title",
        (tournament_id,),
    ).fetchall()
    return [collection_public(row) for row in rows]


def collections_for_player(conn: sqlite3.Connection, player_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM pgn_collections WHERE player_id = ? ORDER BY title",
        (player_id,),
    ).fetchall()
    return [collection_public(row) for row in rows]


def _playlist_rows(conn: sqlite3.Connection, collection_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT cg.*, tg.white_name, tg.black_name, tg.event_label, tg.site_label, tg.date_tag,
               tg.result AS game_result, tg.eco AS game_eco, tg.linked_game_slug, tg.replay_ok,
               tg.clean_pgn, tg.warnings_json, tg.id AS game_id
        FROM collection_games cg
        JOIN tournament_games tg ON tg.id = cg.game_id
        WHERE cg.collection_id = ?
        """,
        (collection_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def tournament_playlist(
    conn: sqlite3.Connection,
    collection_id: str,
    *,
    round_filter: str = "",
    section: str = "",
    player: str = "",
    query: str = "",
    default_sections: list[str] | None = None,
) -> dict[str, Any]:
    collection = conn.execute("SELECT * FROM pgn_collections WHERE id = ?", (collection_id,)).fetchone()
    if not collection:
        raise KeyError(collection_id)
    rows = _playlist_rows(conn, collection_id)
    sections = sorted({row["event_label"] for row in rows if row.get("event_label")})
    rounds_known = sorted(
        {row["round_label"] for row in rows if row.get("round_source") != "unknown" and row.get("round_label") not in {None, "", "?"}},
        key=lambda value: [int(part) if str(part).isdigit() else part for part in str(value).split(".")],
    )
    unknown_rounds = any(row.get("round_source") == "unknown" for row in rows)
    players = sorted({name for row in rows for name in (row["white_name"], row["black_name"]) if name})
    filtered = rows
    if default_sections and not section:
        filtered = [row for row in filtered if row.get("event_label") in default_sections]
    if section:
        filtered = [row for row in filtered if row.get("event_label") == section]
    if round_filter == "unrecorded":
        filtered = [row for row in filtered if row.get("round_source") == "unknown"]
    elif round_filter:
        filtered = [row for row in filtered if str(row.get("round_label")) == str(round_filter)]
    if player:
        needle = matching_fold(player)
        filtered = [
            row
            for row in filtered
            if needle in matching_fold(row["white_name"]) or needle in matching_fold(row["black_name"])
        ]
    if query:
        needle = query.casefold()
        filtered = [
            row
            for row in filtered
            if needle in f"{row['white_name']} {row['black_name']} {row.get('event_label') or ''} {row.get('game_eco') or ''}".casefold()
        ]
    filtered.sort(key=lambda row: (row.get("round_sort_key") or "", row.get("game_index") or 0))
    games = []
    for row in filtered:
        slug = row.get("linked_game_slug")
        route_id = slug or row["game_id"]
        games.append(
            {
                "game_id": row["game_id"],
                "game_index": row["game_index"],
                "route": f"#/game/{route_id}",
                "round_label": row.get("round_label"),
                "round_source": row.get("round_source"),
                "round_display": (
                    str(row.get("round_label"))
                    if row.get("round_source") != "unknown"
                    else "Round not recorded"
                ),
                "white": row["white_name"],
                "black": row["black_name"],
                "result": row.get("game_result"),
                "eco": row.get("game_eco"),
                "event_label": row.get("event_label"),
                "linked_game_slug": slug,
                "replay_ok": bool(row.get("replay_ok")),
            }
        )
    order_label = "Round order" if rounds_known and not unknown_rounds else "Source file order"
    if rounds_known and unknown_rounds:
        order_label = "Known rounds, then source file order"
    return {
        "collection": collection_public(collection),
        "games": games,
        "count": len(games),
        "rounds": rounds_known,
        "unknown_rounds": unknown_rounds,
        "sections": sections,
        "players": players,
        "order_label": order_label,
    }


def player_playlist(
    conn: sqlite3.Connection,
    collection_id: str,
    *,
    year: str = "",
    opponent: str = "",
    color: str = "",
    eco: str = "",
    result: str = "",
    sort: str = "chrono",
    query: str = "",
) -> dict[str, Any]:
    collection = conn.execute("SELECT * FROM pgn_collections WHERE id = ?", (collection_id,)).fetchone()
    if not collection:
        raise KeyError(collection_id)
    rows = [row for row in _playlist_rows(conn, collection_id) if row.get("played_as")]
    years = sorted({row["year"] for row in rows if row.get("year")})
    unknown_years = any(not row.get("year") for row in rows)
    opponents = sorted({row["opponent_name"] for row in rows if row.get("opponent_name")})
    ecos = sorted({row.get("eco") or row.get("game_eco") for row in rows if row.get("eco") or row.get("game_eco")})
    filtered = rows
    if year == "unrecorded":
        filtered = [row for row in filtered if not row.get("year")]
    elif year:
        filtered = [row for row in filtered if row.get("year") == year]
    if opponent:
        filtered = [row for row in filtered if (row.get("opponent_key") or "") == opponent or (row.get("opponent_name") or "") == opponent]
    if color in {"white", "black"}:
        filtered = [row for row in filtered if row.get("played_as") == color]
    if eco:
        filtered = [row for row in filtered if (row.get("eco") or row.get("game_eco")) == eco]
    if result:
        filtered = [row for row in filtered if row.get("player_outcome") == result]
    if query:
        needle = query.casefold()
        filtered = [
            row
            for row in filtered
            if needle in f"{row['white_name']} {row['black_name']} {row.get('opponent_name') or ''} {row.get('event_label') or ''}".casefold()
        ]
    reverse = sort == "reverse"
    filtered.sort(key=lambda row: (row.get("date_sort_key") or "", row.get("game_index") or 0), reverse=reverse)
    if reverse:
        known = [row for row in filtered if row.get("year")]
        unknown = [row for row in filtered if not row.get("year")]
        filtered = known + unknown
    games = []
    for row in filtered:
        slug = row.get("linked_game_slug")
        route_id = slug or row["game_id"]
        games.append(
            {
                "game_id": row["game_id"],
                "game_index": row["game_index"],
                "route": f"#/game/{route_id}",
                "year": row.get("year") or "",
                "white": row["white_name"],
                "black": row["black_name"],
                "played_as": row.get("played_as"),
                "opponent_name": row.get("opponent_name"),
                "result": row.get("game_result"),
                "player_outcome": row.get("player_outcome"),
                "eco": row.get("eco") or row.get("game_eco"),
                "event_label": row.get("event_label"),
                "linked_game_slug": slug,
            }
        )
    return {
        "collection": collection_public(collection),
        "games": games,
        "count": len(games),
        "years": years,
        "unknown_years": unknown_years,
        "opponents": opponents,
        "ecos": ecos,
        "sort": "reverse" if reverse else "chrono",
    }


def game_payload(conn: sqlite3.Connection, game_id: str, collection_id: str | None = None) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM tournament_games WHERE id = ?", (game_id,)).fetchone()
    if not row:
        return None
    game = dict(row)
    membership = None
    collection = None
    if collection_id:
        membership = conn.execute(
            "SELECT * FROM collection_games WHERE collection_id = ? AND game_id = ?",
            (collection_id, game_id),
        ).fetchone()
        collection = conn.execute("SELECT * FROM pgn_collections WHERE id = ?", (collection_id,)).fetchone()
    replay = replay_pgn(game["clean_pgn"])
    round_label = game.get("round_label")
    round_source = "unknown"
    if membership:
        round_label = membership["round_label"]
        round_source = membership["round_source"]
    title = f"{game['white_name']} – {game['black_name']}"
    payload = {
        "id": game["id"],
        "slug": game["id"],
        "title": title,
        "white_name": game["white_name"],
        "black_name": game["black_name"],
        "event_name": game.get("event_label"),
        "site_name": game.get("site_label"),
        "round": None if round_source == "unknown" else round_label,
        "round_display": "Round not recorded" if round_source == "unknown" else round_label,
        "round_source": round_source,
        "result": game.get("result"),
        "eco": game.get("eco"),
        "pgn_text": game["clean_pgn"],
        "replay": replay,
        "linked_game_slug": game.get("linked_game_slug"),
        "completeness": game.get("completeness") or "unverified",
        "provenance": (collection["provenance"] if collection else "") or "Imported PGN collection",
        "banner": (
            "Verified Stage 1 score linked from this collection."
            if game.get("linked_game_slug")
            else "Moves and factual headers from the local PGN collection. Annotations are not shown unless cleared."
        ),
        "collection": collection_public(collection) if collection else None,
        "game_index": membership["game_index"] if membership else None,
        "warnings": json.loads(game.get("warnings_json") or "[]"),
        "local_view_pgn": membership["local_view_pgn"] if membership else None,
        "played_as": membership["played_as"] if membership else None,
        "opponent_name": membership["opponent_name"] if membership else None,
        "year": membership["year"] if membership else None,
        "player_outcome": membership["player_outcome"] if membership else None,
        "stripped": {
            "comments": membership["stripped_comment_count"] if membership else 0,
            "variations": membership["stripped_variation_count"] if membership else 0,
            "nags": membership["stripped_nag_count"] if membership else 0,
            "glyphs": membership["stripped_glyph_count"] if membership else 0,
            "tags": membership["stripped_tag_count"] if membership else 0,
        },
        "date": {"display_label": game.get("date_tag") or "Date not recorded"},
    }
    if collection and collection["source_type"] == "user_local_import":
        payload["completeness"] = "unverified"
        payload["banner"] = "Imported by you from a local file; not reviewed. UNVERIFIED / INCOMPLETE."
    return payload


def cleanup_pending(runtime_root: Path) -> None:
    root = pending_root(runtime_root)
    if not root.is_dir():
        return
    cutoff = datetime.now(timezone.utc) - PENDING_TTL
    for path in root.glob("*"):
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        except OSError:
            continue
        if mtime < cutoff:
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)


def preview_import(
    data: bytes,
    *,
    runtime_root: Path,
    data_root: Path,
    filename: str,
    strip_annotations: bool,
    conn: sqlite3.Connection,
) -> dict[str, Any]:
    cleanup_pending(runtime_root)
    parsed = parse_collection_bytes(
        data,
        strip_annotations=strip_annotations,
        preserve_local_view=not strip_annotations,
    )
    preview_id = uuid.uuid4().hex
    pending = pending_root(runtime_root)
    pending.mkdir(parents=True, exist_ok=True)
    dest = pending / f"{preview_id}.pgn"
    dest.write_bytes(data)
    meta = {
        "preview_id": preview_id,
        "filename": Path(filename or "import.pgn").name,
        "strip_annotations": bool(strip_annotations),
        "source_sha256": parsed["source_sha256"],
        "created_at": utc_now_iso(),
    }
    (pending / f"{preview_id}.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    candidates = all_candidates(conn, data_root)
    detection = detect_dominant_player(parsed["games"], candidates)
    existing = conn.execute(
        "SELECT id, title, game_count FROM pgn_collections WHERE source_sha256 = ? AND source_type = 'user_local_import'",
        (parsed["source_sha256"],),
    ).fetchone()
    rounds = sorted({game["round_label"] for game in parsed["games"] if game.get("round_label") not in {None, "", "?"}})
    unknown_rounds = all(game.get("round_label") in {None, "", "?"} for game in parsed["games"])
    sections = sorted({game["event_label"] for game in parsed["games"] if game.get("event_label")})
    players = sorted({name for game in parsed["games"] for name in (game["white_name"], game["black_name"]) if name})
    results: dict[str, int] = {}
    for game in parsed["games"]:
        results[game["result"]] = results.get(game["result"], 0) + 1
    warnings = []
    if parsed["encoding"] in {"latin-1", "windows-1252"}:
        warnings.append("Decoded as Latin-1/Windows-1252")
    for game in parsed["games"]:
        for warning in game.get("warnings") or []:
            warnings.append(f"Game {game['game_index']}: {warning}")
        if not game.get("replay_ok"):
            warnings.append(f"Game {game['game_index']}: {game.get('replay_error')}")
    first_games = [
        {
            "game_index": game["game_index"],
            "white": game["white_name"],
            "black": game["black_name"],
            "round": game["round_label"] if game["round_label"] not in {"", "?"} else "Round not recorded",
            "result": game["result"],
        }
        for game in parsed["games"][:10]
    ]
    dominant = detection.get("dominant") or {}
    return {
        "ok": True,
        "preview_id": preview_id,
        "filename": meta["filename"],
        "source_sha256": parsed["source_sha256"],
        "source_bytes": parsed["source_bytes"],
        "encoding": parsed["encoding"],
        "line_endings": parsed["line_endings"],
        "game_count": parsed["game_count"],
        "replayable": parsed["totals"]["replayable"],
        "unreplayable": parsed["totals"]["unreplayable"],
        "rounds": rounds,
        "rounds_recorded": not unknown_rounds,
        "sections": sections,
        "players": players,
        "player_count": len(players),
        "results": results,
        "strip_annotations": bool(strip_annotations),
        "stripped": parsed["totals"],
        "already_imported": dict(existing) if existing else None,
        "dominant_player": {
            "display_name": dominant.get("display_name"),
            "player_id": dominant.get("player_id"),
            "games": dominant.get("games"),
            "white": dominant.get("white"),
            "black": dominant.get("black"),
            "spellings": dominant.get("spellings") or {},
            "suggest_player": detection.get("suggest_player"),
            "suggested_kind": detection.get("suggested_kind"),
        },
        "name_variants": detection.get("variants") or [],
        "filename_hint": filename_player_hint(meta["filename"], candidates),
        "warnings": warnings[:40],
        "first_games": first_games,
        "disclaimer": LOCAL_IMPORT_DISCLAIMER,
    }


def _slugify(text: str) -> str:
    folded = matching_fold(text).replace(",", " ").replace(".", " ")
    cleaned = "".join(ch if ch.isalnum() else "-" for ch in folded)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-") or "imported"


def confirm_import(
    *,
    conn: sqlite3.Connection,
    runtime_root: Path,
    data_root: Path,
    preview_id: str,
    target: dict[str, Any],
    strip_annotations: bool,
    disclaimer_accepted: bool,
) -> dict[str, Any]:
    if not disclaimer_accepted:
        raise ValueError("local import disclaimer must be accepted")
    pending = pending_root(runtime_root)
    pgn_path = pending / f"{preview_id}.pgn"
    meta_path = pending / f"{preview_id}.json"
    if not pgn_path.is_file() or not meta_path.is_file():
        raise FileNotFoundError("preview not found or expired")
    meta = load_json(meta_path)
    data = pgn_path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != meta.get("source_sha256"):
        raise ValueError("pending PGN bytes changed after preview")
    existing = conn.execute(
        "SELECT * FROM pgn_collections WHERE source_sha256 = ? AND source_type = 'user_local_import'",
        (digest,),
    ).fetchone()
    if existing:
        conn.execute(
            """
            INSERT INTO pgn_import_log(collection_id, source_sha256, action, games_added, games_skipped_duplicate, at)
            VALUES (?, ?, 'reimport_noop', 0, ?, ?)
            """,
            (existing["id"], digest, existing["game_count"], utc_now_iso()),
        )
        conn.commit()
        return {
            "ok": True,
            "noop": True,
            "collection_id": existing["id"],
            "message": f"This file is already imported ({existing['game_count']} games). Nothing to add.",
        }
    parsed = parse_collection_bytes(
        data,
        strip_annotations=strip_annotations,
        preserve_local_view=not strip_annotations,
    )
    kind = str(target.get("collection_kind") or "custom")
    tournament_id = str(target.get("tournament_id") or "") or None
    player_id = str(target.get("player_id") or "") or None
    title = str(target.get("title") or meta.get("filename") or "Imported collection")
    dominant_name = target.get("dominant_player_name")
    now = utc_now_iso()
    if not tournament_id:
        tournament_id = "unassigned" if kind != "player" else f"player-scope.{player_id or 'unassigned'}"
    collection_id = f"col.user.{digest[:12]}"
    stored_dir = imports_root(runtime_root) / "pgn"
    stored_dir.mkdir(parents=True, exist_ok=True)
    stored = stored_dir / f"{digest}.pgn"
    if not stored.exists():
        shutil.copy2(pgn_path, stored)
    candidates = all_candidates(conn, data_root)
    games_added = 0
    skipped = 0
    try:
        conn.execute("BEGIN IMMEDIATE")
        if kind == "tournament" and target.get("create_tournament"):
            tournament_id = f"user-tournament.{_slugify(title)}"
            conn.execute(
                "INSERT OR IGNORE INTO user_tournaments(id, title, event_label, created_at, completeness) VALUES (?, ?, ?, ?, 'unverified')",
                (tournament_id, title, target.get("event_label"), now),
            )
        if kind == "player" and target.get("create_player"):
            display = str(target.get("dominant_player_name") or title)
            player_id = f"user-player.{_slugify(display)}"
            conn.execute(
                "INSERT OR IGNORE INTO user_players(id, display_name, aliases_json, created_at, completeness) VALUES (?, ?, ?, ?, 'unverified')",
                (player_id, display, json.dumps([display], ensure_ascii=False), now),
            )
            dominant_name = display
            if not target.get("tournament_id"):
                tournament_id = f"player-scope.{player_id}"
        _insert_collection(
            conn,
            {
                "id": collection_id,
                "tournament_id": tournament_id,
                "collection_kind": kind,
                "player_id": player_id,
                "dominant_player_name": dominant_name,
                "title": title,
                "source_type": "user_local_import",
                "source_filename": meta.get("filename") or "import.pgn",
                "stored_relpath": f"imports/pgn/{digest}.pgn",
                "source_sha256": digest,
                "source_bytes": len(data),
                "encoding": parsed["encoding"],
                "line_endings": parsed["line_endings"],
                "provenance": "Imported by you from a local file; not reviewed.",
                "rights_note": LOCAL_IMPORT_DISCLAIMER,
                "rights_status": "user_local_unreviewed",
                "annotations_stripped": 1 if strip_annotations else 0,
                "cleaning_policy_applied": "user_local_stripped" if strip_annotations else "user_local_preserved",
                "local_import_disclaimer_accepted": 1,
                "game_count": parsed["game_count"],
                "imported_at": now,
                "parser_version": parsed["parser_version"],
            },
        )
        detection = detect_dominant_player(parsed["games"], candidates)
        for variant in detection.get("variants") or []:
            conn.execute(
                """
                INSERT OR REPLACE INTO collection_name_variants(
                    collection_id, raw_name, normalized_name, resolved_player_id, match_status, appearance_count
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    collection_id,
                    variant["raw_name"],
                    variant["normalized_name"],
                    variant.get("resolved_player_id"),
                    variant["match_status"],
                    variant["appearance_count"],
                ),
            )
        index = stage1_link_index(data_root)
        for game in parsed["games"]:
            linked = match_stage1(game, index)
            game_id, duplicate = _upsert_game(
                conn,
                tournament_id=tournament_id,
                game=game,
                linked_slug=(linked or {}).get("slug"),
                completeness="unverified",
            )
            if duplicate:
                skipped += 1
            else:
                games_added += 1
            round_label, round_source = _round_source(game, linked)
            perspective = {}
            if kind == "player" and player_id:
                perspective = player_perspective(game, player_id, candidates)
            conn.execute(
                """
                INSERT OR REPLACE INTO collection_games(
                    collection_id, game_id, game_index, round_label, round_source, round_sort_key,
                    raw_game_sha256, annotations_stripped, stripped_comment_count,
                    stripped_variation_count, stripped_nag_count, stripped_glyph_count,
                    stripped_tag_count, duplicate_of_existing, played_as, opponent_name,
                    opponent_key, year, eco, result, player_outcome, date_sort_key, local_view_pgn
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    collection_id,
                    game_id,
                    game["game_index"],
                    round_label,
                    round_source,
                    game["round_sort_key"],
                    game["raw_game_sha256"],
                    1 if strip_annotations else 0,
                    game["stripped_comment_count"],
                    game["stripped_variation_count"],
                    game["stripped_nag_count"],
                    game["stripped_glyph_count"],
                    game["stripped_tag_count"],
                    1 if duplicate else 0,
                    perspective.get("played_as"),
                    perspective.get("opponent_name"),
                    perspective.get("opponent_key"),
                    game.get("year") or "",
                    game.get("eco") or "",
                    game.get("result") or "",
                    perspective.get("player_outcome"),
                    game.get("date_sort_key") or "",
                    None if strip_annotations else game.get("local_view_pgn"),
                ),
            )
        conn.execute(
            """
            INSERT INTO pgn_import_log(collection_id, source_sha256, action, games_added, games_skipped_duplicate, at)
            VALUES (?, ?, 'import', ?, ?, ?)
            """,
            (collection_id, digest, games_added, skipped, now),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    pgn_path.unlink(missing_ok=True)
    meta_path.unlink(missing_ok=True)
    return {
        "ok": True,
        "noop": False,
        "collection_id": collection_id,
        "games_added": games_added,
        "games_skipped_duplicate": skipped,
        "game_count": parsed["game_count"],
        "collection_kind": kind,
        "title": title,
        "message": f"Imported {parsed['game_count']} games into {title}.",
    }


def cancel_preview(runtime_root: Path, preview_id: str) -> None:
    pending = pending_root(runtime_root)
    for suffix in (".pgn", ".json"):
        path = pending / f"{preview_id}{suffix}"
        if path.exists():
            path.unlink()


def sidecar_for_ids(data_root: Path) -> dict[str, dict[str, Any]]:
    mapping: dict[str, dict[str, Any]] = {}
    for _path, sidecar in list_bundled_sidecars(data_root):
        for key in (
            sidecar.get("tournament_id"),
            sidecar.get("catalog_id"),
            sidecar.get("article_slug"),
            sidecar.get("catalog_slug"),
            sidecar.get("id"),
        ):
            if key:
                mapping[str(key)] = sidecar
    return mapping
