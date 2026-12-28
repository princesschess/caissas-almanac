"""Regression checks for Spassky + #24-#28 and article press coverage in TEST 0.3.2-spassky28."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from chessopedia import db

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"
APP_JS = ROOT / "web" / "js" / "app.js"

NEW_SLUGS = (
    "boris-spassky",
    "alexandra-kosteniuk",
    "vladimir-kramnik",
    "irina-krush",
    "kateryna-lagno",
    "bent-larsen",
)

NEW_CIT_PREFIXES = (
    "CIT-P45-", "CIT-P24-", "CIT-P25-", "CIT-P26-", "CIT-P27-", "CIT-P28-",
)

ALL_23_QUERIES = (
    ("Chiburdanidze", "maia-chiburdanidze"),
    ("Chigorin", "mikhail-chigorin"),
    ("La Bourdonnais", "louis-charles-mahe-de-la-bourdonnais"),
    ("Ding Liren", "ding-liren"),
    ("Euwe", "max-euwe"),
    ("Fine", "reuben-fine"),
    ("Fischer", "bobby-fischer"),
    ("Gaprindashvili", "nona-gaprindashvili"),
    ("Gukesh", "dommaraju-gukesh"),
    ("Hou Yifan", "hou-yifan"),
    ("Karpov", "anatoly-karpov"),
    ("Kasimdzhanov", "rustam-kasimdzhanov"),
    ("Kasparov", "garry-kasparov"),
    ("Keres", "paul-keres"),
    ("Khalifman", "alexander-khalifman"),
    ("Koneru Humpy", "koneru-humpy"),
    ("Korchnoi", "viktor-korchnoi"),
    ("Spassky", "boris-spassky"),
    ("Boris Spassky", "boris-spassky"),
    ("Kosteniuk", "alexandra-kosteniuk"),
    ("Alexandra Kosteniuk", "alexandra-kosteniuk"),
    ("Kramnik", "vladimir-kramnik"),
    ("Vladimir Kramnik", "vladimir-kramnik"),
    ("Krush", "irina-krush"),
    ("Irina Krush", "irina-krush"),
    ("Lagno", "kateryna-lagno"),
    ("Kateryna Lagno", "kateryna-lagno"),
    ("Larsen", "bent-larsen"),
    ("Bent Larsen", "bent-larsen"),
)


def _extract_js_function(source: str, name: str) -> str:
    match = re.search(rf"function\s+{name}\s*\(", source)
    if not match:
        raise AssertionError(f"Function {name} not found")
    i = match.end() - 1
    depth = 0
    while i < len(source):
        if source[i] == "(":
            depth += 1
        elif source[i] == ")":
            depth -= 1
            if depth == 0:
                break
        i += 1
    start_body = source.index("{", i)
    depth = 0
    j = start_body
    while j < len(source):
        if source[j] == "{":
            depth += 1
        elif source[j] == "}":
            depth -= 1
            if depth == 0:
                return source[match.start():j + 1]
        j += 1
    raise AssertionError(f"Unclosed body for {name}")


class Spassky28IntegrationTests(unittest.TestCase):
    def test_33_articles_spassky_reconciled_and_game_linked(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]
        games = json.loads((CONTENT / "games.json").read_text(encoding="utf-8"))["games"]

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)
        self.assertEqual(len(catalog), 1233)

        for slug in NEW_SLUGS:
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
                [f"person.{slug}"],
                slug,
            )
            self.assertFalse(any(s["slug"] == slug for s in stubs), slug)
            cat = next(c for c in catalog if c["slug"] == slug)
            self.assertTrue(cat["full_article"], slug)
            self.assertFalse(cat["encyclopedia_stub"], slug)

        spassky_game = next(g for g in games if g["id"] == "game.polgar-spassky-budapest1993")
        self.assertEqual(spassky_game["black_id"], "person.boris-spassky")

    def test_required_facts_and_40_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        bs = by_slug["boris-spassky"]
        for needle in ("February 27, 2025", "Moscow", "5–10", "12½–17½", "15 draws", "Game 2 forfeit", "+7 −3 =11"):
            self.assertIn(needle, bs)

        ak = by_slug["alexandra-kosteniuk"]
        for needle in ("4128125", "March 2023", "Switzerland"):
            self.assertIn(needle, ak)

        self.assertIn("4101588", by_slug["vladimir-kramnik"])
        self.assertIn("2012782", by_slug["irina-krush"])
        self.assertIn("2026", by_slug["irina-krush"])

        kl = by_slug["kateryna-lagno"]
        for needle in ("14109336", "Kateryna Lahno", "pending"):
            self.assertIn(needle, kl)
        self.assertNotIn("14109330", kl)

        bl = by_slug["bent-larsen"]
        self.assertIn("three World Championship Candidates semifinals", bl)
        self.assertNotIn("+11 −2 =10", bl)
        self.assertNotIn("+9 −2 =7", bl)

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 40)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])
            self.assertIn("search_web summary, direct-fetch pending, 2026-12-27.", src["notes"], src["id"])

    def test_all_23_biographies_rank_first_and_surnames_exact(self) -> None:
        expected_sorts = {
            "person.boris-spassky": ("Spassky, Boris", "S"),
            "person.alexandra-kosteniuk": ("Kosteniuk, Alexandra", "K"),
            "person.vladimir-kramnik": ("Kramnik, Vladimir", "K"),
            "person.irina-krush": ("Krush, Irina", "K"),
            "person.kateryna-lagno": ("Lagno, Kateryna", "L"),
            "person.bent-larsen": ("Larsen, Bent", "L"),
            "person.dommaraju-gukesh": ("Gukesh, Dommaraju", "G"),
        }
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "s28.sqlite", DATA / "seed.json")
            try:
                db.populate_extra_search(conn, DATA)
                entries = {e["id"]: e for e in db.list_entries(conn)}
                for eid, (sort_name, letter) in expected_sorts.items():
                    self.assertEqual(entries[eid]["sort_name"], sort_name, eid)
                    self.assertEqual(entries[eid]["letter"], letter, eid)
                for q, slug in ALL_23_QUERIES:
                    hits = db.search(conn, q, limit=10)
                    self.assertTrue(hits, q)
                    self.assertEqual(hits[0]["id"], f"person.{slug}", f"{q} -> {hits[:3]}")
            finally:
                conn.close()

    def test_article_press_coverage_helper_and_xss_safety(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        press = json.loads((CONTENT / "press.json").read_text(encoding="utf-8"))
        script = f"""
const CONTENT = {{ press: {json.dumps(press)} }};
{_extract_js_function(js, "escapeHtml")}
{_extract_js_function(js, "safeExternalUrl")}
{_extract_js_function(js, "pressHeadlineInfo")}
{_extract_js_function(js, "pressHeadlineHtml")}
{_extract_js_function(js, "pressPublicationHtml")}
{_extract_js_function(js, "pressRightsInfo")}
{_extract_js_function(js, "pressCoverageForSlug")}
{_extract_js_function(js, "renderArticlePressCoverage")}

const expected = {{
  "judit-polgar": 14,
  "jose-raul-capablanca": 10,
  "new-york-1924": 10,
  "sofia-polgar": 9,
  "alexander-alekhine": 10,
  "susan-polgar": 8,
  "richard-reti": 7,
  "emanuel-lasker": 8,
  "boris-spassky": 4,
  "bobby-fischer": 5,
  "anatoly-karpov": 3,
  "garry-kasparov": 5,
}};
for (const [slug, count] of Object.entries(expected)) {{
  const items = pressCoverageForSlug(slug);
  if (items.length !== count) throw new Error(`${{slug}}: expected ${{count}}, got ${{items.length}}`);
  const html = renderArticlePressCoverage(slug, items);
  if (!html.includes('data-testid="article-press-coverage"')) throw new Error(`${{slug}}: missing section`);
  if (/javascript:/i.test(html)) throw new Error(`${{slug}}: unsafe javascript url`);
}}
if (renderArticlePressCoverage("irina-krush") !== "") throw new Error("unexpected press for irina-krush");
if (safeExternalUrl("javascript:alert(1)") !== "") throw new Error("javascript URL leaked");
if (safeExternalUrl("data:text/html,<script>") !== "") throw new Error("data URL leaked");
if (safeExternalUrl("https://example.com/a") !== "https://example.com/a") throw new Error("valid https rejected");

// Verify XSS escaping and that excerpts only render for public_domain_us
const xssHtml = renderArticlePressCoverage("test", [
  {{
    id: "t1",
    publication: "Pub",
    date: "2020-01-01",
    headline: "<script>alert(1)</script>",
    original_summary: "<img src=x onerror=alert(2)>",
    rights_status: "copyrighted_citation_and_summary_only",
    public_domain_excerpt: "SHOULD_NOT_SHOW",
    source_url: "javascript:alert(3)",
  }},
  {{
    id: "t2",
    publication: "US Paper",
    date: "1924-03-28",
    headline: "PD Story",
    original_summary: "Summary",
    rights_status: "public_domain_us",
    public_domain_excerpt: "Verified <b>PD</b> excerpt",
    source_url: "https://example.org/pd",
  }},
]);
if (xssHtml.includes("<script>") || xssHtml.includes("<img")) throw new Error("XSS unescaped");
if (xssHtml.includes("SHOULD_NOT_SHOW")) throw new Error("Copyrighted excerpt leaked");
if (xssHtml.includes("javascript:")) throw new Error("Unsafe link leaked");
if (!xssHtml.includes("Verified &lt;b&gt;PD&lt;/b&gt; excerpt")) throw new Error("PD excerpt missing or unescaped");
if (!xssHtml.includes("US Public Domain") || !xssHtml.includes("Citation &amp; Summary Only")) throw new Error("Rights badges missing");
console.log("PRESS_HELPER_OK");
"""
        out = subprocess.check_output(["node", "-"], input=script, text=True)
        self.assertEqual(out.strip(), "PRESS_HELPER_OK")


if __name__ == "__main__":
    unittest.main()
