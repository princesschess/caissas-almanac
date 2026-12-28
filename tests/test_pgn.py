import hashlib
import json
import unittest
from pathlib import Path

from chessopedia.chessboard import (
    ChessError,
    legal_moves,
    move_to_san,
    parse_fen,
    parse_san,
    play_san,
    start_board,
)
from chessopedia.pgn import PgnError, parse_pgn, replay_pgn

ROOT = Path(__file__).resolve().parent.parent
PGN_DIR = ROOT / "data" / "pgn"
GAMES = json.loads((ROOT / "data" / "content" / "games.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
STAGE1_PGNS = {
    "reti-capablanca-ny1924.pgn": "a501bff47df0f49b29bf47ace64c78d78656db00aaac82c6e07bc87a839c5002",
    "alekhine-lasker-ny1924.pgn": "c83a6851760639e2f9e8ee393fc9722f8d5ceab615c03405d7a88e70fea6a6ad",
    "capablanca-lasker-ny1924.pgn": "a6e021b42f115120b3497d3ad6690c8756acb47e882c58f231c274e34132dbd5",
    "capablanca-reti-ny1924.pgn": "612865c93414f1334ccce644cade70d3bcb244909796d83ccc8fb7d7532c5c4d",
    "polgar-kasparov-moscow2002.pgn": "abc6e0222422db5b2f915eeba5ee24a48c1460735d51ca0110efeabd0a6bcd02",
    "polgar-spassky-budapest1993.pgn": "3d74650978564d92b73bf1ee44f82aac4b6737eaebcb584c2a354d701b5b85f6",
}
START_COUNTS = {"P": 8, "N": 2, "B": 2, "R": 2, "Q": 1, "K": 1}
PIECE_VALUE = {"P": 1, "N": 3, "B": 3, "R": 5, "Q": 9, "K": 0}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fen_counts(fen: str) -> dict[str, int]:
    counts = {piece: 0 for piece in "PNBRQKpnbrqk"}
    for char in fen.split()[0]:
        if char in counts:
            counts[char] += 1
    return counts


def captured_and_material(fen: str) -> tuple[list[str], list[str], int]:
    counts = fen_counts(fen)
    white_captured: list[str] = []
    black_captured: list[str] = []
    for kind in "QRBNP":
        white_captured.extend([kind.lower()] * max(0, START_COUNTS[kind] - counts[kind.lower()]))
        black_captured.extend([kind] * max(0, START_COUNTS[kind] - counts[kind]))
    white_mat = sum(PIECE_VALUE[piece] * counts[piece] for piece in "PNBRQK")
    black_mat = sum(PIECE_VALUE[piece.upper()] * counts[piece] for piece in "pnbrqk")
    return white_captured, black_captured, white_mat - black_mat


class ChessAndPgnTests(unittest.TestCase):
    def test_start_position_has_twenty_legal_moves(self) -> None:
        self.assertEqual(len(legal_moves(start_board())), 20)
        self.assertEqual(
            start_board().fen(),
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        )

    def test_san_pawn_and_knight_moves(self) -> None:
        board = start_board()
        board, move = play_san(board, "e4")
        self.assertEqual(move.san, "e4")
        board, move = play_san(board, "e5")
        board, move = play_san(board, "Nf3")
        self.assertEqual(move.san, "Nf3")
        self.assertIn(" b ", board.fen())

    def test_castling_kingside_and_queenside(self) -> None:
        board = parse_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        sans = {move_to_san(board, move) for move in legal_moves(board)}
        self.assertIn("O-O", sans)
        self.assertIn("O-O-O", sans)
        board, move = play_san(board, "O-O")
        self.assertEqual(move.san, "O-O")
        self.assertEqual(board.squares[6], "K")
        self.assertEqual(board.squares[5], "R")
        board = parse_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
        board, move = play_san(board, "O-O-O")
        self.assertEqual(board.squares[2], "K")
        self.assertEqual(board.squares[3], "R")

    def test_en_passant(self) -> None:
        board = start_board()
        for san in ("e4", "a6", "e5", "d5"):
            board, _ = play_san(board, san)
        board, move = play_san(board, "exd6")
        self.assertTrue(move.en_passant)
        self.assertEqual(move.san, "exd6")
        self.assertIsNone(board.squares[35])
        self.assertEqual(board.squares[43], "P")

    def test_promotion(self) -> None:
        board = parse_fen("8/4P3/8/8/8/8/8/4K2k w - - 0 1")
        board, move = play_san(board, "e8=Q")
        self.assertEqual(move.promotion, "Q")
        self.assertEqual(board.squares[60], "Q")
        board = parse_fen("8/4P3/8/8/8/8/8/4K2k w - - 0 1")
        board, move = play_san(board, "e8Q")
        self.assertEqual(move.san, "e8=Q")

    def test_disambiguated_knight_moves(self) -> None:
        board = parse_fen("4k3/8/8/8/8/5N2/8/1N2K3 w - - 0 1")
        sans = {move_to_san(board, move) for move in legal_moves(board)}
        self.assertIn("Nbd2", sans)
        self.assertIn("Nfd2", sans)
        board, move = play_san(board, "Nbd2")
        self.assertEqual(move.san, "Nbd2")
        self.assertEqual(board.squares[11], "N")

    def test_fen_round_trip_after_opening_moves(self) -> None:
        board = start_board()
        for san in ("e4", "c5", "Nf3"):
            board, _ = play_san(board, san)
        again = parse_fen(board.fen())
        self.assertEqual(again.fen(), board.fen())

    def test_illegal_san_raises(self) -> None:
        with self.assertRaises(ChessError):
            parse_san(start_board(), "e5")

    def test_partial_pgn_date_and_comments_nags(self) -> None:
        text = """
[Event "Date fixture"]
[Date "1924.03.??"]
[Result "*"]

1. e4 {king pawn} e5 $1 2. Nf3 Nc6 *
"""
        parsed = parse_pgn(text)
        self.assertEqual(parsed["date"], "1924.03.??")
        self.assertEqual(parsed["moves"], ["e4", "e5", "Nf3", "Nc6"])
        replay = replay_pgn(text)
        self.assertTrue(replay["ok"], replay.get("error"))
        self.assertEqual(replay["move_count"], 4)

    def test_stage1_pgn_checksums_match_recorded_hashes(self) -> None:
        manifest = {row["filename"]: row["sha256"] for row in MANIFEST.get("pgn") or []}
        games = {game["pgn_file"]: game["sha256"] for game in GAMES.get("games") or []}
        self.assertEqual(set(STAGE1_PGNS), set(games))
        for filename, expected in STAGE1_PGNS.items():
            path = PGN_DIR / filename
            raw = path.read_bytes()
            self.assertTrue(raw.endswith(b"\n"), filename)
            self.assertNotIn(b"\r", raw, filename)
            digest = hashlib.sha256(raw).hexdigest()
            self.assertEqual(digest, expected, filename)
            self.assertEqual(manifest.get(filename), expected, filename)
            self.assertEqual(games.get(filename), expected, filename)

    def test_every_pgn_file_replays_to_a_legal_final_position(self) -> None:
        pgn_files = sorted(PGN_DIR.glob("*.pgn"))
        self.assertGreaterEqual(len(pgn_files), 6)
        for path in pgn_files:
            with self.subTest(path.name):
                text = path.read_text(encoding="utf-8")
                parsed = parse_pgn(text)
                replay = replay_pgn(text)
                self.assertTrue(replay["ok"], f"{path.name}: {replay.get('error')}")
                self.assertEqual(replay["move_count"], len(parsed["moves"]))
                self.assertEqual(len(replay["plies"]), len(parsed["moves"]) + 1)
                board = start_board()
                for index, san in enumerate(parsed["moves"], start=1):
                    board, move = play_san(board, san)
                    ply = replay["plies"][index]
                    self.assertEqual(ply["ply"], index)
                    self.assertEqual(ply["san"], move.san)
                    self.assertEqual(ply["fen"], board.fen())
                final = parse_fen(replay["fen"])
                self.assertEqual(final.fen(), board.fen())
                counts = fen_counts(replay["fen"])
                self.assertEqual(counts["K"], 1)
                self.assertEqual(counts["k"], 1)
                for kind, start in START_COUNTS.items():
                    self.assertLessEqual(counts[kind], start)
                    self.assertLessEqual(counts[kind.lower()], start)
                white_captured, black_captured, diff = captured_and_material(replay["fen"])
                self.assertEqual(
                    len(white_captured),
                    sum(START_COUNTS[kind] - counts[kind.lower()] for kind in START_COUNTS),
                )
                self.assertEqual(
                    len(black_captured),
                    sum(START_COUNTS[kind] - counts[kind] for kind in START_COUNTS),
                )
                self.assertIsInstance(diff, int)
                self.assertIsInstance(legal_moves(final), list)

    def test_stage1_games_include_documented_disambiguation_and_special_moves(self) -> None:
        reti = replay_pgn((PGN_DIR / "reti-capablanca-ny1924.pgn").read_text(encoding="utf-8"))
        kasparov = replay_pgn((PGN_DIR / "polgar-kasparov-moscow2002.pgn").read_text(encoding="utf-8"))
        self.assertTrue(reti["ok"], reti.get("error"))
        self.assertTrue(kasparov["ok"], kasparov.get("error"))
        reti_sans = [ply["san"] for ply in reti["plies"][1:]]
        kasparov_sans = [ply["san"] for ply in kasparov["plies"][1:]]
        self.assertIn("N6d7", reti_sans)
        self.assertIn("R1d5", reti_sans)
        self.assertIn("O-O", reti_sans)
        self.assertIn("R2d5", kasparov_sans)
        self.assertIn("R2h3+", kasparov_sans)
        self.assertIn("Qxd8+", kasparov_sans)
        self.assertTrue(any(san.endswith("+") or "x" in san for san in kasparov_sans))

    def test_malformed_pgn_reports_error_without_inventing_moves(self) -> None:
        replay = replay_pgn("1. e4 e5 2. Nf3 Bb5 *")
        self.assertFalse(replay["ok"])
        self.assertIn("Bb5", replay["error"])
        self.assertEqual(replay["stopped_at"], 4)
        self.assertEqual([ply["san"] for ply in replay["plies"][1:]], ["e4", "e5", "Nf3"])

    def test_incomplete_and_empty_pgn_fail_cleanly(self) -> None:
        empty = replay_pgn("   ")
        self.assertFalse(empty["ok"])
        self.assertEqual(empty["plies"], [])
        with self.assertRaises(PgnError):
            parse_pgn("1. e4 {unterminated")
        truncated = replay_pgn("1. e4 e5 2.")
        self.assertTrue(truncated["ok"])
        self.assertEqual(truncated["move_count"], 2)


if __name__ == "__main__":
    unittest.main()
