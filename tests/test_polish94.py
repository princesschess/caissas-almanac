"""Regression checks for Kit Tier 1 fixes (F-01..F-04, UX A/B) and 7 new events in TEST 0.4.0-polish94."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from chessopedia import db, server

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

EVENT_SLUGS = (
    "san-sebastian-1911-international-chess-tournament",
    "london-1883-international-chess-tournament",
    "vienna-1882-international-chess-tournament",
    "palma-de-mallorca-1970-interzonal-tournament",
    "world-chess-championship-2023",
    "world-chess-championship-2018",
    "world-chess-championship-2013",
)

NEW_CIT_PREFIXES = (
    "CIT-E70-", "CIT-E72-", "CIT-E73-", "CIT-E75-", "CIT-E78-", "CIT-E79-", "CIT-E80-",
)


class Polish94Tests(unittest.TestCase):
    def test_93_articles_no_dup_ny1924_and_12_pending_citations(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)
        self.assertEqual(len(catalog), 1233)

        # #68 New York 1924 preserved without duplicating
        ny24 = [a for a in articles if a["slug"] == "new-york-1924"]
        self.assertEqual(len(ny24), 1)
        self.assertFalse(any(a["slug"] == "new-york-1924-international-chess-tournament" for a in articles))

        for slug in EVENT_SLUGS:
            art = next(a for a in articles if a["slug"] == slug)
            self.assertEqual(art["completeness"], "unverified", slug)
            self.assertIsNone(art.get("image_id"), slug)
            deck = art.get("deck") or ""
            self.assertTrue(deck, slug)
            self.assertFalse(deck.endswith("…"), slug)
            self.assertEqual(
                [e["id"] for e in entities if e.get("route") == f"#/article/{slug}"],
                [f"event.{slug}"],
                slug,
            )

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 12)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])

    def test_f01_f02_f04_and_ux_b_placeholder(self) -> None:
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 1180px)", css)
        self.assertIn(".inline-code", css)

        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("return { id: section.id, heading: section.heading, html };", js)
        self.assertIn("<h2>${escapeHtml(section.heading)}</h2>", js)
        self.assertIn("Archival photograph<br />pending rights verification", js)
        self.assertIn("Portrait pending<br />rights verification", js)

        self.assertTrue(server.LocalThreadingHTTPServer.allow_reuse_address)
        self.assertTrue(server.LocalThreadingHTTPServer.daemon_threads)
        self.assertGreaterEqual(server.LocalThreadingHTTPServer.request_queue_size, 64)

    def test_f03_inline_backticks_rendered_and_xss_escaped(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        start = js.index("function formatRichText(")
        end = js.index("function renderMarkdownBlock(")
        fn = js[start:end]
        script = f"""
const escapeHtml = (s) => String(s)
  .replace(/&/g, "&amp;")
  .replace(/</g, "&lt;")
  .replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;");
const routeForSlug = (slug) => `#/article/${{slug}}`;
const titleForSlug = (slug) => slug;
const cite = (id) => `[${{id}}]`;
{fn}
console.log(JSON.stringify([
  formatRichText("Plate `ggbain.36710` and `1.b4` with `+7 -3 =11` and Clio `HOLD`."),
  formatRichText("Unsafe `<script>alert(1)</script>` test"),
]));
"""
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(proc.stdout)
        self.assertNotIn("`", out[0])
        self.assertIn('<code class="inline-code">ggbain.36710</code>', out[0])
        self.assertIn('<code class="inline-code">1.b4</code>', out[0])
        self.assertIn('<code class="inline-code">+7 -3 =11</code>', out[0])
        self.assertIn('<code class="inline-code">HOLD</code>', out[0])
        self.assertNotIn("<script>", out[1])
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", out[1])

    def test_ux_a_event_queries_rank_first(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "p94.sqlite", DATA / "seed.json")
            try:
                db.populate_extra_search(conn, DATA)
                for q, expected_id in (
                    ("1972 World Chess Championship", "event.world-chess-championship-1972"),
                    ("World Chess Championship 2024", "event.world-chess-championship-2024"),
                    ("Hastings 1895", "event.hastings-1895-international-chess-congress"),
                    ("AVRO 1938", "event.avro-1938"),
                ):
                    hits = db.search(conn, q, limit=10)
                    self.assertTrue(hits, q)
                    self.assertEqual(hits[0]["id"], expected_id, f"{q} -> {[(h['id'], h['title']) for h in hits[:3]]}")
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
