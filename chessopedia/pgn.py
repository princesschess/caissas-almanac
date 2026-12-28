"""Offline PGN parser and legal SAN replayer. Never invents missing moves."""

from __future__ import annotations

import re
from typing import Any

from chessopedia.chessboard import (
    ChessError,
    apply_move,
    parse_san,
    square_name,
    start_board,
)

TAG_RE = re.compile(r'^\[([A-Za-z0-9_]+)\s+"(.*)"\]\s*$')
MOVE_NUMBER_RE = re.compile(r"^\d+\.(\.\.)?$")
ATTACHED_MOVE_RE = re.compile(r"^\d+\.(?:\.\.)?")
RESULT_TOKENS = {"1-0", "0-1", "1/2-1/2", "*"}
NAG_RE = re.compile(r"^\$\d+$")


class PgnError(ValueError):
    """Raised when a PGN cannot be parsed or replayed."""


def _strip_comments_and_variations(text: str) -> str:
    out: list[str] = []
    i = 0
    depth = 0
    while i < len(text):
        char = text[i]
        if char == "{":
            end = text.find("}", i + 1)
            if end < 0:
                raise PgnError("unterminated PGN comment")
            i = end + 1
            continue
        if char == ";":
            end = text.find("\n", i + 1)
            i = len(text) if end < 0 else end + 1
            continue
        if char == "(":
            depth += 1
            i += 1
            continue
        if char == ")":
            if depth == 0:
                raise PgnError("unbalanced PGN variation")
            depth -= 1
            i += 1
            continue
        if depth == 0:
            out.append(char)
        i += 1
    if depth:
        raise PgnError("unterminated PGN variation")
    return "".join(out)


def parse_pgn(text: str) -> dict[str, Any]:
    if text is None or not str(text).strip():
        raise PgnError("PGN is empty")
    raw = str(text).replace("\r\n", "\n").replace("\r", "\n")
    tags: dict[str, str] = {}
    body_lines: list[str] = []
    in_body = False
    for line in raw.split("\n"):
        stripped = line.strip()
        if not in_body:
            if not stripped:
                if tags:
                    in_body = True
                continue
            match = TAG_RE.match(stripped)
            if match:
                tags[match.group(1)] = match.group(2)
                continue
            in_body = True
        body_lines.append(line)
    body = _strip_comments_and_variations("\n".join(body_lines))
    tokens = [tok for tok in body.replace("\n", " ").split() if tok]
    moves: list[str] = []
    result = tags.get("Result")
    for token in tokens:
        if token in RESULT_TOKENS:
            result = token
            continue
        if MOVE_NUMBER_RE.match(token) or NAG_RE.match(token):
            continue
        if token.endswith(".") and token[:-1].isdigit():
            continue
        attached = ATTACHED_MOVE_RE.match(token)
        if attached:
            token = token[attached.end() :]
            if not token:
                continue
        moves.append(token)
    return {
        "tags": tags,
        "moves": moves,
        "result": result,
        "date": tags.get("Date"),
        "raw": raw,
    }


def replay_pgn(text: str) -> dict[str, Any]:
    """Replay a PGN legally. Stops at the first bad ply and never invents moves."""
    try:
        parsed = parse_pgn(text)
    except PgnError as exc:
        return {
            "ok": False,
            "error": str(exc),
            "tags": {},
            "plies": [],
            "fen": start_board().fen(),
            "stopped_at": 0,
        }
    board = start_board()
    plies: list[dict[str, Any]] = [
        {
            "ply": 0,
            "san": None,
            "fen": board.fen(),
            "from": None,
            "to": None,
            "comment": None,
        }
    ]
    for index, san in enumerate(parsed["moves"], start=1):
        try:
            move = parse_san(board, san)
            board = apply_move(board, move)
        except ChessError as exc:
            return {
                "ok": False,
                "error": f"ply {index} ({san}): {exc}",
                "tags": parsed["tags"],
                "plies": plies,
                "fen": board.fen(),
                "stopped_at": index,
                "result": parsed["result"],
                "date": parsed["date"],
                "raw": parsed["raw"],
            }
        plies.append(
            {
                "ply": index,
                "san": move.san or san,
                "fen": board.fen(),
                "from": square_name(move.start),
                "to": square_name(move.end),
                "castle": move.castle,
                "promotion": move.promotion,
            }
        )
    return {
        "ok": True,
        "error": None,
        "tags": parsed["tags"],
        "plies": plies,
        "fen": board.fen(),
        "stopped_at": None,
        "result": parsed["result"],
        "date": parsed["date"],
        "raw": parsed["raw"],
        "move_count": len(parsed["moves"]),
    }


def load_and_replay(path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    return replay_pgn(text)
