"""Regression checks for TEST 0.7.0-clippings-polish: descriptive pending headlines + Batch 04 TIME 1997."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "data" / "content"


class ClippingsPolish070Tests(unittest.TestCase):
    def test_descriptive_pending_headline_formatter(self):
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("Contemporary report — headline pending archival verification", js)
        self.assertIn("function pressHeadlineInfo(raw, item)", js)
        self.assertIn("Headline pending scan", js)

    def test_time_1997_deep_blue_batch_04_metadata(self):
        for rel in ("data/content/press.json", "data/stage1/press-and-magazine-coverage.json"):
            d = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            rec = next(r for r in d["magazine_coverage"] if r["id"] == "press-b2-mag-time-1997-deep-blue")
            self.assertEqual(rec["headline"], "How Hard Is Chess?")
            self.assertEqual(rec["author"], "David Gelernter")
            self.assertEqual(rec["date"], "1997-05-18")
            self.assertEqual(rec["access_date"], "2026-12-28")
            self.assertIsNone(rec["public_domain_excerpt"])
            self.assertEqual(rec["rights_status"], "metadata_and_summary_only")


if __name__ == "__main__":
    unittest.main()
