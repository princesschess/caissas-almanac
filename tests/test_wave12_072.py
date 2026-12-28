"""Regression checks for TEST 0.7.2-wave12: 8 marquee catalog biographies -> 161 articles, 17 stubs, 625 sources."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "data" / "content"

WAVE12_SLUGS = [
    "nodirbek-abdusattorov",
    "michael-adams",
    "ulf-andersson",
    "levon-aronian",
    "maurice-ashley",
    "yuri-averbakh",
    "alexander-beliavsky",
    "lev-alburt",
]


class Wave12072Tests(unittest.TestCase):
    def test_wave12_articles_and_catalog_rows_reconciled(self):
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        arts = doc["articles"]
        stubs = doc["stubs"]
        self.assertEqual(len(arts), 161)
        self.assertEqual(len(stubs), 17)
        by_slug = {a["slug"]: a for a in arts}
        cat = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]
        cat_by_slug = {c["slug"]: c for c in cat}
        for slug in WAVE12_SLUGS:
            self.assertIn(slug, by_slug, slug)
            self.assertIsNone(by_slug[slug].get("image_id"), slug)
            c = cat_by_slug[slug]
            self.assertTrue(c["full_article"], slug)
            self.assertTrue(c["overlap"], slug)
            self.assertEqual(c["article_slug"], slug, slug)
            self.assertEqual(c["route"], f"#/article/{slug}", slug)

    def test_wave12_citations_pending_and_hold(self):
        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        self.assertEqual(len(bib), 625)
        by_id = {s["id"]: s for s in bib}
        for i in range(1, 9):
            cid = f"CIT-W12-{i:02d}"
            self.assertIn(cid, by_id)
            rec = by_id[cid]
            self.assertFalse(rec.get("url"))
            self.assertIn("HOLD", rec.get("rights_code", ""))


if __name__ == "__main__":
    unittest.main()
