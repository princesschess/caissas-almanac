"""Regression checks for TEST 0.7.2-wave12: calm lead pill, 3-col cards/list toggle, catalog link fixes."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "data" / "content"


class CatalogPolish071Tests(unittest.TestCase):
    def test_catalog_calm_pill_and_cards_list_toggle(self):
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn("Index lead · Awaiting dossier", js)
        self.assertIn("chessopedia-view-catalog", js)
        self.assertIn("catalog-card-grid", js)
        self.assertIn("repeat(3, minmax(0, 1fr))", css)
        self.assertIn(".catalog-lead-pill", css)

    def test_catalog_article_links_reconciled(self):
        arts = {a["slug"] for a in json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]}
        cat = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]
        by_slug = {c["slug"]: c for c in cat}
        ny = by_slug["new-york-1924-international-chess-tournament"]
        self.assertTrue(ny["full_article"])
        self.assertTrue(ny["overlap"])
        self.assertEqual(ny["route"], "#/article/new-york-1924")
        self.assertIn("new-york-1924", arts)
        for s in ("henry-bird", "louis-paulsen"):
            self.assertTrue(by_slug[s]["full_article"], s)
            self.assertTrue(by_slug[s]["overlap"], s)
            self.assertEqual(by_slug[s]["route"], f"#/article/{s}")


if __name__ == "__main__":
    unittest.main()
