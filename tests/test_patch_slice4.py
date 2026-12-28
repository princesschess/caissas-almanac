"""Targeted regression tests for Patch Slice 4 (N-05, N-06, N-02c)."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from chessopedia.db import rebuild_database, search

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
SEED = CONTENT / "entities.json"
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


class PatchSlice4Tests(unittest.TestCase):
    def test_n05_all_98_bibliography_linked_entities_resolve_to_valid_routes(self) -> None:
        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        self.assertEqual(len(bib), 625)
        entities_list = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        articles_data = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        games_list = json.loads((CONTENT / "games.json").read_text(encoding="utf-8"))["games"]
        books_list = json.loads((CONTENT / "books.json").read_text(encoding="utf-8"))["books"]
        notes_list = json.loads((CONTENT / "world_notes.json").read_text(encoding="utf-8"))["notes"]

        valid_article_slugs = {a["slug"] for a in articles_data["articles"]} | {s["slug"] for s in articles_data["stubs"]}
        valid_game_slugs = {g.get("slug") or g["route"].rsplit("/", 1)[-1] for g in games_list}
        valid_entity_routes = {e["route"] for e in entities_list if e.get("route")}

        content_mock = {
            "entities": {e["id"]: e for e in entities_list},
            "games": {g["id"]: g for g in games_list},
            "books": books_list,
            "world_notes": {n["id"]: n for n in notes_list},
        }
        articles_mock = {a["slug"]: a for a in articles_data["articles"]}
        stubs_mock = {s["slug"]: s for s in articles_data["stubs"]}

        all_links = sorted({(s["id"], slug) for s in bib for slug in (s.get("linked_entities") or [])})
        js = APP_JS.read_text(encoding="utf-8")
        route_fn = _extract_js_function(js, "routeForSlug")
        title_fn = _extract_js_function(js, "titleForSlug")
        script = (
            f"const CONTENT = {json.dumps(content_mock)};\n"
            f"const ARTICLES = {json.dumps(articles_mock)};\n"
            f"const STUBS = {json.dumps(stubs_mock)};\n"
            + route_fn
            + "\n"
            + title_fn
            + f"\nconst pairs = {json.dumps(all_links)};\n"
            + "console.log(JSON.stringify(pairs.map(([src, slug]) => ({src, slug, route: routeForSlug(slug), title: titleForSlug(slug)}))));"
        )
        res = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        resolved = json.loads(res.stdout.strip())

        mw_checked = 0
        for row in resolved:
            route = row["route"]
            slug = row["slug"]
            if slug.startswith("mw-"):
                mw_checked += 1
                self.assertEqual(route, "#/timeline", f"{row['src']} -> {slug} routed to {route}")
                self.assertNotIn("mw-", row["title"].lower(), f"{row['src']} -> {slug} kept raw slug title {row['title']!r}")
            elif route.startswith("#/article/"):
                target = route.split("#/article/", 1)[1]
                self.assertIn(target, valid_article_slugs, f"Dead article route from {row['src']}: {slug} -> {route}")
            elif route.startswith("#/game/"):
                target = route.split("#/game/", 1)[1]
                self.assertIn(target, valid_game_slugs, f"Dead game route from {row['src']}: {slug} -> {route}")
            elif route in {"#/library", "#/timeline"}:
                pass
            else:
                self.assertIn(route, valid_entity_routes, f"Unrecognized route from {row['src']}: {slug} -> {route}")
        self.assertGreaterEqual(mw_checked, 11)

    def test_n06_quote_and_ratio_queries_do_not_return_prefix_noise(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        conn = rebuild_database(Path(tmp.name) / "test.sqlite", SEED)
        try:
            self.assertEqual(search(conn, 'a"b'), [])
            ratio_hits = search(conn, "1/2-1/2")
            self.assertLess(len(ratio_hits), 5, f"Too many noisy hits for 1/2-1/2: {len(ratio_hits)}")
            self.assertEqual(search(conn, "C++"), [])
            self.assertTrue(any(h["title"] == "Judit Polgár" for h in search(conn, "Polgár")))
            self.assertTrue(any(h["title"] == "Réti Opening" for h in search(conn, "Réti")))
            self.assertTrue(any("Hotel Alamac" in h["title"] for h in search(conn, "Hotel Alamac")))
            self.assertTrue(any("GM-01" in h["title"] for h in search(conn, "PGN Mentor")))
            self.assertTrue(any("Chess Players" in h["title"] for h in search(conn, "Eakins")))
        finally:
            conn.close()
            tmp.cleanup()

    def test_n02c_commaless_jr_and_sr_stay_intact(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        fn_extract = _extract_js_function(js, "extractCitationAuthor")
        cases = [
            "Brown, T. J. Jr. Book Title. 1988.",
            "Brown, T. J. Sr. Book Title. 1955.",
            "Brown, T. J., Jr. (ed.). Tournament Book. 1988.",
            "Alekhine, Alexander (annotations); Helms, Hermann (ed.). The Book of NY 1924. 1925.",
            "Helms, Hermann (ed.). American Chess Bulletin. 1924.",
            "U.S. Department of State, Office of the Historian. The Collapse of the Soviet Union.",
            "White, Raymond A. (Library of Congress Music Division). “Rhapsody in Blue” at 100. 2024.",
        ]
        script = fn_extract + f"\nconsole.log(JSON.stringify({json.dumps(cases)}.map(c => extractCitationAuthor(c))));"
        res = subprocess.run(["node", "-"], input=script, capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        self.assertEqual(
            out,
            [
                "Brown, T. J. Jr.",
                "Brown, T. J. Sr.",
                "Brown, T. J., Jr. (ed.)",
                "Alekhine, Alexander (annotations); Helms, Hermann (ed.)",
                "Helms, Hermann (ed.)",
                "U.S. Department of State, Office of the Historian",
                "White, Raymond A. (Library of Congress Music Division)",
            ],
        )


if __name__ == "__main__":
    unittest.main()
