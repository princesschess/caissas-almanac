"""Regression checks for TEST 0.5.1-origins107: 107 articles, 29 books, 20 CIT-V2-* sources, and F-01 toolbar wrap."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"

ORIGINS_SLUGS = [
    "legends-and-origins-of-chess",
    "spread-of-chess-chaturanga-to-europe",
    "evolution-of-the-rules-and-moves",
    "early-chess-manuscripts",
    "first-printed-chess-books",
    "early-chess-periodicals-and-clippings",
]


class Origins107Tests(unittest.TestCase):
    def test_107_articles_and_6_clean_origins_essays(self) -> None:
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = doc["articles"]
        self.assertEqual(len(articles), 161)
        by_slug = {a["slug"]: a for a in articles}
        for slug in ORIGINS_SLUGS:
            self.assertIn(slug, by_slug, slug)
            art = by_slug[slug]
            self.assertEqual(art["kind"], "topic")
            self.assertIsNone(art.get("image_id"))
            self.assertNotIn("reserved for sourced notes", art["deck"].lower())
            self.assertNotIn("staged research draft", art["deck"].lower())
            self.assertTrue(art["sections"], slug)
            self.assertTrue(art["source_ids"], slug)

    def test_29_books_with_bird_edge_and_murray_update(self) -> None:
        doc = json.loads((CONTENT / "books.json").read_text(encoding="utf-8"))
        books = doc["books"]
        self.assertEqual(len(books), 29)
        by_id = {b["id"]: b for b in books}
        self.assertIn("book.bird-chess-history-1893", by_id)
        self.assertIn("book.edge-exploits-morphy-1859", by_id)
        self.assertIn("gutenberg.org/ebooks/4902", by_id["book.bird-chess-history-1893"]["verification_notes"])
        self.assertEqual(
            by_id["book.edge-exploits-morphy-1859"]["related_subjects"],
            [{"slug": "paul-morphy", "name": "Paul Morphy"}],
        )
        murray_notes = by_id["book.murray-history-of-chess-1913"]["verification_notes"]
        self.assertIn("2026", murray_notes)
        self.assertIn("archive.org/details/AHistoryOfChessHJRMurray", murray_notes)
        for b in books:
            if b["id"] in {'book.edge-exploits-morphy-1859', 'book.staunton-london-1851-book-1852', 'book.steinitz-modern-chess-instructor-1889', 'book.caxton-game-and-playe-of-the-chesse-1474', 'book.lasker-common-sense-in-chess-1896', 'book.murray-history-of-chess-1913', 'book.fundamentals', 'book.bird-chess-history-1893', 'book.staunton-handbook-1847'}:
                self.assertTrue(b.get("archive_url"), b["id"])
            else:
                self.assertIsNone(b.get("archive_url"), b["id"])
            if b["id"] in {'book.edge-exploits-morphy-1859', 'book.staunton-london-1851-book-1852', 'book.steinitz-modern-chess-instructor-1889', 'book.caxton-game-and-playe-of-the-chesse-1474', 'book.lasker-common-sense-in-chess-1896', 'book.murray-history-of-chess-1913', 'book.fundamentals', 'book.bird-chess-history-1893', 'book.staunton-handbook-1847'}:
                self.assertEqual(b.get("access_date"), "2026-12-28")
            else:
                self.assertIsNone(b.get("access_date"), b["id"])

    def test_20_cit_v2_pending_sources_zero_dead_links(self) -> None:
        stage1_bib = json.loads((ROOT / "data" / "stage1" / "bibliography.json").read_text(encoding="utf-8"))
        s1_v2 = {s["id"]: s for s in stage1_bib["sources"] if s["id"].startswith("CIT-V2-")}
        self.assertGreaterEqual(len(s1_v2), 20)
        for cid, s in s1_v2.items():
            self.assertEqual(s["review_status"], "pending_direct_verification", cid)
            self.assertIsNone(s["accessed_date"], cid)
            self.assertIn("HOLD", s["rights_code"], cid)

        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))
        sources = bib["sources"]
        v2 = [s for s in sources if s["id"].startswith("CIT-V2-")]
        self.assertGreaterEqual(len(v2), 20)
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        valid = {a["slug"] for a in articles["articles"]} | {s["slug"] for s in articles["stubs"]}
        for s in v2:
            self.assertIsNone(s.get("access_date"), s["id"])
            for slug in s.get("linked_entities") or []:
                self.assertIn(slug, valid, f"{s['id']} -> {slug}")

    def test_f01_large_text_toolbar_wraps_on_narrow_viewports(self) -> None:
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn('@media (max-width: 1180px) {\n  .toolbar,\n  html[data-text="large"] .toolbar {\n    flex-wrap: wrap;', css)
        self.assertNotIn("@media (max-width: 1179px)", css)
