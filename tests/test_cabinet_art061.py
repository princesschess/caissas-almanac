"""Regression checks for TEST 0.6.1-cabinet-art: 136 articles, 6 Chess in Art entries, CIT-W8-* pending, Cabinet art shelf."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"

WAVE8_SLUGS = [
    "anguissola-the-chess-game-1555",
    "lucas-van-leyden-the-chess-players-1508",
    "daumier-the-chess-players-1863",
    "eakins-the-chess-players-1876",
    "duchamp-portrait-of-chess-players-1911",
    "man-ray-modernist-chess-sets",
]


class CabinetArt061Tests(unittest.TestCase):
    def test_136_articles_and_6_wave8_art_entries_clean(self) -> None:
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        self.assertEqual(len(doc["articles"]), 161)
        self.assertEqual(len(doc["stubs"]), 17)
        by_slug = {a["slug"]: a for a in doc["articles"]}
        for slug in WAVE8_SLUGS:
            self.assertIn(slug, by_slug, slug)
            self.assertIsNone(by_slug[slug].get("image_id"), slug)

        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        self.assertEqual(len(bib), 625)
        w8 = [s for s in bib if s["id"].startswith("CIT-W8-")]
        self.assertEqual(len(w8), 6)
        for s in w8:
            self.assertFalse(s.get("url"), s["id"])
            self.assertIsNone(s.get("access_date"), s["id"])

    def test_cabinet_art_shelf_wired(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("function renderCabinetArtShelf()", js)
        self.assertIn('data-testid="cabinet-art-shelf"', js)
        for slug in WAVE8_SLUGS:
            self.assertIn(slug, js)
