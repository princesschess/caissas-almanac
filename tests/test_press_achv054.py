"""Regression checks for TEST 0.5.4-press-achv: Press Batch 2 (71 total) & Achievements Batch 2 (36 total, F-09)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"


class PressAchv054Tests(unittest.TestCase):
    def test_71_press_records_and_clio_rights_status(self) -> None:
        press = json.loads((CONTENT / "press.json").read_text(encoding="utf-8"))
        news = press["newspaper_coverage"]
        mags = press["magazine_coverage"]
        self.assertEqual(len(news), 38)
        self.assertEqual(len(mags), 33)
        all_press = news + mags
        ids = [r["id"] for r in all_press]
        self.assertEqual(len(ids), len(set(ids)))

        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        valid = {a["slug"] for a in articles_doc["articles"]} | {s["slug"] for s in articles_doc["stubs"]}

        b2 = [r for r in all_press if r["id"].startswith("press-b2-")]
        self.assertEqual(len(b2), 24)
        pd_cnt = sum(1 for r in b2 if r["rights_status"] == "public_domain_us_candidate")
        meta_cnt = sum(1 for r in b2 if r["rights_status"] == "metadata_and_summary_only")
        self.assertEqual(pd_cnt, 9)
        self.assertEqual(meta_cnt, 15)
        for r in b2:
            self.assertIsNone(r.get("public_domain_excerpt"), r["id"])
            self.assertIsNone(r.get("source_url"), r["id"])
            if r["id"] == "press-b2-mag-time-1997-deep-blue":
                self.assertEqual(r.get("access_date"), "2026-12-28")
            else:
                self.assertIsNone(r.get("access_date"), r["id"])
            self.assertTrue(r.get("original_summary"), r["id"])
            for s in r.get("related_subjects") or []:
                self.assertIn(s["slug"], valid, f"{r['id']} -> {s}")

        menchik = next(r for r in b2 if r["id"] == "press-b2-news-times-1944-menchik")
        self.assertTrue(any(s["slug"] == "early-chess-periodicals-and-clippings" for s in menchik["related_subjects"]))

    def test_36_achievements_all_have_f09_rights_status(self) -> None:
        doc = json.loads((CONTENT / "achievements.json").read_text(encoding="utf-8"))
        achvs = doc["achievements"]
        self.assertEqual(len(achvs), 36)
        slugs = [a["slug"] for a in achvs]
        self.assertEqual(len(slugs), len(set(slugs)))
        for a in achvs:
            self.assertEqual(a.get("rights_status"), "original_factual_summary", a["slug"])
        for a in achvs[18:]:
            for c in a.get("citations") or []:
                self.assertIsNone(c.get("url"), a["slug"])
                self.assertIsNone(c.get("access_date"), a["slug"])
        self.assertIn("vera-menchik-womens-world-champion-1927-1944", slugs)
