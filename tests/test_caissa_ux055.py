"""Regression checks for TEST 0.5.5-caissa-ux: Caïssa's Almanac display branding, Rook Tower rooms, and backlog #2/#3/#5/#6."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class CaissaUx055Tests(unittest.TestCase):
    def test_caissa_display_branding_and_bundle_id_guardrail(self) -> None:
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn("CAÏSSA’S ALMANAC", html)
        self.assertIn("THE MULTIMEDIA ENCYCLOPEDIA OF CHESS", html)
        for nav in ("Grand Register", "Long Diagonal", "Tempo &amp; Time", "Open File", "Rook &amp; Quill"):
            self.assertIn(nav, html)
        for floor in (
            "Battlements",
            "Level 4 · Treasury &amp; Galleries",
            "Level 3 · The Scriptorium",
            "Level 2 · The Great Hall",
            "Level 1 · The Study",
            "Ground Floor",
        ):
            self.assertIn(floor, html)
        conf = json.loads((ROOT / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8"))
        self.assertTrue(conf["identifier"].startswith("org.chessopedia.desktop."), conf["identifier"])

    def test_backlog_2_3_5_6_wired_in_app_js(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        # #2 Stubs in Grand Register / A-Z Index
        self.assertIn('CONTENT.articles.stubs', js)
        self.assertIn('entity-pill-stub', js)
        # #3 Timeline empty state & filter sync (no stuck New York 1924 fallback)
        self.assertIn("No matching milestones", js)
        self.assertIn("const notes = selected ? timelineNotes(selected, start, end) : [];", js)
        # #5 Library Cards / Compact List / Table view toggle
        self.assertIn("chessopedia-view-library", js)
        self.assertIn('data-testid="view-toggle-library-table"', js)
        self.assertIn('data-testid="library-book-table"', js)
        # #6 Press Era / Publication / Rights / Sort filters
        for tid in ("era", "publication", "rights", "sort"):
            self.assertIn(f'data-testid="${{view}}-{tid}"', js)
