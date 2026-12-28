"""Offline chess board, legal moves, SAN, and FEN. Standard library only."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

FILES = "abcdefgh"
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

KNIGHT_DELTAS = ((1, 2), (1, -2), (-1, 2), (-1, -2), (2, 1), (2, -1), (-2, 1), (-2, -1))
KING_DELTAS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
BISHOP_DELTAS = ((1, 1), (1, -1), (-1, 1), (-1, -1))
ROOK_DELTAS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class ChessError(ValueError):
    """Raised when a FEN, SAN move, or board state is illegal."""


def square_index(name: str) -> int:
    if len(name) != 2 or name[0] not in FILES or name[1] not in "12345678":
        raise ChessError(f"invalid square {name!r}")
    return (int(name[1]) - 1) * 8 + FILES.index(name[0])


def square_name(index: int) -> str:
    return FILES[index % 8] + str(index // 8 + 1)


def file_of(index: int) -> int:
    return index % 8


def rank_of(index: int) -> int:
    return index // 8


def is_white(piece: str | None) -> bool:
    return bool(piece) and piece.isupper()


def is_black(piece: str | None) -> bool:
    return bool(piece) and piece.islower()


def color_of(piece: str | None) -> str | None:
    if not piece:
        return None
    return "w" if piece.isupper() else "b"


@dataclass
class Move:
    start: int
    end: int
    promotion: str | None = None
    castle: str | None = None
    en_passant: bool = False
    capture: bool = False
    san: str = ""

    @property
    def uci(self) -> str:
        promo = self.promotion.lower() if self.promotion else ""
        return square_name(self.start) + square_name(self.end) + promo


@dataclass
class Board:
    squares: list[str | None] = field(default_factory=lambda: [None] * 64)
    turn: str = "w"
    castling: str = "KQkq"
    ep_square: int | None = None
    halfmove: int = 0
    fullmove: int = 1

    def copy(self) -> "Board":
        return Board(
            squares=self.squares[:],
            turn=self.turn,
            castling=self.castling,
            ep_square=self.ep_square,
            halfmove=self.halfmove,
            fullmove=self.fullmove,
        )

    def piece_at(self, index: int) -> str | None:
        return self.squares[index]

    def king_square(self, color: str) -> int:
        target = "K" if color == "w" else "k"
        for index, piece in enumerate(self.squares):
            if piece == target:
                return index
        raise ChessError(f"missing {color} king")

    def fen(self) -> str:
        ranks: list[str] = []
        for rank in range(7, -1, -1):
            empty = 0
            row = ""
            for file in range(8):
                piece = self.squares[rank * 8 + file]
                if piece is None:
                    empty += 1
                else:
                    if empty:
                        row += str(empty)
                        empty = 0
                    row += piece
            if empty:
                row += str(empty)
            ranks.append(row)
        ep = square_name(self.ep_square) if self.ep_square is not None else "-"
        castle = self.castling or "-"
        return f"{'/'.join(ranks)} {self.turn} {castle} {ep} {self.halfmove} {self.fullmove}"


def parse_fen(fen: str) -> Board:
    parts = fen.strip().split()
    if len(parts) != 6:
        raise ChessError(f"FEN must have 6 fields: {fen!r}")
    placement, turn, castling, ep, halfmove, fullmove = parts
    rows = placement.split("/")
    if len(rows) != 8:
        raise ChessError(f"FEN placement must have 8 ranks: {fen!r}")
    squares: list[str | None] = [None] * 64
    for rank_from_top, row in enumerate(rows):
        rank = 7 - rank_from_top
        file = 0
        for char in row:
            if char.isdigit():
                file += int(char)
            elif char in "PNBRQKpnbrqk":
                if file > 7:
                    raise ChessError(f"FEN rank overflow: {row!r}")
                squares[rank * 8 + file] = char
                file += 1
            else:
                raise ChessError(f"invalid FEN character {char!r}")
        if file != 8:
            raise ChessError(f"FEN rank does not have 8 files: {row!r}")
    if turn not in {"w", "b"}:
        raise ChessError(f"invalid side to move {turn!r}")
    if castling != "-" and any(ch not in "KQkq" for ch in castling):
        raise ChessError(f"invalid castling rights {castling!r}")
    ep_square = None if ep == "-" else square_index(ep)
    try:
        half = int(halfmove)
        full = int(fullmove)
    except ValueError as exc:
        raise ChessError("FEN clocks must be integers") from exc
    board = Board(
        squares=squares,
        turn=turn,
        castling="" if castling == "-" else castling,
        ep_square=ep_square,
        halfmove=half,
        fullmove=full,
    )
    board.king_square("w")
    board.king_square("b")
    return board


def start_board() -> Board:
    return parse_fen(START_FEN)


def _on_board(file: int, rank: int) -> bool:
    return 0 <= file <= 7 and 0 <= rank <= 7


def _enemy(piece: str | None, color: str) -> bool:
    return bool(piece) and color_of(piece) != color


def _friendly(piece: str | None, color: str) -> bool:
    return bool(piece) and color_of(piece) == color


def is_attacked(board: Board, index: int, by_color: str) -> bool:
    file = file_of(index)
    rank = rank_of(index)
    pawn = "P" if by_color == "w" else "p"
    pawn_dir = -1 if by_color == "w" else 1
    for df in (-1, 1):
        f2, r2 = file + df, rank + pawn_dir
        if _on_board(f2, r2) and board.squares[r2 * 8 + f2] == pawn:
            return True
    knight = "N" if by_color == "w" else "n"
    for df, dr in KNIGHT_DELTAS:
        f2, r2 = file + df, rank + dr
        if _on_board(f2, r2) and board.squares[r2 * 8 + f2] == knight:
            return True
    king = "K" if by_color == "w" else "k"
    for df, dr in KING_DELTAS:
        f2, r2 = file + df, rank + dr
        if _on_board(f2, r2) and board.squares[r2 * 8 + f2] == king:
            return True
    bishop = "B" if by_color == "w" else "b"
    queen = "Q" if by_color == "w" else "q"
    rook = "R" if by_color == "w" else "r"
    for df, dr in BISHOP_DELTAS:
        f2, r2 = file + df, rank + dr
        while _on_board(f2, r2):
            piece = board.squares[r2 * 8 + f2]
            if piece:
                if piece in {bishop, queen}:
                    return True
                break
            f2 += df
            r2 += dr
    for df, dr in ROOK_DELTAS:
        f2, r2 = file + df, rank + dr
        while _on_board(f2, r2):
            piece = board.squares[r2 * 8 + f2]
            if piece:
                if piece in {rook, queen}:
                    return True
                break
            f2 += df
            r2 += dr
    return False


def in_check(board: Board, color: str | None = None) -> bool:
    side = color or board.turn
    enemy = "b" if side == "w" else "w"
    return is_attacked(board, board.king_square(side), enemy)


def _add_promotion_moves(moves: list[Move], start: int, end: int, capture: bool, color: str) -> None:
    for promo in ("Q", "R", "B", "N"):
        piece = promo if color == "w" else promo.lower()
        moves.append(Move(start=start, end=end, promotion=piece, capture=capture))


def _pseudo_moves(board: Board) -> list[Move]:
    moves: list[Move] = []
    color = board.turn
    for start, piece in enumerate(board.squares):
        if not piece or color_of(piece) != color:
            continue
        kind = piece.upper()
        file = file_of(start)
        rank = rank_of(start)
        if kind == "P":
            direction = 1 if color == "w" else -1
            start_rank = 1 if color == "w" else 6
            promo_rank = 7 if color == "w" else 0
            one = rank + direction
            if _on_board(file, one) and board.squares[one * 8 + file] is None:
                end = one * 8 + file
                if one == promo_rank:
                    _add_promotion_moves(moves, start, end, False, color)
                else:
                    moves.append(Move(start=start, end=end))
                    two = rank + 2 * direction
                    if rank == start_rank and board.squares[two * 8 + file] is None:
                        moves.append(Move(start=start, end=two * 8 + file))
            for df in (-1, 1):
                f2, r2 = file + df, rank + direction
                if not _on_board(f2, r2):
                    continue
                end = r2 * 8 + f2
                target = board.squares[end]
                if _enemy(target, color):
                    if r2 == promo_rank:
                        _add_promotion_moves(moves, start, end, True, color)
                    else:
                        moves.append(Move(start=start, end=end, capture=True))
                elif board.ep_square == end and target is None:
                    moves.append(Move(start=start, end=end, capture=True, en_passant=True))
        elif kind == "N":
            for df, dr in KNIGHT_DELTAS:
                f2, r2 = file + df, rank + dr
                if not _on_board(f2, r2):
                    continue
                end = r2 * 8 + f2
                target = board.squares[end]
                if _friendly(target, color):
                    continue
                moves.append(Move(start=start, end=end, capture=bool(target)))
        elif kind in {"B", "R", "Q"}:
            deltas: Iterable[tuple[int, int]]
            if kind == "B":
                deltas = BISHOP_DELTAS
            elif kind == "R":
                deltas = ROOK_DELTAS
            else:
                deltas = BISHOP_DELTAS + ROOK_DELTAS
            for df, dr in deltas:
                f2, r2 = file + df, rank + dr
                while _on_board(f2, r2):
                    end = r2 * 8 + f2
                    target = board.squares[end]
                    if _friendly(target, color):
                        break
                    moves.append(Move(start=start, end=end, capture=bool(target)))
                    if target:
                        break
                    f2 += df
                    r2 += dr
        elif kind == "K":
            for df, dr in KING_DELTAS:
                f2, r2 = file + df, rank + dr
                if not _on_board(f2, r2):
                    continue
                end = r2 * 8 + f2
                target = board.squares[end]
                if _friendly(target, color):
                    continue
                moves.append(Move(start=start, end=end, capture=bool(target)))
            moves.extend(_castle_moves(board, start, color))
    return moves


def _castle_moves(board: Board, king_start: int, color: str) -> list[Move]:
    moves: list[Move] = []
    enemy = "b" if color == "w" else "w"
    if in_check(board, color):
        return moves
    if color == "w" and king_start == square_index("e1"):
        if "K" in board.castling and board.squares[square_index("f1")] is None and board.squares[square_index("g1")] is None:
            if board.squares[square_index("h1")] == "R" and not is_attacked(board, square_index("f1"), enemy) and not is_attacked(board, square_index("g1"), enemy):
                moves.append(Move(start=king_start, end=square_index("g1"), castle="K"))
        if "Q" in board.castling and all(board.squares[square_index(name)] is None for name in ("b1", "c1", "d1")):
            if board.squares[square_index("a1")] == "R" and not is_attacked(board, square_index("d1"), enemy) and not is_attacked(board, square_index("c1"), enemy):
                moves.append(Move(start=king_start, end=square_index("c1"), castle="Q"))
    if color == "b" and king_start == square_index("e8"):
        if "k" in board.castling and board.squares[square_index("f8")] is None and board.squares[square_index("g8")] is None:
            if board.squares[square_index("h8")] == "r" and not is_attacked(board, square_index("f8"), enemy) and not is_attacked(board, square_index("g8"), enemy):
                moves.append(Move(start=king_start, end=square_index("g8"), castle="k"))
        if "q" in board.castling and all(board.squares[square_index(name)] is None for name in ("b8", "c8", "d8")):
            if board.squares[square_index("a8")] == "r" and not is_attacked(board, square_index("d8"), enemy) and not is_attacked(board, square_index("c8"), enemy):
                moves.append(Move(start=king_start, end=square_index("c8"), castle="q"))
    return moves


def apply_move(board: Board, move: Move) -> Board:
    nxt = board.copy()
    piece = nxt.squares[move.start]
    if not piece:
        raise ChessError("no piece on the starting square")
    color = color_of(piece)
    captured = nxt.squares[move.end]
    nxt.squares[move.start] = None
    if move.en_passant:
        capture_rank = rank_of(move.start)
        nxt.squares[capture_rank * 8 + file_of(move.end)] = None
        captured = "p" if color == "w" else "P"
    if move.castle:
        if move.castle == "K":
            nxt.squares[square_index("h1")] = None
            nxt.squares[square_index("f1")] = "R"
        elif move.castle == "Q":
            nxt.squares[square_index("a1")] = None
            nxt.squares[square_index("d1")] = "R"
        elif move.castle == "k":
            nxt.squares[square_index("h8")] = None
            nxt.squares[square_index("f8")] = "r"
        elif move.castle == "q":
            nxt.squares[square_index("a8")] = None
            nxt.squares[square_index("d8")] = "r"
    placed = move.promotion or piece
    nxt.squares[move.end] = placed
    rights = set(nxt.castling)
    if piece == "K":
        rights -= {"K", "Q"}
    elif piece == "k":
        rights -= {"k", "q"}
    if move.start == square_index("a1") or move.end == square_index("a1"):
        rights.discard("Q")
    if move.start == square_index("h1") or move.end == square_index("h1"):
        rights.discard("K")
    if move.start == square_index("a8") or move.end == square_index("a8"):
        rights.discard("q")
    if move.start == square_index("h8") or move.end == square_index("h8"):
        rights.discard("k")
    nxt.castling = "".join(ch for ch in "KQkq" if ch in rights)
    nxt.ep_square = None
    if piece.upper() == "P" and abs(rank_of(move.end) - rank_of(move.start)) == 2:
        mid_rank = (rank_of(move.end) + rank_of(move.start)) // 2
        nxt.ep_square = mid_rank * 8 + file_of(move.start)
    if piece.upper() == "P" or captured:
        nxt.halfmove = 0
    else:
        nxt.halfmove += 1
    if color == "b":
        nxt.fullmove += 1
    nxt.turn = "b" if board.turn == "w" else "w"
    return nxt


def legal_moves(board: Board) -> list[Move]:
    legal: list[Move] = []
    color = board.turn
    for move in _pseudo_moves(board):
        nxt = apply_move(board, move)
        if not in_check(nxt, color):
            legal.append(move)
    return legal


def _san_body(board: Board, move: Move, legal: list[Move]) -> str:
    if move.castle in {"K", "k"}:
        body = "O-O"
    elif move.castle in {"Q", "q"}:
        body = "O-O-O"
    else:
        piece = board.squares[move.start] or ""
        kind = piece.upper()
        dest = square_name(move.end)
        capture = move.capture or bool(board.squares[move.end]) or move.en_passant
        if kind == "P":
            body = (FILES[file_of(move.start)] + "x" if capture else "") + dest
            if move.promotion:
                body += "=" + move.promotion.upper()
        else:
            rivals = [
                other
                for other in legal
                if other.end == move.end
                and other.start != move.start
                and (board.squares[other.start] or "").upper() == kind
            ]
            disamb = ""
            if rivals:
                same_file = any(file_of(other.start) == file_of(move.start) for other in rivals)
                same_rank = any(rank_of(other.start) == rank_of(move.start) for other in rivals)
                if not same_file:
                    disamb = FILES[file_of(move.start)]
                elif not same_rank:
                    disamb = str(rank_of(move.start) + 1)
                else:
                    disamb = square_name(move.start)
            body = kind + disamb + ("x" if capture else "") + dest
    return body


def move_to_san(board: Board, move: Move, legal: list[Move] | None = None) -> str:
    legal = legal if legal is not None else legal_moves(board)
    body = _san_body(board, move, legal)
    nxt = apply_move(board, move)
    if in_check(nxt):
        body += "#" if not legal_moves(nxt) else "+"
    return body


def _normalize_san(san: str) -> str:
    text = san.strip().replace("0-0-0", "O-O-O").replace("0-0", "O-O")
    text = text.replace("e.p.", "").replace("ep", "")
    while text and text[-1] in "+#!?":
        text = text[:-1]
    return text


def parse_san(board: Board, san: str) -> Move:
    raw = san.strip()
    if not raw:
        raise ChessError("empty SAN move")
    token = _normalize_san(raw)
    legal = legal_moves(board)
    for move in legal:
        if _normalize_san(move_to_san(board, move, legal)) == token:
            chosen = Move(
                start=move.start,
                end=move.end,
                promotion=move.promotion,
                castle=move.castle,
                en_passant=move.en_passant,
                capture=move.capture,
                san=move_to_san(board, move, legal),
            )
            return chosen
    # Accept omitted promotion equals-sign, e.g. e8Q.
    if len(token) >= 3 and token[-1] in "QRBNqrbn" and "=" not in token:
        return parse_san(board, token[:-1] + "=" + token[-1].upper())
    raise ChessError(f"illegal or unrecognized SAN {san!r} in position {board.fen()}")


def play_san(board: Board, san: str) -> tuple[Board, Move]:
    move = parse_san(board, san)
    return apply_move(board, move), move
