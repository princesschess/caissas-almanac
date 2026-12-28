"""Regression checks for #29-#34 and Press Batch 01 in TEST 0.3.3-press39."""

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
    "geza-maroczy",
    "frank-marshall",
    "alexander-mcdonnell",
    "paul-morphy",
    "mariya-muzychuk",
    "miguel-najdorf",
)

NEW_CIT_PREFIXES = (
    "CIT-P29-", "CIT-P30-", "CIT-P31-", "CIT-P32-", "CIT-P33-", "CIT-P34-",
)

ALL_29_QUERIES = (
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
    ("Kosteniuk", "alexandra-kosteniuk"),
    ("Kramnik", "vladimir-kramnik"),
    ("Krush", "irina-krush"),
    ("Lagno", "kateryna-lagno"),
    ("Larsen", "bent-larsen"),
    ("Maróczy", "geza-maroczy"),
    ("Maroczy", "geza-maroczy"),
    ("Frank Marshall", "frank-marshall"),
    ("Marshall", "frank-marshall"),
    ("McDonnell", "alexander-mcdonnell"),
    ("Morphy", "paul-morphy"),
    ("Muzychuk", "mariya-muzychuk"),
    ("Najdorf", "miguel-najdorf"),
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


class Press39IntegrationTests(unittest.TestCase):
    def test_39_articles_maroczy_marshall_reconciled(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)
        self.assertEqual(len(catalog), 1233)

        # topic.marshall-chess-club stays completely separate from person.frank-marshall
        self.assertTrue(any(e["id"] == "topic.marshall-chess-club" for e in entities))
        self.assertTrue(any(s["slug"] == "marshall-chess-club" for s in stubs))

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

    def test_required_facts_and_38_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        self.assertIn("Frank James Marshall", by_slug["frank-marshall"])
        am = by_slug["alexander-mcdonnell"]
        for needle in ("82", "85", "88", "26–43", "27–45", "portrait"):
            self.assertIn(needle, am)
        self.assertNotIn("YoavDothan", am)

        pm = by_slug["paul-morphy"]
        self.assertIn("1858", pm)
        self.assertIn("year-only", pm)

        mm = by_slug["mariya-muzychuk"]
        self.assertIn("14114550", mm)
        self.assertIn("3–6", mm)

        mn = by_slug["miguel-najdorf"]
        for needle in ("1939", "45-board", "1929", "1930"):
            self.assertIn(needle, mn)

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 38)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])

    def test_all_29_biographies_rank_first_and_surnames_exact(self) -> None:
        expected_sorts = {
            "person.geza-maroczy": ("Maróczy, Géza", "M"),
            "person.frank-marshall": ("Marshall, Frank James", "M"),
            "person.alexander-mcdonnell": ("McDonnell, Alexander", "M"),
            "person.paul-morphy": ("Morphy, Paul", "M"),
            "person.mariya-muzychuk": ("Muzychuk, Mariya", "M"),
            "person.miguel-najdorf": ("Najdorf, Miguel", "N"),
            "person.dommaraju-gukesh": ("Gukesh, Dommaraju", "G"),
        }
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "p39.sqlite", DATA / "seed.json")
            try:
                db.populate_extra_search(conn, DATA)
                entries = {e["id"]: e for e in db.list_entries(conn)}
                for eid, (sort_name, letter) in expected_sorts.items():
                    self.assertEqual(entries[eid]["sort_name"], sort_name, eid)
                    self.assertEqual(entries[eid]["letter"], letter, eid)
                for q, slug in ALL_29_QUERIES:
                    hits = db.search(conn, q, limit=10)
                    self.assertTrue(hits, q)
                    self.assertEqual(hits[0]["id"], f"person.{slug}", f"{q} -> {hits[:3]}")
            finally:
                conn.close()

    def test_press_batch01_integrity_patches_and_fallbacks(self) -> None:
        press = json.loads((CONTENT / "press.json").read_text(encoding="utf-8"))
        newspapers = press["newspaper_coverage"]
        magazines = press["magazine_coverage"]
        self.assertEqual(len(newspapers), 38)
        self.assertEqual(len(magazines), 33)

        by_id = {x["id"]: x for x in newspapers + magazines}
        # Judit's 5 confirmed metadata refinements applied
        self.assertEqual(by_id["news-bells-life-1835-01-labourdonnais-mcdonnell"]["date"], "1835-01-04")
        self.assertEqual(by_id["news-latimes-1985-02-karpov-kasparov-halted"]["date"], "1985-02-17")
        self.assertEqual(by_id["news-nyt-1997-05-12-deep-blue-kasparov"]["author"], "Bruce Weber")
        self.assertIn("Hartwig Cassel", by_id["mag-acb-1908-02-chigorin-tribute"]["author"])
        self.assertNotIn("Napier", by_id["mag-acb-1908-02-chigorin-tribute"]["author"])
        self.assertIn("Humpy Earns 2nd Title", by_id["mag-chesscom-2024-12-31-koneru-humpy-rapid"]["headline"])

        # All 20 new records remain strictly honest pending items
        for pid in (
            "news-bells-life-1835-01-labourdonnais-mcdonnell",
            "news-nyt-1969-06-18-spassky-wins-title",
            "mag-acb-1908-02-chigorin-tribute",
            "mag-chessbase-2026-12-11-sindarov-gukesh",
        ):
            self.assertIsNone(by_id[pid]["access_date"], pid)
            self.assertIsNone(by_id[pid]["public_domain_excerpt"], pid)

        # Verify UI rendering renders italic fallbacks (no raw brackets!) and calm badges
        js = APP_JS.read_text(encoding="utf-8")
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

const chigHtml = renderArticlePressCoverage("mikhail-chigorin");
if (chigHtml.includes("[exact headline pending direct fetch]")) throw new Error("raw bracket headline leaked");
if (!chigHtml.includes("Headline pending scan")) throw new Error("headline pending badge missing");
if (!chigHtml.includes("PD Candidate · Pending Scan")) throw new Error("PD candidate badge missing");
if (!chigHtml.includes("Pending direct check")) throw new Error("pending direct check pill missing");

const gapHtml = renderArticlePressCoverage("nona-gaprindashvili");
if (gapHtml.includes("[The New York Times")) throw new Error("raw bracket pub leaked");
if (!gapHtml.includes("Archival publication pending confirmation")) throw new Error("pub fallback missing");
console.log("PRESS39_UI_OK");
"""
        out = subprocess.check_output(["node", "-"], input=script, text=True)
        self.assertEqual(out.strip(), "PRESS39_UI_OK")


if __name__ == "__main__":
    unittest.main()
