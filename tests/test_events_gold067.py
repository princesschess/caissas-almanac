"""Regression checks for TEST 0.6.7-events-gold: 5 flagship tournaments upgraded to NY 1924 gold standard."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "data" / "content"

FLAGSHIPS = [
    "london-1851-international-chess-tournament",
    "hastings-1895-international-chess-congress",
    "st-petersburg-1914-international-chess-tournament",
    "avro-1938-chess-tournament",
    "zurich-1953-candidates-tournament",
]

EXPECTED_HEADINGS = [
    "Overview",
    "Organization, Format, and Pairing Rules",
    "Narrative Highlights",
    "Final Standings",
    "Brilliancy & Notable Prizes",
    "Featured Games in Caïssa’s Almanac",
    "Sources & Credits",
]


class EventsGold067Tests(unittest.TestCase):
    def test_five_flagship_tournaments_have_gold_standard_sections_and_clean_prose(self):
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        self.assertEqual(len(doc["articles"]), 161)
        self.assertEqual(len(doc["stubs"]), 17)
        by_slug = {a["slug"]: a for a in doc["articles"]}
        for slug in FLAGSHIPS:
            art = by_slug[slug]
            headings = [s["heading"] for s in art["sections"]]
            self.assertEqual(headings, EXPECTED_HEADINGS, slug)
            blob = json.dumps(art, ensure_ascii=False)
            self.assertNotIn("`", blob, f"raw backtick leaked in {slug}")
            self.assertNotIn("<table", blob, f"raw HTML leaked in {slug}")
            self.assertNotIn("Chessopedia", blob, f"stale brand in {slug}")
            standings = next(s for s in art["sections"] if s["heading"] == "Final Standings")
            self.assertTrue(
                any(p.get("format") == "markdown" and str(p.get("text", "")).startswith("|") for p in standings["paragraphs"]),
                f"{slug} missing markdown standings table",
            )
            featured = next(s for s in art["sections"] if s["heading"] == "Featured Games in Caïssa’s Almanac")
            self.assertTrue(
                any(p.get("format") == "markdown" and str(p.get("text", "")).startswith("|") for p in featured["paragraphs"]),
                f"{slug} missing featured games table",
            )

    def test_london_1851_bird_honesty_polish(self):
        arts = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        l51 = next(a for a in arts if a["slug"] == "london-1851-international-chess-tournament")
        blob = json.dumps(l51, ensure_ascii=False)
        self.assertIn("Round 1 exit (notable future veteran of Hastings 1895; 8th-place tiebreak status pending scan)", blob)

    def test_wave11_citations_pending_and_hold(self):
        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        self.assertEqual(len(bib), 625)
        by_id = {s["id"]: s for s in bib}
        for cid in ("CIT-W11-L51-01", "CIT-W11-H95-01", "CIT-W11-SP14-01", "CIT-W11-AV38-01", "CIT-W11-Z53-01", "CIT-W11-Z53-02"):
            self.assertIn(cid, by_id)
            rec = by_id[cid]
            self.assertFalse(rec.get("url"))
            self.assertIn("HOLD", rec.get("rights_code", ""))


if __name__ == "__main__":
    unittest.main()
