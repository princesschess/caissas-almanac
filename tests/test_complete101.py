"""Grand Finale regression checks for ALL 92/92 queue entries (101 articles) in TEST 0.4.1-complete101."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

FINAL_8_SLUGS = (
    "classical-world-chess-championship-2000",
    "world-chess-championship-1960",
    "world-chess-championship-1948",
    "world-chess-championship-1935",
    "world-chess-championship-1927",
    "world-chess-championship-1921",
    "world-chess-championship-1894",
    "world-chess-championship-1886",
)

NEW_CIT_PREFIXES = (
    "CIT-E81-", "CIT-E86-", "CIT-E87-", "CIT-E88-",
    "CIT-E89-", "CIT-E90-", "CIT-E91-", "CIT-E92-",
)


class Complete101MilestoneTests(unittest.TestCase):
    def test_101_articles_final_8_and_timeline_links_preserved(self) -> None:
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
        self.assertIn("event.buenos-aires-1927", entity_ids)

        for slug in FINAL_8_SLUGS:
            art = next(a for a in articles if a["slug"] == slug)
            self.assertEqual(art["completeness"], "unverified", slug)
            self.assertIsNone(art.get("image_id"), slug)
            deck = art.get("deck") or ""
            self.assertTrue(deck, slug)
            self.assertFalse(deck.endswith("…"), slug)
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

        self.assertIn("8½–6½", by_slug["classical-world-chess-championship-2000"])
        self.assertIn("+2 −0 =13", by_slug["classical-world-chess-championship-2000"])
        self.assertIn("12½–8½", by_slug["world-chess-championship-1960"])
        self.assertIn("+6 −2 =13", by_slug["world-chess-championship-1960"])
        self.assertIn("14 / 20", by_slug["world-chess-championship-1948"])
        self.assertIn("15½–14½", by_slug["world-chess-championship-1935"])
        self.assertIn("+9 −8 =13", by_slug["world-chess-championship-1935"])
        self.assertIn("event.buenos-aires-1927", by_slug["world-chess-championship-1927"])
        self.assertIn("18½–15½", by_slug["world-chess-championship-1927"])
        self.assertIn("9–5", by_slug["world-chess-championship-1921"])
        self.assertIn("12–7", by_slug["world-chess-championship-1894"])
        self.assertIn("12½–7½", by_slug["world-chess-championship-1886"])
        self.assertIn("+10 −5 =5", by_slug["world-chess-championship-1886"])

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 13)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])


if __name__ == "__main__":
    unittest.main()
