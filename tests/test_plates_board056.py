"""Regression checks for TEST 0.5.6-plates-board: backlog #4, #7, #8, [TM-01], V2-02, V2-03."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class PlatesBoard056Tests(unittest.TestCase):
    def test_cabinet_route_zoom_pan_and_home_cleanup(self) -> None:
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="#/cabinet" data-testid="more-cabinet"', html)

        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn('${renderPlateGallery("home")}', js)
        self.assertIn('else if (view === "cabinet") renderCabinet();', js)
        self.assertIn('data-testid="cabinet-zoom-in"', js)
        self.assertIn('data-testid="cabinet-zoom-out"', js)
        self.assertIn('data-testid="cabinet-zoom-reset"', js)
        self.assertIn('data-testid="cabinet-stage"', js)
        self.assertIn('data-testid="home-cabinet-teaser"', js)

    def test_board_custom_strip_above_game_layout(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        strip_idx = js.index("${boardCustomBarHtml()}")
        grid_idx = js.index('<div class="game-layout')
        self.assertLess(strip_idx, grid_idx)

    def test_tm01_staggered_lanes_and_v2_02_v2_03_fixes(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("marker-stagger", js)
        self.assertIn("topLanes", js)
        self.assertIn("bottomLanes", js)
        self.assertIn("No archival image is bundled until item-level rights are cleared.", js)

        az = (ROOT / "data" / "stage1" / "articles" / "topics" / "alphazero-and-modern-chess-engines-2017.md").read_text(encoding="utf-8")
        self.assertNotIn("Essay `08`", az)
        self.assertNotIn("Essay 08", az)
        self.assertIn("[[deep-blue-vs-kasparov-1997]]", az)

        articles = json.loads((ROOT / "data" / "content" / "articles.json").read_text(encoding="utf-8"))["articles"]
        az_compiled = next(a for a in articles if a["slug"] == "alphazero-and-modern-chess-engines-2017")
        self.assertNotIn("Essay 08", json.dumps(az_compiled))
        self.assertNotIn("Essay `08`", json.dumps(az_compiled))
