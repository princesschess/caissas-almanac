"""Regression checks for TEST 0.6.9-verified-books: Online Verification Batches 02 & 03."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "data" / "content"

VERIFIED_BOOKS = {
    "book.bird-chess-history-1893": "https://www.gutenberg.org/ebooks/4902",
    "book.murray-history-of-chess-1913": "https://archive.org/details/AHistoryOfChessHJRMurray",
    "book.edge-exploits-morphy-1859": "https://www.gutenberg.org/ebooks/34180",
    "book.staunton-london-1851-book-1852": "https://archive.org/details/chesstournament00staugoog",
    "book.steinitz-modern-chess-instructor-1889": "https://archive.org/details/modernchessinstr00steirich",
    "book.staunton-handbook-1847": "https://archive.org/details/chessplayershan00staugoog",
    "book.lasker-common-sense-in-chess-1896": "https://archive.org/details/commonsenseinche00laskrich",
    "book.fundamentals": "https://www.gutenberg.org/ebooks/33870",
    "book.caxton-game-and-playe-of-the-chesse-1474": "https://www.gutenberg.org/ebooks/10672",
}


class VerifiedBooks069Tests(unittest.TestCase):
    def test_nine_verified_books_and_remaining_null(self):
        books_doc = json.loads((CONTENT / "books.json").read_text(encoding="utf-8"))
        books = books_doc.get("books", books_doc)
        self.assertEqual(len(books), 29)
        by_id = {b["id"]: b for b in books}
        for bid, url in VERIFIED_BOOKS.items():
            self.assertIn(bid, by_id)
            self.assertEqual(by_id[bid]["archive_url"], url, bid)
            self.assertEqual(by_id[bid]["access_date"], "2026-12-28", bid)
        for b in books:
            if b["id"] not in VERIFIED_BOOKS:
                self.assertIsNone(b.get("archive_url"), b["id"])
                self.assertIsNone(b.get("access_date"), b["id"])

    def test_time_1972_ray_kennedy_metadata_and_excerpt_null(self):
        press = json.loads((CONTENT / "press.json").read_text(encoding="utf-8"))
        rec = next(r for r in press["magazine_coverage"] if r["id"] == "mag-time-1972-07-31-battle-of-the-brains")
        self.assertEqual(rec["author"], "Ray Kennedy")
        self.assertEqual(rec["access_date"], "2026-12-28")
        self.assertIsNone(rec["public_domain_excerpt"])
        self.assertEqual(rec["rights_status"], "metadata_and_summary_only")


if __name__ == "__main__":
    unittest.main()
