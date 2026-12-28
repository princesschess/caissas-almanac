"""Multi-game PGN splitter, clean-room stripping, and player-name matching."""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from chessopedia.pgn_collection import (
    detect_dominant_player,
    parse_collection_bytes,
    person_candidates,
    player_perspective,
    resolve_player_name,
    round_sort_key,
)

ROOT = Path(__file__).resolve().parent.parent
NY_PGN = ROOT / "data" / "tournaments" / "new-york-1924" / "NewYork1924.pgn"
CATALOG = json.loads((ROOT / "data" / "content" / "catalog.json").read_text(encoding="utf-8"))


def _game(white: str, black: str, event: str = "Test", result: str = "1-0", moves: str = "1. e4 e5 2. Nf3 Nc6") -> str:
    return (
        f'[Event "{event}"]\n[Site "?"]\n[Date "1924.??.??"]\n[Round "?"]\n'
        f'[White "{white}"]\n[Black "{black}"]\n[Result "{result}"]\n\n{moves}  {result}\n\n'
    )


class PgnCollectionParserTests(unittest.TestCase):
    def test_latin1_parentheses_in_headers_are_not_variations(self) -> None:
        text = (
            '[Event "Thessaloniki ol (Women)"]\n'
            '[Site "Thessaloniki"]\n'
            '[Date "1988.??.??"]\n'
            '[Round "1"]\n'
            '[White "Polgar, Judit"]\n'
            '[Black "Wälbers, W."]\n'
            '[Result "1-0"]\n\n'
            "1. e4 e5 2. Nf3 Nc6  1-0\n"
        )
        raw = text.encode("latin-1")
        parsed = parse_collection_bytes(raw, strip_annotations=True)
        self.assertEqual(parsed["game_count"], 1)
        self.assertEqual(parsed["encoding"], "windows-1252")
        self.assertEqual(parsed["source_sha256"], hashlib.sha256(raw).hexdigest())
        game = parsed["games"][0]
        self.assertEqual(game["event_label"], "Thessaloniki ol (Women)")
        self.assertEqual(game["black_name"], "Wälbers, W.")
        self.assertEqual(game["stripped_variation_count"], 0)
        self.assertTrue(game["replay_ok"])

    def test_comment_variation_nag_and_glyph_stripping(self) -> None:
        raw = (
            '[Event "Club"]\n[Site "?"]\n[Date "1990.01.01"]\n[Round "1"]\n'
            '[White "A"]\n[Black "B"]\n[Result "1-0"]\n[Annotator "Someone"]\n\n'
            "1. e4 {best} e5 ; side line\n2. Nf3! (2. Bc4 Nc6) Nc6 $1  1-0\n"
        ).encode("utf-8")
        parsed = parse_collection_bytes(raw, strip_annotations=True)
        game = parsed["games"][0]
        self.assertGreaterEqual(game["stripped_comment_count"], 2)
        self.assertEqual(game["stripped_variation_count"], 1)
        self.assertGreaterEqual(game["stripped_nag_count"], 1)
        self.assertGreaterEqual(game["stripped_glyph_count"], 1)
        self.assertGreaterEqual(game["stripped_tag_count"], 1)
        self.assertNotIn("{", game["clean_pgn"])
        self.assertNotIn("(", game["clean_pgn"].split("\n\n", 1)[-1])
        self.assertTrue(game["replay_ok"])

    def test_user_toggle_preserves_local_view_and_raw_bytes(self) -> None:
        raw = (
            '[Event "Club"]\n[White "A"]\n[Black "B"]\n[Result "*"]\n\n'
            "1. e4 {keep me} e5 *\n"
        ).encode("utf-8")
        preserved = parse_collection_bytes(raw, strip_annotations=False, preserve_local_view=True)
        stripped = parse_collection_bytes(raw, strip_annotations=True, preserve_local_view=False)
        self.assertEqual(preserved["source_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertIn("keep me", preserved["games"][0]["local_view_pgn"] or "")
        self.assertNotIn("keep me", stripped["games"][0]["clean_pgn"])
        self.assertIsNone(stripped["games"][0]["local_view_pgn"])

    def test_crlf_lf_bom_and_missing_trailing_newline(self) -> None:
        body = _game("A", "B") + _game("C", "D", moves="1. d4 d5")
        lf = body.encode("utf-8")
        crlf = body.replace("\n", "\r\n").encode("utf-8")
        bom = b"\xef\xbb\xbf" + lf
        missing = body.rstrip("\n").encode("utf-8")
        counts = [parse_collection_bytes(item)["game_count"] for item in (lf, crlf, bom, missing)]
        self.assertEqual(counts, [2, 2, 2, 2])
        self.assertEqual(parse_collection_bytes(bom)["encoding"], "utf-8-bom")

    def test_new_york_1924_file_has_110_replayable_games(self) -> None:
        raw = NY_PGN.read_bytes()
        parsed = parse_collection_bytes(raw, strip_annotations=True)
        self.assertEqual(parsed["source_sha256"], "e617d7d8793bfc35bf37b5a81231370f2643276973895d0ff0eea2ed6555b5dc")
        self.assertEqual(parsed["game_count"], 110)
        self.assertEqual(parsed["totals"]["replayable"], 110)
        self.assertEqual(parsed["games"][20]["white_name"], "Reti, Richard")
        self.assertEqual(parsed["games"][20]["black_name"], "Capablanca, Jose Raul")
        self.assertEqual(parsed["games"][105]["white_name"], "Capablanca, Jose Raul")
        self.assertEqual(parsed["games"][105]["black_name"], "Lasker, Emanuel")
        self.assertTrue(all(game["round_label"] == "?" for game in parsed["games"]))

    def test_duplicate_keys_are_stable_and_colors_are_not_swapped(self) -> None:
        first = parse_collection_bytes(_game("Reti, Richard", "Capablanca, Jose Raul").encode("utf-8"))
        again = parse_collection_bytes(_game("Reti, Richard", "Capablanca, Jose Raul").replace("\n", "\r\n").encode("utf-8"))
        swapped = parse_collection_bytes(_game("Capablanca, Jose Raul", "Reti, Richard").encode("utf-8"))
        self.assertEqual(first["games"][0]["dedupe_key"], again["games"][0]["dedupe_key"])
        self.assertNotEqual(first["games"][0]["dedupe_key"], swapped["games"][0]["dedupe_key"])

    def test_round_sort_keys(self) -> None:
        self.assertLess(round_sort_key("2", 1), round_sort_key("10", 2))
        self.assertLess(round_sort_key("4.1", 1), round_sort_key("4.2", 2))
        self.assertGreater(round_sort_key("?", 1), round_sort_key("22", 9))


class PlayerNameMatchingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.candidates = person_candidates(CATALOG.get("entries") or [])

    def test_judit_variants_match_and_sisters_do_not_merge(self) -> None:
        for name in ("Polgar, Judit", "Polgar,Ju", "Polgar, J.", "Polgar,Judit"):
            resolved = resolve_player_name(name, self.candidates)
            self.assertEqual(resolved["player_id"], "catalog.judit-polgar", name)
        self.assertEqual(resolve_player_name("Polgar, Zsuzsa", self.candidates)["player_id"], "catalog.susan-polgar")
        self.assertEqual(resolve_player_name("Polgar, Sofia", self.candidates)["player_id"], "catalog.sofia-polgar")
        ambiguous = resolve_player_name("Polgar,S", self.candidates)
        self.assertEqual(ambiguous["status"], "ambiguous")
        self.assertIsNone(ambiguous["player_id"])

    def test_dominant_player_and_sister_perspective(self) -> None:
        games = []
        opponents = [
            "Anand, Viswanathan",
            "Kasparov, Garry",
            "Karpov, Anatoly",
            "Lasker, Emanuel",
            "Capablanca, Jose Raul",
            "Alekhine, Alexander",
            "Botvinnik, Mikhail",
            "Fischer, Robert James",
            "Spassky, Boris",
        ]
        for index, opponent in enumerate(opponents):
            games.append(
                {
                    "white_name": "Polgar, Judit" if index % 2 == 0 else opponent,
                    "black_name": opponent if index % 2 == 0 else "Polgar,Ju",
                    "result": "1-0",
                }
            )
        games.append({"white_name": "Polgar, Judit", "black_name": "Polgar, Zsuzsa", "result": "1/2-1/2"})
        detection = detect_dominant_player(games, self.candidates)
        self.assertTrue(detection["suggest_player"])
        self.assertEqual(detection["dominant"]["player_id"], "catalog.judit-polgar")
        self.assertEqual(detection["dominant"]["display_name"], "Judit Polgár")
        sister = player_perspective(games[-1], "catalog.judit-polgar", self.candidates)
        self.assertEqual(sister["played_as"], "white")
        self.assertEqual(sister["opponent_name"], "Polgar, Zsuzsa")
        self.assertEqual(sister["player_outcome"], "draw")


if __name__ == "__main__":
    unittest.main()
