"""Regression checks for 5 marquee WCh event articles (#85, #84, #83, #82, #77) in TEST 0.3.7-events73."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

EVENT_SLUGS = (
    "world-chess-championship-1972",
    "world-chess-championship-1978",
    "world-chess-championship-19841985",
    "world-chess-championship-1985",
    "world-chess-championship-2024",
)

NEW_CIT_PREFIXES = (
    "CIT-E85-", "CIT-E84-", "CIT-E83-", "CIT-E82-", "CIT-E77-",
)


class Events73IntegrationTests(unittest.TestCase):
    def test_73_articles_and_5_wch_events_promoted(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]
        press = json.loads((CONTENT / "press.json").read_text(encoding="utf-8"))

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

        # Verify 4 matching press.json records surface on the new event pages
        all_press = press["newspaper_coverage"] + press["magazine_coverage"]
        matched = {
            p["id"]
            for p in all_press
            if any(s["slug"] in EVENT_SLUGS for s in (p.get("related_subjects") or []))
        }
        self.assertEqual(
            matched,
            {
                "mag-time-1972-07-31-battle-of-the-brains",
                "news-nyt-1978-10-19-karpov-korchnoi-baguio",
                "news-latimes-1985-02-karpov-kasparov-halted",
                "news-nyt-1985-11-10-kasparov-wins-title",
                "press-b2-news-hindu-2024-gukesh",
            },
        )

    def test_required_facts_and_15_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        self.assertIn("12½–8½", by_slug["world-chess-championship-1972"])
        self.assertIn("12½–7½", by_slug["world-chess-championship-1972"])
        self.assertIn("Game 2 forfeit", by_slug["world-chess-championship-1972"])
        self.assertIn("6–5 wins", by_slug["world-chess-championship-1978"])
        self.assertIn("16½–15½", by_slug["world-chess-championship-1978"])
        self.assertIn("+6 −5 =21", by_slug["world-chess-championship-1978"])
        self.assertIn("5–3 wins", by_slug["world-chess-championship-19841985"])
        self.assertIn("25–23", by_slug["world-chess-championship-19841985"])
        self.assertIn("+5 −3 =40", by_slug["world-chess-championship-19841985"])
        self.assertIn("13–11", by_slug["world-chess-championship-1985"])
        self.assertIn("+5 −3 =16", by_slug["world-chess-championship-1985"])
        self.assertIn("7½–6½", by_slug["world-chess-championship-2024"])
        self.assertIn("+3 −2 =9", by_slug["world-chess-championship-2024"])
        self.assertIn("CIT-DG-01", by_slug["world-chess-championship-2024"])

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 15)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])


if __name__ == "__main__":
    unittest.main()
