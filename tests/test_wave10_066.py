"""Regression checks for TEST 0.6.7-events-gold: 153 articles, 17 stubs, san-sebastian-1911 dedup, NY 1924 heading."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "data" / "content"

WAVE10_SLUGS = [
    "joseph-henry-blackburne",
    "henry-bird",
    "louis-paulsen",
    "johann-lowenthal",
    "jacques-mieses",
    "lyudmila-rudenko",
    "elisaveta-bykova",
    "olga-rubtsova",
    "irina-levitina",
    "pia-cramling",
]


class Wave10066Tests(unittest.TestCase):
    def test_wave10_promoted_and_duplicate_stub_removed(self):
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        arts = doc["articles"]
        stubs = doc["stubs"]
        self.assertEqual(len(arts), 161)
        self.assertEqual(len(stubs), 17)
        art_slugs = {a["slug"] for a in arts}
        stub_slugs = {s["slug"] for s in stubs}
        for slug in WAVE10_SLUGS:
            self.assertIn(slug, art_slugs, f"{slug} missing from articles")
            self.assertNotIn(slug, stub_slugs, f"{slug} still in stubs")
        self.assertNotIn("san-sebastian-1911", stub_slugs)
        self.assertIn("san-sebastian-1911-international-chess-tournament", art_slugs)

    def test_wave10_citations_pending_and_hold(self):
        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        by_id = {s["id"]: s for s in bib}
        for i in range(1, 11):
            cid = f"CIT-W10-{i:02d}"
            self.assertIn(cid, by_id)
            rec = by_id[cid]
            self.assertFalse(rec.get("url"))
            self.assertIn("HOLD", rec.get("rights_code", ""))

    def test_new_york_1924_heading_renamed(self):
        arts = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        ny = next(a for a in arts if a["slug"] == "new-york-1924")
        headings = [s["heading"] for s in ny.get("sections", [])]
        self.assertIn("Featured Games in Caïssa’s Almanac", headings)
        self.assertNotIn("Featured Games in Chessopedia", headings)


if __name__ == "__main__":
    unittest.main()
