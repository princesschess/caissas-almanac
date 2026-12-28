"""Targeted regression tests for Patch Slice 3 (F-07, F-08, F-04, N-02b)."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from chessopedia.db import (
    TYPEAHEAD_GROUPS,
    group_typeahead,
    list_entries,
    rebuild_database,
    search,
)

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "content" / "entities.json"
APP_JS = ROOT / "web" / "js" / "app.js"


def _extract_js_function(source: str, name: str) -> str:
    match = re.search(rf"\n  (?:async )?function {re.escape(name)}\(", source)
    if not match:
        raise AssertionError(f"JS function {name} not found in app.js")
    start = match.start() + 1
    paren_open = source.index("(", start)
    pdepth = 1
    j = paren_open + 1
    while j < len(source) and pdepth > 0:
        if source[j] == "(":
            pdepth += 1
        elif source[j] == ")":
            pdepth -= 1
        j += 1
    brace = source.index("{", j)
    depth = 1
    i = brace + 1
    while i < len(source) and depth > 0:
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
        i += 1
    return source[start:i]


class PatchSlice3SearchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.sqlite"
        self.conn = rebuild_database(self.db, SEED)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_f07_typeahead_includes_places_and_topics(self) -> None:
        group_keys = [k for k, _ in TYPEAHEAD_GROUPS]
        self.assertIn("place", group_keys)
        self.assertIn("topic", group_keys)

        for query, expected_kind, expected_title in (
            ("Hotel Alamac", "place", "Hotel Alamac (New York)"),
            ("Budapest", "place", "Budapest"),
            ("FIDE", "topic", "FIDE"),
        ):
            results = search(self.conn, query)
            groups = group_typeahead(results)
            matching_group = next((g for g in groups if g["kind"] == expected_kind), None)
            self.assertIsNotNone(matching_group, f"{query!r} missing {expected_kind} group: {[g['kind'] for g in groups]}")
            titles = [r["title"] for r in matching_group["results"]]
            self.assertTrue(
                any(expected_title.split(" (")[0] in t for t in titles),
                f"{query!r} missing {expected_title!r} in {titles}",
            )

    def test_f08_search_indexes_sources_press_achievements_and_media(self) -> None:
        # entries table remains clean (1265 entities only)
        self.assertEqual(len(list_entries(self.conn)), 1343)

        pgn_hits = search(self.conn, "PGN Mentor")
        self.assertTrue(
            any(h["kind"] == "source" and "GM-01" in h["title"] for h in pgn_hits),
            f"Expected GM-01 source hit for 'PGN Mentor': {[(h['kind'], h['title']) for h in pgn_hits[:10]]}",
        )

        eakins_hits = search(self.conn, "Eakins")
        self.assertTrue(
            any(h["kind"] == "media" and "Chess Players" in h["title"] for h in eakins_hits),
            f"Expected Eakins plate media hit: {[(h['kind'], h['title']) for h in eakins_hits[:10]]}",
        )

        lame_duck = search(self.conn, "Castle's Lame Duck")
        self.assertTrue(
            any(h["kind"] == "media" and "Castle's Lame Duck" in h["title"] for h in lame_duck),
            f"Expected AUD-01 media hit: {[(h['kind'], h['title']) for h in lame_duck[:10]]}",
        )

        winter_hits = search(self.conn, "Edward Winter")
        self.assertTrue(
            any(h["kind"] == "source" and "CH-03" in h["title"] for h in winter_hits),
            f"Expected CH-03 source hit for 'Edward Winter': {[(h['kind'], h['title']) for h in winter_hits[:10]]}",
        )

    def test_f08_punctuation_and_symbol_queries_are_safe_and_quiet(self) -> None:
        self.assertEqual(search(self.conn, "C++"), [])
        self.assertEqual(search(self.conn, "C#"), [])
        self.assertEqual(search(self.conn, "+++"), [])
        self.assertEqual(search(self.conn, "???"), [])
        self.assertEqual(search(self.conn, "***"), [])
        self.assertEqual(search(self.conn, '"""'), [])
        # Must not throw sqlite3.OperationalError on FTS operator chars
        for q in ("OR", "AND", "NOT", "a:b", "foo*", "-bar", "(test)"):
            self.assertIsInstance(search(self.conn, q), list)


class PatchSlice3BibliographyAndN02bTests(unittest.TestCase):
    def test_f04_bibliography_filter_sort_and_status_badges(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        fns = "\n".join(
            _extract_js_function(js, name)
            for name in ("foldForFilter", "sourcePrefixOf", "sourceIsPending", "formatSourceStatusBadge", "filterAndSortBibliography")
        )
        sample = [
            {"id": "CH-03", "title": "New York, 1924", "creator": "Winter, Edward", "date": "1924", "status": "verified inspected"},
            {"id": "CH-01", "title": "Book of NY 1924", "creator": "Alekhine, Alexander", "date": "1925", "status": "lead pending inspection"},
            {"id": "GM-01", "title": "PGN Mentor Archive", "creator": "PGN Mentor", "date": "2026", "status": "verified"},
            {"id": "IM-02", "title": "Judit Polgár 2013", "creator": "Jahr, Przemysław", "date": "2013", "status": "verified inspected downloaded"},
        ]
        script = (
            fns
            + "\nconst rows = "
            + json.dumps(sample)
            + ";\nconsole.log(JSON.stringify({"
            + "byKind: filterAndSortBibliography(rows, { kind: 'CH' }).map(r => r.id),"
            + "pending: filterAndSortBibliography(rows, { status: 'pending' }).map(r => r.id),"
            + "verified: filterAndSortBibliography(rows, { status: 'verified' }).map(r => r.id),"
            + "accent: filterAndSortBibliography(rows, { query: 'Polgar' }).map(r => r.id),"
            + "sortYear: filterAndSortBibliography(rows, { sort: 'year' }).map(r => r.id),"
            + "sortAuthor: filterAndSortBibliography(rows, { sort: 'author' }).map(r => r.id),"
            + "sortTitle: filterAndSortBibliography(rows, { sort: 'title' }).map(r => r.id),"
            + "badgePending: formatSourceStatusBadge('lead pending inspection'),"
            + "badgeVerified: formatSourceStatusBadge('verified inspected')"
            + "}));"
        )
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        self.assertEqual(out["byKind"], ["CH-01", "CH-03"])
        self.assertEqual(out["pending"], ["CH-01"])
        self.assertEqual(out["verified"], ["CH-03", "GM-01", "IM-02"])
        self.assertEqual(out["accent"], ["IM-02"])
        self.assertEqual(out["sortYear"], ["CH-03", "CH-01", "IM-02", "GM-01"])
        self.assertEqual(out["sortAuthor"], ["CH-01", "IM-02", "GM-01", "CH-03"])
        self.assertEqual(out["sortTitle"], ["CH-01", "IM-02", "CH-03", "GM-01"])
        self.assertIn("UNVERIFIED / PENDING", out["badgePending"])
        self.assertIn("Verified", out["badgeVerified"])

    def test_f04_source_and_search_renderers_escape_html_and_include_controls(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        bib_fn = _extract_js_function(js, "renderBibliography")
        for needle in (
            'data-testid="bib-search"',
            'data-testid="bib-filter-kind"',
            'data-testid="bib-filter-status"',
            'data-testid="bib-sort"',
            'data-testid="bib-count"',
            "formatSourceStatusBadge(row.status)",
        ):
            self.assertIn(needle, bib_fn)

        src_fn = _extract_js_function(js, "renderSource")
        for needle in (
            "escapeHtml(source.title || source.id)",
            "escapeHtml(source.id)",
            "escapeHtml(source.creator",
            "escapeHtml(source.archive",
            "escapeHtml(source.date",
            "escapeHtml(rightsCode",
            "escapeHtml(source.notes)",
            'data-testid="source-reverse-links"',
            'data-testid="copy-citation-btn"',
            'data-testid="copy-citation-status"',
            "Citation copied.",
            "Copy unavailable — select text above.",
            "accessDate ? ",
            "locator ? ",
            "escapeHtml(routeForSlug(slug))",
        ):
            self.assertIn(needle, src_fn)

        search_fn = _extract_js_function(js, "renderSearch")
        self.assertIn('data-go="${escapeHtml(hit.route)}"', search_fn)
        self.assertIn("escapeHtml(kindLabel(hit.kind))", search_fn)

    def test_n02b_brown_tj_jr_ed_stays_intact(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        fn_extract = _extract_js_function(js, "extractCitationAuthor")
        case = "Brown, T. J., Jr. (ed.). Tournament Book. 1988."
        script = fn_extract + f"\nconsole.log(JSON.stringify(extractCitationAuthor({json.dumps(case)})));"
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        self.assertEqual(out, "Brown, T. J., Jr. (ed.)")


if __name__ == "__main__":
    unittest.main()
