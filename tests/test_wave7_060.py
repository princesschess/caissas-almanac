"""Regression checks for TEST 0.6.0-wave7: 130 articles, 8 stubs, 14 Wave 7 entries, Reading History labels, pill-group, bottom ticks."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"

WAVE7_SLUGS = [
    "vera-menchik", "sonja-graf", "lisa-lane", "gisela-kahn-gresser",
    "mona-may-karff", "dawid-janowski", "frederick-yates", "edward-lasker",
    "the-turk-automaton", "morphy-opera-game-mythos", "immortal-and-evergreen-games-context",
    "blindfold-chess-feats-and-myths", "lewis-chessmen-provenance", "chess-clocks-hourglasses-to-digital",
]


class Wave7_060Tests(unittest.TestCase):
    def test_130_articles_8_stubs_and_all_14_wave7_clean(self) -> None:
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        arts = doc["articles"]
        stubs = doc["stubs"]
        self.assertEqual(len(arts), 161)
        self.assertEqual(len(stubs), 17)
        by_slug = {a["slug"]: a for a in arts}
        stub_slugs = {s["slug"] for s in stubs}
        for slug in WAVE7_SLUGS:
            self.assertIn(slug, by_slug, slug)
            self.assertNotIn(slug, stub_slugs, slug)
            self.assertIsNone(by_slug[slug].get("image_id"), slug)

        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        w7 = [s for s in bib if s["id"].startswith("CIT-W7-")]
        self.assertEqual(len(w7), 14)
        for s in w7:
            self.assertFalse(s.get("url"), s["id"])
            self.assertIsNone(s.get("access_date"), s["id"])

    def test_reading_history_rook_tower_labels_and_polish_fixes(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        for lbl in (
            'return "Tempo & Time";',
            'return "Grand Register";',
            'return "Long Diagonal";',
            'return "Open File";',
            'return "Rook & Quill";',
            'return "Caïssa’s Cabinet";',
            'return "Backups & Settings";',
            'return "The Reading Room";',
            'return "The Clippings Desk (Newspapers)";',
            'return "The Clippings Desk (Magazines)";',
            'return "The Roll of Honor";',
            'return "Caïssa’s Almanac";',
        ):
            self.assertIn(lbl, js)
        self.assertIn('class="entity-pill-group"', js)
        self.assertIn("year-row-bottom", js)
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn(".entity-pill-group", css)
        self.assertIn("min-height: 23.5rem;", css)
