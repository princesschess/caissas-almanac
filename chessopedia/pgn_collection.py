"""Multi-game PGN splitter, clean-room filter, and player-name matching.

Header tag pairs are tokenized separately from movetext. Variation, comment,
and NAG stripping never run across raw PGN text, so parentheses inside tag
values such as ``Thessaloniki ol (Women)`` stay intact.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable

from chessopedia.chessboard import START_FEN
from chessopedia.pgn import replay_pgn

PARSER_VERSION = "stage2-pgn-collection-v1"
MAX_IMPORT_BYTES = 26_214_400
MAX_IMPORT_GAMES = 20_000
SEVEN_TAG_ROSTER = ("Event", "Site", "Date", "Round", "White", "Black", "Result")
FACTUAL_TAGS = {
    "WhiteElo",
    "BlackElo",
    "ECO",
    "EventDate",
    "WhiteTitle",
    "BlackTitle",
    "WhiteFideId",
    "BlackFideId",
    "WhiteTeam",
    "BlackTeam",
    "Board",
    "FEN",
    "SetUp",
    "Variant",
    "PlyCount",
    "TimeControl",
    "UTCDate",
    "UTCTime",
}
QUARANTINE_PREFIXES = ("Source",)
QUARANTINE_TAGS = {"Annotator", "Comment", "Remark"}
RESULT_TOKENS = {"1-0", "0-1", "1/2-1/2", "*"}
MOVE_NUMBER_RE = re.compile(r"^\d+\.(\.\.)?$")
ATTACHED_MOVE_RE = re.compile(r"^\d+\.(?:\.\.)?")
NAG_RE = re.compile(r"^\$\d+$")
GLYPH_RE = re.compile(r"[!?]+$")
TAG_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


class CollectionParseError(ValueError):
    """Raised when a PGN collection cannot be read."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fold_text(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.casefold()


def normalize_name(name: str) -> str:
    folded = fold_text(name).strip()
    folded = re.sub(r"\s+", " ", folded)
    folded = re.sub(r"\s*,\s*", ",", folded)
    return folded


def normalize_event(event: str) -> str:
    return normalize_name(event)


def normalize_round(round_label: str) -> str:
    text = str(round_label or "").strip()
    if text in {"", "?", "-"}:
        return ""
    return text


def normalize_date(date_tag: str) -> str:
    text = str(date_tag or "").strip()
    if not text or set(text) <= {"?", "."}:
        return ""
    return text


def matching_fold(name: str) -> str:
    folded = fold_text(name).strip()
    folded = re.sub(r"\s+", " ", folded)
    folded = re.sub(r"\s*,\s*", ",", folded)
    folded = folded.replace(".", "")
    return folded


def split_person_name(name: str) -> tuple[str, str]:
    folded = matching_fold(name)
    if "," in folded:
        surname, given = folded.split(",", 1)
        return surname.strip(), given.strip()
    parts = folded.split()
    if len(parts) >= 2:
        return parts[-1], " ".join(parts[:-1])
    return folded, ""


def detect_line_endings(data: bytes) -> str:
    has_crlf = b"\r\n" in data
    stripped = data.replace(b"\r\n", b"")
    has_lf = b"\n" in stripped
    has_cr = b"\r" in stripped
    kinds = [name for flag, name in ((has_crlf, "crlf"), (has_lf, "lf"), (has_cr, "cr")) if flag]
    if len(kinds) > 1:
        return "mixed"
    return kinds[0] if kinds else "lf"


def decode_pgn_bytes(data: bytes) -> tuple[str, str]:
    if b"\x00" in data:
        raise CollectionParseError("PGN file contains NUL bytes")
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8"), "utf-8-bom"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    try:
        text = data.decode("windows-1252")
        encoding = "windows-1252"
    except UnicodeDecodeError:
        text = data.decode("latin-1")
        encoding = "latin-1"
    return text, encoding


def looks_like_pgn(text: str) -> bool:
    sample = text.lstrip()
    return "[Event" in text or "[White" in text or bool(re.search(r"\b1\.", sample))


def _normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _is_tag_start(line: str) -> bool:
    stripped = line.lstrip()
    return stripped.startswith("[") and not stripped.startswith("[%")


def parse_tag_pair(text: str) -> tuple[str, str] | None:
    raw = text.strip()
    if not raw.startswith("[") or "]" not in raw:
        return None
    inner = raw[1:]
    name_chars: list[str] = []
    i = 0
    while i < len(inner) and inner[i] not in " \t\"":
        name_chars.append(inner[i])
        i += 1
    name = "".join(name_chars)
    if not TAG_NAME_RE.match(name):
        return None
    while i < len(inner) and inner[i] in " \t":
        i += 1
    if i >= len(inner) or inner[i] != '"':
        return None
    i += 1
    value_chars: list[str] = []
    while i < len(inner):
        char = inner[i]
        if char == "\\" and i + 1 < len(inner):
            value_chars.append(inner[i + 1])
            i += 2
            continue
        if char == '"':
            i += 1
            break
        value_chars.append(char)
        i += 1
    else:
        return None
    while i < len(inner) and inner[i] in " \t":
        i += 1
    if i >= len(inner) or inner[i] != "]":
        return None
    return name, "".join(value_chars)


def _byte_lines(data: bytes) -> list[tuple[int, int, bytes]]:
    lines: list[tuple[int, int, bytes]] = []
    start = 0
    i = 0
    length = len(data)
    while i < length:
        if data[i] == 13:  # CR
            end = i + 2 if i + 1 < length and data[i + 1] == 10 else i + 1
            lines.append((start, end, data[start:end]))
            start = end
            i = end
            continue
        if data[i] == 10:  # LF
            end = i + 1
            lines.append((start, end, data[start:end]))
            start = end
            i = end
            continue
        i += 1
    if start < length or not lines:
        lines.append((start, length, data[start:length]))
    return lines


def split_games(data: bytes, encoding: str) -> list[dict[str, Any]]:
    codec = "utf-8" if encoding == "utf-8-bom" else encoding
    payload = data
    bom_shift = 0
    games: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    in_comment = False
    pending_tag = ""
    pending_start = 0

    def start_game(offset: int) -> dict[str, Any]:
        return {
            "tags": {},
            "tag_order": [],
            "movetext_lines": [],
            "warnings": [],
            "start": offset,
            "end": offset,
            "in_movetext": False,
        }

    def finish_game() -> None:
        nonlocal current
        if current is None:
            return
        if current["tags"] or current["movetext_lines"]:
            games.append(current)
        current = None

    for start, end, raw_line in _byte_lines(payload):
        abs_start = start + bom_shift
        abs_end = end + bom_shift
        decode_bytes = raw_line
        if encoding == "utf-8-bom" and abs_start == 0 and decode_bytes.startswith(b"\xef\xbb\xbf"):
            decode_bytes = decode_bytes[3:]
        try:
            line = decode_bytes.decode(codec)
        except UnicodeDecodeError:
            line = decode_bytes.decode("latin-1")
        line_text = _normalize_newlines(line).rstrip("\n")
        stripped = line_text.strip()

        if pending_tag:
            pending_tag += "\n" + line_text
            parsed = parse_tag_pair(pending_tag)
            if parsed:
                name, value = parsed
                if current is None:
                    current = start_game(pending_start)
                if current["in_movetext"] or name in current["tags"]:
                    current["end"] = pending_start
                    finish_game()
                    current = start_game(pending_start)
                current["tags"][name] = value
                current["tag_order"].append(name)
                current["warnings"].append("multi-line tag")
                current["end"] = abs_end
                pending_tag = ""
            continue

        if in_comment:
            if current is None:
                current = start_game(abs_start)
                current["in_movetext"] = True
            current["movetext_lines"].append(line_text)
            current["end"] = abs_end
            if "}" in line_text:
                in_comment = False
            continue

        if stripped.startswith("%"):
            if current is not None:
                current["warnings"].append("escape line skipped")
                current["end"] = abs_end
            continue

        if not stripped:
            if current is not None:
                current["end"] = abs_end
            continue

        if _is_tag_start(line_text):
            parsed = parse_tag_pair(line_text)
            if parsed is None and '"' in line_text and not line_text.rstrip().endswith("]"):
                pending_tag = line_text
                pending_start = abs_start
                continue
            if parsed is None:
                if current is None:
                    current = start_game(abs_start)
                current["in_movetext"] = True
                current["movetext_lines"].append(line_text)
                current["end"] = abs_end
                continue
            name, value = parsed
            if current is None:
                current = start_game(abs_start)
            elif current["in_movetext"] or name in current["tags"]:
                current["end"] = abs_start
                finish_game()
                current = start_game(abs_start)
            current["tags"][name] = value
            current["tag_order"].append(name)
            current["end"] = abs_end
            continue

        if current is None:
            current = start_game(abs_start)
            current["warnings"].append("movetext with no tags")
        current["in_movetext"] = True
        current["movetext_lines"].append(line_text)
        current["end"] = abs_end
        if "{" in line_text and "}" not in line_text.split("{", 1)[-1]:
            in_comment = True

    if pending_tag:
        if current is None:
            current = start_game(pending_start)
        current["warnings"].append("unterminated multi-line tag")
    finish_game()
    return games


def strip_movetext(movetext: str) -> dict[str, Any]:
    """Strip comments, variations, NAGs, and glyphs from movetext only."""
    comments = 0
    variations = 0
    nags = 0
    glyphs = 0
    out: list[str] = []
    i = 0
    depth = 0
    comment_depth = 0
    text = movetext
    while i < len(text):
        char = text[i]
        if comment_depth > 0:
            if char == "{":
                comment_depth += 1
            elif char == "}":
                comment_depth -= 1
            i += 1
            continue
        if char == "{":
            if depth == 0:
                comments += 1
            comment_depth = 1
            i += 1
            continue
        if char == ";":
            if depth == 0:
                comments += 1
            end = text.find("\n", i + 1)
            i = len(text) if end < 0 else end + 1
            if depth == 0:
                out.append("\n")
            continue
        if char == "(":
            if depth == 0:
                variations += 1
            depth += 1
            i += 1
            continue
        if char == ")":
            if depth:
                depth -= 1
            i += 1
            continue
        if depth == 0:
            out.append(char)
        i += 1
    cleaned = "".join(out)
    tokens: list[str] = []
    result = None
    for raw_token in cleaned.replace("\n", " ").split():
        token = raw_token
        if token in RESULT_TOKENS:
            result = token
            continue
        if NAG_RE.match(token):
            nags += 1
            continue
        if MOVE_NUMBER_RE.match(token) or (token.endswith(".") and token[:-1].isdigit()):
            continue
        attached = ATTACHED_MOVE_RE.match(token)
        if attached:
            token = token[attached.end() :]
            if not token:
                continue
        stripped = GLYPH_RE.sub("", token)
        if stripped != token:
            glyphs += 1
            token = stripped
        if token:
            tokens.append(token)
    return {
        "tokens": tokens,
        "result": result,
        "stripped_comment_count": comments,
        "stripped_variation_count": variations,
        "stripped_nag_count": nags,
        "stripped_glyph_count": glyphs,
    }


def _wrap_movetext(tokens: list[str], result: str) -> str:
    words = list(tokens) + [result]
    lines: list[str] = []
    current = ""
    move_no = 1
    white_to_move = True
    rendered: list[str] = []
    for token in tokens:
        if white_to_move:
            rendered.append(f"{move_no}. {token}")
        else:
            rendered.append(token)
            move_no += 1
        white_to_move = not white_to_move
    rendered.append(result)
    for word in rendered:
        candidate = word if not current else f"{current} {word}"
        if len(candidate) > 80 and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return "\n".join(lines)


def classify_tags(tags: dict[str, str]) -> tuple[dict[str, str], dict[str, str], int]:
    kept: dict[str, str] = {}
    quarantined: dict[str, str] = {}
    for name, value in tags.items():
        if name in SEVEN_TAG_ROSTER or name in FACTUAL_TAGS:
            if name == "Variant" and value and value != "Standard":
                quarantined[name] = value
                continue
            kept[name] = value
            continue
        if name in QUARANTINE_TAGS or name.startswith(QUARANTINE_PREFIXES):
            quarantined[name] = value
            continue
        quarantined[name] = value
    return kept, quarantined, len(quarantined)


def _escape_tag_value(value: Any) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"')


def canonical_clean_pgn(kept: dict[str, str], tokens: list[str], result: str) -> str:
    lines: list[str] = []
    for name in SEVEN_TAG_ROSTER:
        if name in kept:
            lines.append(f'[{name} "{_escape_tag_value(kept[name])}"]')
        elif name == "Result":
            lines.append(f'[Result "{_escape_tag_value(result)}"]')
    extras = sorted(name for name in kept if name not in SEVEN_TAG_ROSTER)
    for name in extras:
        lines.append(f'[{name} "{_escape_tag_value(kept[name])}"]')
    body = _wrap_movetext(tokens, result)
    return "\n".join(lines) + "\n\n" + body + "\n"


def canonical_movetext(tokens: list[str], result: str) -> str:
    return _wrap_movetext(tokens, result) + "\n"


def round_sort_key(round_label: str, game_index: int) -> str:
    normalized = normalize_round(round_label)
    if not normalized:
        return f"9999.{game_index:04d}"
    parts = normalized.split(".")
    padded: list[str] = []
    for part in parts:
        if part.isdigit():
            padded.append(f"{int(part):04d}")
        else:
            padded.append(part)
    return ".".join(padded)


def date_sort_key(date_tag: str, game_index: int) -> str:
    text = str(date_tag or "")
    year = text[:4] if len(text) >= 4 and text[:4].isdigit() else "9999"
    month = text[5:7] if len(text) >= 7 and text[5:7].isdigit() else "00"
    day = text[8:10] if len(text) >= 10 and text[8:10].isdigit() else "00"
    return f"{year}.{month}.{day}.{game_index:05d}"


def year_from_date(date_tag: str) -> str:
    text = str(date_tag or "")
    return text[:4] if len(text) >= 4 and text[:4].isdigit() else ""


def move_hash(start_fen: str, mainline_san: str, result: str) -> str:
    payload = f"{start_fen}\n{mainline_san}\n{result}".encode("utf-8")
    return sha256_bytes(payload)


def dedupe_key(
    white: str,
    black: str,
    event: str,
    round_label: str,
    date_tag: str,
    hashed_moves: str,
) -> str:
    payload = "|".join(
        [
            normalize_name(white),
            normalize_name(black),
            normalize_event(event),
            normalize_round(round_label),
            normalize_date(date_tag),
            hashed_moves,
        ]
    )
    return sha256_bytes(payload.encode("utf-8"))


def inspect_bytes(data: bytes) -> dict[str, Any]:
    if len(data) > MAX_IMPORT_BYTES:
        raise CollectionParseError("PGN file is larger than 25 MB")
    text, encoding = decode_pgn_bytes(data)
    if not looks_like_pgn(text):
        raise CollectionParseError("File does not look like PGN")
    return {
        "source_sha256": sha256_bytes(data),
        "source_bytes": len(data),
        "encoding": encoding,
        "line_endings": detect_line_endings(data),
        "text": text,
    }


def parse_collection_bytes(
    data: bytes,
    *,
    strip_annotations: bool = True,
    preserve_local_view: bool = False,
) -> dict[str, Any]:
    meta = inspect_bytes(data)
    raw_games = split_games(data, meta["encoding"])
    if len(raw_games) > MAX_IMPORT_GAMES:
        raise CollectionParseError("PGN file contains more than 20,000 games")
    games: list[dict[str, Any]] = []
    cleaned_chunks: list[str] = []
    totals = {
        "stripped_comment_count": 0,
        "stripped_variation_count": 0,
        "stripped_nag_count": 0,
        "stripped_glyph_count": 0,
        "stripped_tag_count": 0,
        "replayable": 0,
        "unreplayable": 0,
    }
    for index, raw in enumerate(raw_games, start=1):
        slice_bytes = data[raw["start"] : raw["end"]]
        movetext = "\n".join(raw["movetext_lines"])
        stripped = strip_movetext(movetext)
        kept, quarantined, stripped_tags = classify_tags(raw["tags"])
        result = kept.get("Result") or stripped["result"] or "*"
        if stripped["result"] and kept.get("Result") and stripped["result"] != kept.get("Result"):
            raw["warnings"].append("movetext result disagrees with Result tag")
        start_fen = kept.get("FEN") if kept.get("SetUp") == "1" and kept.get("FEN") else START_FEN
        clean_pgn = canonical_clean_pgn(kept, stripped["tokens"], result)
        replay = replay_pgn(clean_pgn)
        replay_ok = bool(replay.get("ok"))
        canonical_sans: list[str] = []
        if replay_ok:
            canonical_sans = [ply["san"] for ply in replay.get("plies") or [] if ply.get("san")]
            totals["replayable"] += 1
        else:
            totals["unreplayable"] += 1
        mainline_san = " ".join(canonical_sans if replay_ok else stripped["tokens"])
        hashed = move_hash(start_fen, mainline_san, result) if replay_ok else None
        key = (
            dedupe_key(
                kept.get("White", ""),
                kept.get("Black", ""),
                kept.get("Event", ""),
                kept.get("Round", ""),
                kept.get("Date", ""),
                hashed,
            )
            if hashed
            else None
        )
        annotations_present = any(
            stripped[name]
            for name in (
                "stripped_comment_count",
                "stripped_variation_count",
                "stripped_nag_count",
                "stripped_glyph_count",
            )
        ) or bool(stripped_tags)
        local_view = None
        if preserve_local_view and not strip_annotations:
            local_view = _normalize_newlines(
                data[raw["start"] : raw["end"]].decode(
                    "utf-8" if meta["encoding"] in {"utf-8", "utf-8-bom"} else meta["encoding"],
                    errors="replace",
                )
            )
        ply_count = len(canonical_sans)
        possible_forfeit = replay_ok and ply_count <= 1 and result in {"1-0", "0-1"}
        game = {
            "game_index": index,
            "tags": dict(raw["tags"]),
            "kept_headers": kept,
            "quarantined_tags": quarantined,
            "white_name": raw["tags"].get("White", ""),
            "black_name": raw["tags"].get("Black", ""),
            "event_label": raw["tags"].get("Event", ""),
            "site_label": raw["tags"].get("Site", ""),
            "date_tag": raw["tags"].get("Date", ""),
            "round_label": raw["tags"].get("Round", ""),
            "result": result,
            "eco": raw["tags"].get("ECO", ""),
            "clean_pgn": clean_pgn,
            "mainline_san": mainline_san,
            "move_hash": hashed,
            "dedupe_key": key,
            "replay_ok": replay_ok,
            "replay_error": None if replay_ok else (replay.get("error") or "Score could not be replayed; no moves invented"),
            "raw_game_sha256": sha256_bytes(slice_bytes),
            "round_sort_key": round_sort_key(raw["tags"].get("Round", ""), index),
            "date_sort_key": date_sort_key(raw["tags"].get("Date", ""), index),
            "year": year_from_date(raw["tags"].get("Date", "")),
            "warnings": list(raw["warnings"]),
            "stripped_comment_count": stripped["stripped_comment_count"],
            "stripped_variation_count": stripped["stripped_variation_count"],
            "stripped_nag_count": stripped["stripped_nag_count"],
            "stripped_glyph_count": stripped["stripped_glyph_count"],
            "stripped_tag_count": stripped_tags,
            "annotations_stripped": int(annotations_present and strip_annotations),
            "local_view_pgn": local_view,
            "cleaned_movetext_sha256": sha256_bytes(canonical_movetext(stripped["tokens"], result).encode("utf-8")),
            "possible_forfeit": possible_forfeit,
            "ply_count": ply_count,
        }
        if possible_forfeit:
            game["warnings"].append("possible forfeit or unplayed miniature; not treated as a normal one-move game")
        games.append(game)
        cleaned_chunks.append(clean_pgn.rstrip() + "\n")
        for field in (
            "stripped_comment_count",
            "stripped_variation_count",
            "stripped_nag_count",
            "stripped_glyph_count",
            "stripped_tag_count",
        ):
            totals[field] += game[field]
    cleaned_archive = "\n".join(chunk.rstrip() + "\n" for chunk in cleaned_chunks)
    if cleaned_archive and not cleaned_archive.endswith("\n"):
        cleaned_archive += "\n"
    return {
        **{key: meta[key] for key in ("source_sha256", "source_bytes", "encoding", "line_endings")},
        "games": games,
        "game_count": len(games),
        "cleaned_archive_sha256": sha256_bytes(cleaned_archive.encode("utf-8")),
        "cleaned_archive": cleaned_archive,
        "totals": totals,
        "parser_version": PARSER_VERSION,
    }


def parse_collection_file(path: Path, **kwargs: Any) -> dict[str, Any]:
    return parse_collection_bytes(path.read_bytes(), **kwargs)


def person_candidates(catalog: Iterable[dict[str, Any]], extra: Iterable[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    people: dict[str, dict[str, Any]] = {}
    for item in catalog:
        if item.get("kind") != "person":
            continue
        player_id = item.get("id") or f"catalog.{item.get('slug')}"
        aliases = [item.get("title") or "", *(item.get("aliases") or [])]
        people[player_id] = {
            "player_id": player_id,
            "display_name": item.get("title") or item.get("slug"),
            "aliases": [alias for alias in aliases if alias],
            "slug": item.get("slug"),
        }
    for item in extra or []:
        player_id = item.get("player_id") or item.get("id")
        if not player_id:
            continue
        people[player_id] = {
            "player_id": player_id,
            "display_name": item.get("display_name") or item.get("title"),
            "aliases": list(item.get("aliases") or []),
            "slug": item.get("slug"),
        }
    return list(people.values())


def resolve_player_name(raw_name: str, candidates: list[dict[str, Any]]) -> dict[str, Any]:
    folded = matching_fold(raw_name)
    surname, given = split_person_name(raw_name)
    exact: list[dict[str, Any]] = []
    prefix: list[dict[str, Any]] = []
    initial: list[dict[str, Any]] = []
    for candidate in candidates:
        alias_folds = {matching_fold(alias) for alias in candidate.get("aliases") or []}
        alias_folds.add(matching_fold(candidate.get("display_name") or ""))
        if folded in alias_folds:
            exact.append(candidate)
            continue
        for alias in alias_folds:
            cand_surname, cand_given = split_person_name(alias if "," in alias else alias)
            if "," not in alias:
                parts = matching_fold(alias).split()
                if len(parts) >= 2:
                    cand_surname, cand_given = parts[-1], " ".join(parts[:-1])
            if cand_surname != surname or not given or not cand_given:
                continue
            given_token = given.replace(" ", "")
            cand_token = cand_given.replace(" ", "")
            if len(given_token) >= 2 and cand_token.startswith(given_token):
                prefix.append(candidate)
                break
            if len(given_token) == 1 and cand_token.startswith(given_token):
                initial.append(candidate)
                break
    def unique(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        for row in rows:
            if row["player_id"] in seen:
                continue
            seen.add(row["player_id"])
            out.append(row)
        return out

    exact = unique(exact)
    prefix = unique(prefix)
    initial = unique(initial)
    if len(exact) == 1:
        return {"status": "exact_alias", "player_id": exact[0]["player_id"], "display_name": exact[0]["display_name"]}
    if len(exact) > 1:
        return {"status": "ambiguous", "player_id": None, "display_name": None, "candidates": [row["player_id"] for row in exact]}
    if len(prefix) == 1:
        return {"status": "prefix_given", "player_id": prefix[0]["player_id"], "display_name": prefix[0]["display_name"]}
    if len(prefix) > 1:
        return {"status": "ambiguous", "player_id": None, "display_name": None, "candidates": [row["player_id"] for row in prefix]}
    if len(initial) == 1:
        return {"status": "initial", "player_id": initial[0]["player_id"], "display_name": initial[0]["display_name"]}
    if len(initial) > 1:
        return {"status": "ambiguous", "player_id": None, "display_name": None, "candidates": [row["player_id"] for row in initial]}
    return {"status": "unmatched", "player_id": None, "display_name": None}


def detect_dominant_player(games: list[dict[str, Any]], candidates: list[dict[str, Any]]) -> dict[str, Any]:
    clusters: dict[str, dict[str, Any]] = {}
    variants: dict[str, dict[str, Any]] = {}
    for game in games:
        seen_in_game: set[str] = set()
        for side in ("white_name", "black_name"):
            raw = game.get(side) or ""
            resolved = resolve_player_name(raw, candidates)
            if resolved["status"] == "ambiguous":
                cluster_id = f"ambiguous:{matching_fold(raw)}"
            elif resolved.get("player_id"):
                cluster_id = resolved["player_id"]
            else:
                cluster_id = f"written:{matching_fold(raw)}"
            cluster = clusters.setdefault(
                cluster_id,
                {
                    "cluster_id": cluster_id,
                    "player_id": resolved.get("player_id"),
                    "display_name": resolved.get("display_name") or raw,
                    "games": 0,
                    "white": 0,
                    "black": 0,
                    "spellings": {},
                    "status": resolved["status"],
                },
            )
            variant = variants.setdefault(
                raw,
                {
                    "raw_name": raw,
                    "normalized_name": matching_fold(raw),
                    "resolved_player_id": resolved.get("player_id"),
                    "match_status": resolved["status"],
                    "appearance_count": 0,
                },
            )
            variant["appearance_count"] += 1
            cluster["spellings"][raw] = cluster["spellings"].get(raw, 0) + 1
            if cluster_id not in seen_in_game:
                cluster["games"] += 1
                seen_in_game.add(cluster_id)
            if side == "white_name":
                cluster["white"] += 1
            else:
                cluster["black"] += 1
    ranked = sorted(clusters.values(), key=lambda item: (-item["games"], item["display_name"] or ""))
    total = max(1, len(games))
    dominant = ranked[0] if ranked else None
    runner_up = ranked[1] if len(ranked) > 1 else None
    suggest_player = bool(
        dominant
        and dominant["games"] / total >= 0.90
        and (runner_up["games"] / total if runner_up else 0) <= 0.25
        and dominant.get("player_id")
    )
    return {
        "dominant": dominant,
        "runner_up": runner_up,
        "suggest_player": suggest_player,
        "suggested_kind": "player" if suggest_player else "tournament",
        "variants": list(variants.values()),
        "clusters": ranked,
    }


def player_perspective(
    game: dict[str, Any],
    player_id: str,
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    white = resolve_player_name(game.get("white_name") or "", candidates)
    black = resolve_player_name(game.get("black_name") or "", candidates)
    white_match = white.get("player_id") == player_id
    black_match = black.get("player_id") == player_id
    played_as = None
    opponent_name = None
    opponent_key = None
    if white_match and not black_match:
        played_as = "white"
        opponent_name = game.get("black_name")
        opponent_key = black.get("player_id") or matching_fold(opponent_name or "")
    elif black_match and not white_match:
        played_as = "black"
        opponent_name = game.get("white_name")
        opponent_key = white.get("player_id") or matching_fold(opponent_name or "")
    result = game.get("result") or "*"
    outcome = None
    if played_as and result == "1/2-1/2":
        outcome = "draw"
    elif played_as and result == "*":
        outcome = "unfinished"
    elif played_as == "white" and result == "1-0":
        outcome = "win"
    elif played_as == "white" and result == "0-1":
        outcome = "loss"
    elif played_as == "black" and result == "0-1":
        outcome = "win"
    elif played_as == "black" and result == "1-0":
        outcome = "loss"
    return {
        "played_as": played_as,
        "opponent_name": opponent_name,
        "opponent_key": opponent_key,
        "year": game.get("year") or "",
        "eco": game.get("eco") or "",
        "result": result,
        "player_outcome": outcome,
        "date_sort_key": game.get("date_sort_key") or "",
    }


def filename_player_hint(filename: str, candidates: list[dict[str, Any]]) -> str | None:
    stem = Path(filename or "").stem
    folded = matching_fold(stem)
    for candidate in candidates:
        surname, given = split_person_name(candidate.get("display_name") or "")
        if not surname:
            continue
        compact = (surname + (given[:1] if given else "")).replace(" ", "")
        if folded.replace(" ", "") == compact or folded.replace(" ", "").startswith(surname.replace(" ", "")):
            return candidate.get("display_name")
    return None
