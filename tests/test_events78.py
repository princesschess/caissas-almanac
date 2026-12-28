"""Regression checks for 5 classic super-tournaments (#61, #69, #71, #74, #76) in TEST 0.3.8-events78."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

EVENT_SLUGS = (
    "avro-1938-chess-tournament",
    "st-petersburg-1914-international-chess-tournament",
    "hastings-1895-international-chess-congress",
    "london-1851-international-chess-tournament",
    "zurich-1953-candidates-tournament",
)

NEW_CIT_PREFIXES = (
    "CIT-E61-", "CIT-E69-", "CIT-E71-", "CIT-E74-", "CIT-E76-",
)


class Events78IntegrationTests(unittest.TestCase):
    def test_78_articles_and_timeline_links_preserved(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)
        self.assertEqual(len(catalog), 1233)

        entity_ids = {e["id"] for e in entities}
        self.assertIn("event.avro-1938", entity_ids)
        self.assertIn("event.st-petersburg-1914", entity_ids)

        for slug in EVENT_SLUGS:
            art = next(a for a in articles if a["slug"] == slug)
            self.assertEqual(art["completeness"], "unverified", slug)
            self.assertIsNone(art.get("image_id"), slug)
            deck = art.get("deck") or ""
            self.assertTrue(deck, slug)
            self.assertFalse(deck.endswith("…"), slug)
            self.assertEqual(deck.count("**") % 2, 0, slug)
            self.assertEqual(deck.replace("**", "").count("*") % 2, 0, slug)
            self.assertEqual(deck.count("("), deck.count(")"), slug)
            self.assertEqual(
                [e["id"] for e in entities if e.get("route") == f"#/article/{slug}"],
                [f"event.{slug}"],
                slug,
            )
            cat = next(c for c in catalog if c["slug"] == slug)
            self.assertTrue(cat["full_article"], slug)
            self.assertFalse(cat["encyclopedia_stub"], slug)

    def test_required_facts_and_13_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        self.assertIn("event.avro-1938", by_slug["avro-1938-chess-tournament"])
        self.assertIn("event.st-petersburg-1914", by_slug["st-petersburg-1914-international-chess-tournament"])
        self.assertIn("April 21", by_slug["st-petersburg-1914-international-chess-tournament"])
        self.assertIn("16½ / 21", by_slug["hastings-1895-international-chess-congress"])
        self.assertIn("+15 −3 =3", by_slug["hastings-1895-international-chess-congress"])
        self.assertIn("Immortal Game", by_slug["london-1851-international-chess-tournament"])
        self.assertIn("metadata only", by_slug["zurich-1953-candidates-tournament"])
        self.assertIn("15 Aspirants for the World Championship", by_slug["zurich-1953-candidates-tournament"])

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 13)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])


if __name__ == "__main__":
    unittest.main()
