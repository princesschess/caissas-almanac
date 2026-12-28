"""Regression checks for TEST 0.6.8-brand-and-verify: brand sweep, catalog status bar, Online Verification Batch 01."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "data" / "content"


class BrandVerify068Tests(unittest.TestCase):
    def test_zero_ui_visible_chessopedia_strings(self):
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        bad_js = [ln for ln in js.splitlines() if "Chessopedia" in ln and "X-Chessopedia" not in ln]
        self.assertEqual(bad_js, [], f"Leftover UI brand strings in app.js: {bad_js}")
        self.assertIn('setStatus(`The Tournament Hall (Catalog)', js)

        main_rs = (ROOT / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
        self.assertNotIn("0.3.4-bio49", main_rs)
        self.assertIn("Caïssa’s Almanac — could not start", main_rs)
        self.assertIn("Caïssa’s Almanac — The Multimedia Encyclopedia of Chess (TEST 0.7.2-wave12)", main_rs)

        articles_raw = (CONTENT / "articles.json").read_text(encoding="utf-8")
        self.assertNotIn("Chessopedia", articles_raw)

    def test_online_verification_batch_01(self):
        arts = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in arts}
        self.assertIn("July 14, 1829", by_slug["henry-bird"])
        self.assertIn("August 7, 1829", by_slug["henry-bird"])
        self.assertIn("1829–1908", by_slug["bird-03-early-international-tournaments-and-bird-opening"])
        self.assertIn("Part II, Chapter V", by_slug["murray-02-chess-in-medieval-europe-and-moralities"])
        self.assertIn("pp. 529–558", by_slug["murray-02-chess-in-medieval-europe-and-moralities"])

        books_doc = json.loads((CONTENT / "books.json").read_text(encoding="utf-8"))
        books = books_doc.get("books", books_doc)
        bird_book = next(b for b in books if b["id"] == "book.bird-chess-history-1893")
        self.assertEqual(bird_book["archive_url"], "https://www.gutenberg.org/ebooks/4902")
        self.assertEqual(bird_book["access_date"], "2026-12-28")
        self.assertIn("1830–1906", bird_book["verification_notes"])


if __name__ == "__main__":
    unittest.main()
