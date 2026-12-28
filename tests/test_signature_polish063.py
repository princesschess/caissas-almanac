"""Regression checks for TEST 0.6.3-signature-polish: Iris & Imogen P1/P2 fixes + Ex Libris SVGs."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
CONTENT = ROOT / "data" / "content"


class SignaturePolish063Tests(unittest.TestCase):
    def test_imogen_toolbar_and_css_fixes(self):
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn('<nav class="toolbar" aria-label="Encyclopedia navigation">', html)
        self.assertNotIn('role="toolbar"', html)

        css = (WEB / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 800px), (max-height: 520px)", css)
        self.assertIn("height: auto;", css)
        self.assertIn("overflow-y: auto;", css)
        self.assertIn(".view-toggle-btn:focus-visible", css)
        self.assertIn("outline-offset: -3px;", css)
        self.assertIn("color: #4f5963;", css)
        self.assertNotIn("font-size: 0.68rem;", css)
        self.assertNotIn("font-size: 0.72rem;", css)
        self.assertNotIn("font-size: 0.74rem;", css)
        self.assertIn(".cabinet-stage:focus-visible", css)
        self.assertIn(".atlas-details summary:focus-visible", css)

    def test_cabinet_aria_and_ex_libris_svgs(self):
        js = (WEB / "js" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn('class="cabinet-thumbs" role="list"', js)
        self.assertIn('role="status" aria-live="polite"', js)
        self.assertIn('aria-describedby="cabinet-viewer-hint"', js)
        self.assertIn('zoomOutBtn.disabled = z <= 1', js)
        self.assertIn('zoomInBtn.disabled = z >= 4', js)
        self.assertIn("function renderExLibrisSvg(article)", js)
        self.assertIn("has-ex-libris", js)
        self.assertIn("ex-libris-svg", js)

    def test_iris_backups_stubs_atlas_cabinet_and_history_polish(self):
        js = (WEB / "js" / "app.js").read_text(encoding="utf-8")
        css = (WEB / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn("Create Snapshot", js)
        self.assertIn("Restore Snapshot", js)
        self.assertIn("backups-grid", js)
        self.assertIn("is-stubs-grid", js)
        self.assertIn("is-stub-card", js)
        self.assertIn("letter-count", js)
        self.assertIn("atlas-list-head", js)
        self.assertIn("atlas-link-count", js)
        self.assertIn("cabinet-art-eyebrow", js)
        self.assertIn("cabinet-stage-caption", js)
        self.assertIn("0 10px 24px rgba(15, 29, 48, 0.18)", css)
        self.assertIn('#btn-history[aria-expanded="true"]', css)
        self.assertIn("white-space: nowrap;", css)

    def test_wave9_bios_prose_cleaned(self):
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: a for a in articles}
        sindarov = json.dumps(by_slug["javokhir-sindarov"])
        self.assertNotIn("Dossier", sindarov)
        self.assertNotIn("dommaraju-gukesh`", sindarov)
        self.assertNotIn("`3+1+9=13`", sindarov)
        self.assertIn("Verification note:", sindarov)
        for slug in ("pedro-damiano", "ruy-lopez-de-segura", "giulio-cesare-polerio", "gioachino-greco"):
            blob = json.dumps(by_slug[slug])
            self.assertNotIn("<span", blob)
            self.assertNotIn("<em>", blob)


if __name__ == "__main__":
    unittest.main()
