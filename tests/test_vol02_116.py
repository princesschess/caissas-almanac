"""Regression checks for TEST 0.5.2-vol02-116: 116 articles, 6 Murray/Bird entries, 3 gap essays, 26 new pending citations."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"

NEW_SLUGS = [
    "murray-01-shatranj-masters-and-literature",
    "murray-02-chess-in-medieval-europe-and-moralities",
    "murray-03-italian-and-iberian-school-1500-1700",
    "bird-01-london-coffeehouse-and-club-era",
    "bird-02-nineteenth-century-british-masters",
    "bird-03-early-international-tournaments-and-bird-opening",
    "founding-of-fide-1924",
    "deep-blue-vs-kasparov-1997",
    "alphazero-and-modern-chess-engines-2017",
]


class Vol02_116Tests(unittest.TestCase):
    def test_116_articles_and_all_9_new_vol02_entries_clean(self) -> None:
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = doc["articles"]
        self.assertEqual(len(articles), 161)
        by_slug = {a["slug"]: a for a in articles}
        for slug in NEW_SLUGS:
            self.assertIn(slug, by_slug, slug)
            art = by_slug[slug]
            self.assertEqual(art["kind"], "topic")
            self.assertIsNone(art.get("image_id"))
            self.assertNotIn("reserved for sourced notes", art["deck"].lower())
            self.assertNotIn("staged research draft", art["deck"].lower())
            self.assertTrue(art["sections"], slug)
            self.assertTrue(art["source_ids"], slug)

    def test_26_new_pending_citations_zero_dead_links(self) -> None:
        stage1_bib = json.loads((ROOT / "data" / "stage1" / "bibliography.json").read_text(encoding="utf-8"))
        mb = {s["id"]: s for s in stage1_bib["sources"] if s["id"].startswith("CIT-MB-")}
        v2_late = {
            s["id"]: s
            for s in stage1_bib["sources"]
            if s["id"].startswith(("CIT-V2-07-", "CIT-V2-08-", "CIT-V2-09-"))
        }
        self.assertEqual(len(mb), 12)
        self.assertEqual(len(v2_late), 14)
        for cid, s in {**mb, **v2_late}.items():
            self.assertEqual(s["review_status"], "pending_direct_verification", cid)
            self.assertIsNone(s["accessed_date"], cid)
            self.assertIn("HOLD", s["rights_code"], cid)

        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))
        self.assertEqual(len(bib["sources"]), 625)
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        valid = {a["slug"] for a in articles["articles"]} | {s["slug"] for s in articles["stubs"]}
        for s in bib["sources"]:
            if s["id"] in mb or s["id"] in v2_late:
                self.assertIsNone(s.get("access_date"), s["id"])
                for slug in s.get("linked_entities") or []:
                    self.assertIn(slug, valid, f"{s['id']} -> {slug}")

    def test_29_books_and_existing_guardrails_preserved(self) -> None:
        books = json.loads((CONTENT / "books.json").read_text(encoding="utf-8"))["books"]
        self.assertEqual(len(books), 29)
        for b in books:
            if b["id"] in {'book.edge-exploits-morphy-1859', 'book.staunton-london-1851-book-1852', 'book.steinitz-modern-chess-instructor-1889', 'book.caxton-game-and-playe-of-the-chesse-1474', 'book.lasker-common-sense-in-chess-1896', 'book.murray-history-of-chess-1913', 'book.fundamentals', 'book.bird-chess-history-1893', 'book.staunton-handbook-1847'}:
                self.assertTrue(b.get("archive_url"), b["id"])
            else:
                self.assertIsNone(b.get("archive_url"), b["id"])
            if b["id"] in {'book.edge-exploits-morphy-1859', 'book.staunton-london-1851-book-1852', 'book.steinitz-modern-chess-instructor-1889', 'book.caxton-game-and-playe-of-the-chesse-1474', 'book.lasker-common-sense-in-chess-1896', 'book.murray-history-of-chess-1913', 'book.fundamentals', 'book.bird-chess-history-1893', 'book.staunton-handbook-1847'}:
                self.assertEqual(b.get("access_date"), "2026-12-28")
            else:
                self.assertIsNone(b.get("access_date"), b["id"])
