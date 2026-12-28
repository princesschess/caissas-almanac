"""Regression checks for Vol. 02 Book Catalog (#/books, 27 books) in TEST 0.5.0-vol02."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"


class Vol02BookCatalogTests(unittest.TestCase):
    def test_27_books_zero_dups_zero_dead_links_and_honest_pending(self) -> None:
        books_doc = json.loads((CONTENT / "books.json").read_text(encoding="utf-8"))
        books = books_doc["books"]
        self.assertGreaterEqual(len(books), 27)
        ids = [b["id"] for b in books]
        self.assertEqual(len(ids), len(set(ids)))

        # Baseline records preserved
        for bid in ("book.polgar-trilogy", "book.chess-strategy", "book.fundamentals", "book.ny1924-alekhine"):
            self.assertIn(bid, ids)

        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        valid = {a["slug"] for a in articles_doc["articles"]} | {s["slug"] for s in articles_doc["stubs"]}

        allowed_cats = {"manuscript", "treatise", "tournament_book", "endgame", "anthology", "history", "rules"}
        allowed_rights = {"public_domain_us_candidate", "HOLD_non_us_pre_1931_pending_scan", "metadata_and_summary_only"}
        for b in books:
            self.assertIn(b.get("category"), allowed_cats, b["id"])
            self.assertIn(b.get("rights_status"), allowed_rights, b["id"])
            if b["id"] in {'book.edge-exploits-morphy-1859', 'book.staunton-london-1851-book-1852', 'book.steinitz-modern-chess-instructor-1889', 'book.caxton-game-and-playe-of-the-chesse-1474', 'book.lasker-common-sense-in-chess-1896', 'book.murray-history-of-chess-1913', 'book.fundamentals', 'book.bird-chess-history-1893', 'book.staunton-handbook-1847'}:
                self.assertTrue(b.get("archive_url"), b["id"])
            else:
                self.assertIsNone(b.get("archive_url"), b["id"])
            if b["id"] in {'book.edge-exploits-morphy-1859', 'book.staunton-london-1851-book-1852', 'book.steinitz-modern-chess-instructor-1889', 'book.caxton-game-and-playe-of-the-chesse-1474', 'book.lasker-common-sense-in-chess-1896', 'book.murray-history-of-chess-1913', 'book.fundamentals', 'book.bird-chess-history-1893', 'book.staunton-handbook-1847'}:
                self.assertEqual(b.get("access_date"), "2026-12-28")
            else:
                self.assertIsNone(b.get("access_date"), b["id"])
            if b.get("author_slug"):
                self.assertIn(b["author_slug"], valid, b["id"])
            for s in b.get("related_subjects") or []:
                self.assertIn(s["slug"], valid, f"{b['id']} -> {s}")

    def test_ui_wiring_and_js_filter_sort_helper(self) -> None:
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="#/books"', html)
        self.assertIn('data-testid="more-books"', html)

        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('data-testid="open-books-catalog"', js)
        self.assertIn('else if (view === "books") renderBooks();', js)
        self.assertIn("safeExternalUrl(", js)

        start = js.index("function parseBookSortYear(")
        end = js.index("function renderBooks(")
        helpers = js[start:end]
        books = json.dumps(json.loads((CONTENT / "books.json").read_text(encoding="utf-8"))["books"])
        script = f"""
{helpers}
const books = {books};
const earliest = filterAndSortBooks(books, {{ sort: "year-asc" }});
const latest = filterAndSortBooks(books, {{ sort: "year-desc" }});
const tourneys = filterAndSortBooks(books, {{ category: "tournament_book" }});
const metaOnly = filterAndSortBooks(books, {{ rights: "metadata_and_summary_only" }});
const capSearch = filterAndSortBooks(books, {{ query: "capablanca" }});
const xssSafe = bookRightsMeta("unknown");
console.log(JSON.stringify({{
  firstId: earliest[0].id,
  lastId: latest[0].id,
  tourneyCount: tourneys.length,
  metaCount: metaOnly.length,
  capHit: capSearch.some((b) => b.id === "book.fundamentals"),
  metaLabel: xssSafe.label,
}}));
"""
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(proc.stdout)
        self.assertEqual(out["firstId"], "book.libro-de-los-juegos-1283")
        self.assertEqual(out["lastId"], "book.polgar-trilogy")
        self.assertEqual(out["tourneyCount"], 5)
        self.assertEqual(out["metaCount"], 7)
        self.assertTrue(out["capHit"])
        self.assertEqual(out["metaLabel"], "Metadata & Summary Only")


if __name__ == "__main__":
    unittest.main()
