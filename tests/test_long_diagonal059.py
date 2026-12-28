"""Regression checks for TEST 0.5.9-long-diagonal: 25 atlas places, zero dead links, UI controls, and Pre-1900 edge inset."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"


class LongDiagonal059Tests(unittest.TestCase):
    def test_25_places_zero_dead_links_and_null_coords(self) -> None:
        ents = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        places = [e for e in ents if e.get("kind") == "place"]
        self.assertEqual(len(places), 25)
        ids = {p["id"] for p in places}
        for orig in ("place.budapest", "place.hotel-alamac", "place.moscow"):
            self.assertIn(orig, ids)

        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        valid = {a["slug"] for a in articles_doc["articles"]} | {s["slug"] for s in articles_doc["stubs"]}

        new_places = [p for p in places if p["id"] not in {"place.budapest", "place.hotel-alamac", "place.moscow"}]
        self.assertEqual(len(new_places), 22)
        for p in new_places:
            self.assertIsNone(p.get("coordinates"), p["id"])
            self.assertIsNone(p.get("accessed_date"), p["id"])
            self.assertEqual(p.get("review_status"), "pending_direct_verification", p["id"])
            for slug in p.get("linked_articles") or []:
                self.assertIn(slug, valid, f"{p['id']} -> {slug}")

    def test_long_diagonal_ui_and_pre1900_edge_inset(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("The Long Diagonal", js)
        self.assertIn('data-testid="atlas-controls"', js)
        self.assertIn('data-testid="atlas-search"', js)
        self.assertIn('data-testid="atlas-sort"', js)
        self.assertIn("chessopedia-view-atlas", js)
        self.assertIn("7 + (idx / (total - 1)) * 86", js)
