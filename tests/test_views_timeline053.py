"""Regression checks for TEST 0.5.3-views-timeline: expanded timeline, Cards/List toggles, V2-01/02/03, and CSS cleanup."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"


class ViewsTimeline053Tests(unittest.TestCase):
    def test_timeline_35_events_all_eras_zero_dead_links(self) -> None:
        tl = json.loads((CONTENT / "timeline.json").read_text(encoding="utf-8"))
        events = tl["events"]
        self.assertEqual(len(events), 35)
        ids = {e["id"] for e in events}
        for orig in ("cambridge-springs-1904", "st-petersburg-1914", "new-york-1924", "buenos-aires-1927", "folkestone-1933", "avro-1938"):
            self.assertIn(orig, ids)
        eras = {e.get("era") for e in events}
        self.assertEqual(eras, {"origins", "1900-1945", "1946-1999", "2000-2026"})
        articles = {a["slug"] for a in json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]}
        for e in events:
            route = e.get("article_route") or ""
            if route.startswith("#/article/"):
                slug = route.split("#/article/", 1)[1]
                self.assertIn(slug, articles, f"{e['id']} -> {route}")

    def test_view_toggles_and_v2_03_placeholder_wired(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        for screen in ("books", "index", "games", "timeline"):
            self.assertIn(f'chessopedia-view-{screen}', js)
            self.assertIn(f'renderViewToggle("{screen}"', js)
        self.assertIn('["1900-1945", "1900–1945"]', js)
        self.assertNotIn('["1920s", "1920–1929"]', js)
        self.assertIn("Archival photograph or illustration<br />pending rights verification", js)

    def test_v2_01_and_v2_02_topic_prose_and_headings_clean(self) -> None:
        tdir = ROOT / "data" / "stage1" / "articles" / "topics"
        for p in sorted(tdir.glob("*.md")):
            txt = p.read_text(encoding="utf-8")
            for line in txt.splitlines():
                if line.startswith("## "):
                    self.assertNotIn("`", line, f"{p.name}: {line}")
            for leak in ("(Arithmetic-Checked!)", "(Neutral Review!)", "Essay 08", "[Cross-check #"):
                self.assertNotIn(leak, txt, f"{p.name}: {leak}")

    def test_redundant_1179px_media_query_removed(self) -> None:
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertNotIn("@media (max-width: 1179px)", css)
        self.assertIn('@media (max-width: 1180px) {\n  .toolbar,\n  html[data-text="large"] .toolbar {\n    flex-wrap: wrap;', css)
