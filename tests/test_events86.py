"""Regression checks for 8 classic tournaments (#59, #60, #62-#67) in TEST 0.3.9-events86."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

EVENT_SLUGS = (
    "second-piatigorsky-cup",
    "groningen-1946-international-chess-tournament",
    "moscow-1936-international-chess-tournament",
    "nottingham-1936-international-chess-tournament",
    "moscow-1935-international-chess-tournament",
    "bled-1931-international-chess-tournament",
    "new-york-1927-international-chess-tournament",
    "moscow-1925-international-chess-tournament",
)

NEW_CIT_PREFIXES = (
    "CIT-E59-", "CIT-E60-", "CIT-E62-", "CIT-E63-",
    "CIT-E64-", "CIT-E65-", "CIT-E66-", "CIT-E67-",
)


class Events86IntegrationTests(unittest.TestCase):
    def test_86_articles_and_8_tournaments_promoted(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)
        self.assertEqual(len(catalog), 1233)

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

    def test_required_facts_and_23_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        self.assertIn("11½ / 18", by_slug["second-piatigorsky-cup"])
        self.assertIn("14½ / 19", by_slug["groningen-1946-international-chess-tournament"])
        self.assertIn("13 / 18", by_slug["moscow-1936-international-chess-tournament"])
        self.assertIn("+6 −0 =8", by_slug["nottingham-1936-international-chess-tournament"])
        self.assertIn("+7 −1 =6", by_slug["nottingham-1936-international-chess-tournament"])
        self.assertIn("biological miracle", by_slug["moscow-1935-international-chess-tournament"])
        self.assertIn("20½ / 26", by_slug["bled-1931-international-chess-tournament"])
        self.assertIn("14 / 20", by_slug["new-york-1927-international-chess-tournament"])
        self.assertIn("metadata only", by_slug["new-york-1927-international-chess-tournament"])
        self.assertIn("15½ / 20", by_slug["moscow-1925-international-chess-tournament"])

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 23)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])


if __name__ == "__main__":
    unittest.main()
