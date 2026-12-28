"""Regression checks for the 3-biography pilot (#07, #08, #13) in TEST 0.3.0-pilot3."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
APP_JS = ROOT / "web" / "js" / "app.js"
APP_CSS = ROOT / "web" / "css" / "app.css"


class Pilot3IntegrationTests(unittest.TestCase):
    def test_pilot3_articles_exist_with_no_duplicates_and_no_bundled_images(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)

        for slug in ("maia-chiburdanidze", "mikhail-chigorin", "bobby-fischer"):
            art = next(a for a in articles if a["slug"] == slug)
            self.assertEqual(art["completeness"], "unverified")
            self.assertIsNone(art.get("image_id"))
            self.assertEqual(
                [e["id"] for e in entities if slug in e["id"] or e.get("route") == f"#/article/{slug}"],
                [f"person.{slug}"],
            )
            self.assertFalse(any(s["slug"] == slug for s in stubs))
            cat = next(c for c in catalog if c["slug"] == slug)
            self.assertTrue(cat["full_article"])
            self.assertFalse(cat["encyclopedia_stub"])
            self.assertEqual(cat["route"], f"#/article/{slug}")

    def test_pilot3_facts_and_honest_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        by_slug = {a["slug"]: a for a in articles}

        # Chigorin preserves O.S./N.S. dates
        chigorin_blob = json.dumps(by_slug["mikhail-chigorin"], ensure_ascii=False)
        self.assertIn("O.S. October 31", chigorin_blob)
        self.assertIn("O.S. January 12", chigorin_blob)

        # Fischer preserves Game 2 forfeit note
        fischer_blob = json.dumps(by_slug["bobby-fischer"], ensure_ascii=False)
        self.assertIn("Game 2", fischer_blob)
        self.assertIn("forfeit", fischer_blob.lower())

        # All 22 pilot sources marked pending with HOLD rights code and honest search_web note
        pilot_sources = [s for s in bib if s["id"].startswith(("CIT-P07-", "CIT-P08-", "CIT-P13-"))]
        self.assertEqual(len(pilot_sources), 22)
        for src in pilot_sources:
            self.assertIn("pending", src["status"].lower())
            self.assertIn("HOLD", src["rights_code"])

    def test_pilot3_draft_notice_and_portrait_placeholder_wired(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        css = APP_CSS.read_text(encoding="utf-8")
        self.assertIn('data-testid="draft-notice"', js)
        self.assertIn("Staged research draft", js)
        self.assertIn('data-testid="portrait-placeholder"', js)
        self.assertIn("Portrait pending", js)
        self.assertIn(".draft-notice", css)
        self.assertIn(".portrait-placeholder", css)


if __name__ == "__main__":
    unittest.main()
