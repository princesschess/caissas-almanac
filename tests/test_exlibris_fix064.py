"""Regression checks for TEST 0.6.4-exlibris-fix: SIG-01 caption contrast, #/backups kicker, Sindarov link."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
CONTENT = ROOT / "data" / "content"


class ExLibrisFix064Tests(unittest.TestCase):
    def test_ex_libris_caption_and_backups_kicker_contrast(self):
        css = (WEB / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn(".portrait-placeholder.has-ex-libris .portrait-placeholder-label", css)
        self.assertIn("color: #f5efe0;", css)
        self.assertIn(".backups-view .kicker", css)
        self.assertIn("color: #564622;", css)
        js = (WEB / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('class="paper-view backups-view"', js)

    def test_sindarov_links_dommaraju_gukesh(self):
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        sindarov = next(a for a in articles if a["slug"] == "javokhir-sindarov")
        blob = json.dumps(sindarov)
        self.assertIn("[[dommaraju-gukesh]]", blob)
        self.assertNotIn("[[dommaraju-gukesh|", blob)


if __name__ == "__main__":
    unittest.main()
