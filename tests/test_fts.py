import tempfile
import unittest
from pathlib import Path

from chessopedia.db import rebuild_database, search

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "content" / "entities.json"


class FtsSearchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.sqlite"
        self.conn = rebuild_database(self.db, SEED)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def titles(self, query: str) -> list[str]:
        return [row["title"] for row in search(self.conn, query)]

    def test_polgar_matches_accented_display_title(self) -> None:
        titles = self.titles("Polgar")
        self.assertIn("Judit Polgár", titles)
        self.assertTrue(any("Polgár" in title for title in titles))

    def test_accented_query_also_matches(self) -> None:
        titles = self.titles("Polgár")
        self.assertIn("Judit Polgár", titles)

    def test_reti_matches_accented_opening_and_player(self) -> None:
        titles = self.titles("Reti")
        self.assertIn("Réti Opening", titles)
        self.assertIn("Richard Réti", titles)

    def test_accented_reti_query(self) -> None:
        titles = self.titles("Réti")
        self.assertIn("Réti Opening", titles)

    def test_display_titles_keep_historical_diacritics(self) -> None:
        row = search(self.conn, "Polgar")[0]
        self.assertIn("á", row["title"] + "".join(self.titles("Polgar")))
        judit = next(item for item in search(self.conn, "Judit") if item["title"] == "Judit Polgár")
        self.assertEqual(judit["title"], "Judit Polgár")

    def test_empty_query_returns_nothing(self) -> None:
        self.assertEqual(search(self.conn, "   "), [])

    def _hit(self, query: str, title: str) -> dict:
        rows = search(self.conn, query)
        match = next((row for row in rows if row["title"] == title), None)
        self.assertIsNotNone(match, f"{query!r} did not return {title!r}: {[row['title'] for row in rows]}")
        return match

    def test_tartakover_alias_resolves_to_canonical_title(self) -> None:
        hit = self._hit("Tartakover", "Savielly Tartakower")
        self.assertEqual(hit["matched_alias"], "Tartakover")

    def test_aljechin_alias_resolves_to_alekhine(self) -> None:
        hit = self._hit("Aljechin", "Alexander Alekhine")
        self.assertEqual(hit["matched_alias"], "Aljechin")

    def test_ny_1924_alias_resolves_to_event(self) -> None:
        hit = self._hit("NY 1924", "New York 1924")
        self.assertEqual(hit["matched_alias"], "NY 1924")

    def test_polgar_and_judit_resolve_to_accented_title(self) -> None:
        polgar = self._hit("Polgar", "Judit Polgár")
        judit = self._hit("Judit", "Judit Polgár")
        self.assertEqual(polgar["title"], "Judit Polgár")
        self.assertEqual(judit["title"], "Judit Polgár")
        self.assertIsNone(polgar["matched_alias"])
        self.assertIsNone(judit["matched_alias"])

    def test_reti_alias_keeps_opening_diacritic(self) -> None:
        hit = self._hit("Reti", "Réti Opening")
        self.assertEqual(hit["title"], "Réti Opening")

    def test_unaccented_capablanca_resolves_to_historical_title(self) -> None:
        hit = self._hit("Jose Raul Capablanca", "José Raúl Capablanca")
        self.assertEqual(hit["title"], "José Raúl Capablanca")
        self.assertIsNone(hit["matched_alias"])

    def test_aliases_are_indexed_in_fts(self) -> None:
        row = self.conn.execute(
            "SELECT aliases FROM entries_fts WHERE id = ?",
            ("person.alexander-alekhine",),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertIn("Aljechin", row["aliases"])


if __name__ == "__main__":
    unittest.main()
