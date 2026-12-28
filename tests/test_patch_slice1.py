"""Targeted regression tests for Patch Slice 1 (LB-01..03, F-01, Stage 2 safety)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from chessopedia.pgn_collection import (
    canonical_clean_pgn,
    parse_tag_pair,
    strip_movetext,
)

ROOT = Path(__file__).resolve().parent.parent
APP_JS = ROOT / "web" / "js" / "app.js"
APP_CSS = ROOT / "web" / "css" / "app.css"
TOKENS_CSS = ROOT / "web" / "css" / "tokens.css"
CONTENT = ROOT / "data" / "content"


def _extract_js_function(source: str, name: str) -> str:
    match = re.search(rf"\n  function {re.escape(name)}\(", source)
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


def _relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[idx : idx + 2], 16) / 255.0 for idx in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = _relative_luminance(fg_hex)
    l2 = _relative_luminance(bg_hex)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


class PatchSlice1ContentAndUiTests(unittest.TestCase):
    def test_lb01_atlas_place_data_has_no_raw_markdown(self) -> None:
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        places = [entry for entry in entities if entry.get("kind") == "place"]
        self.assertGreaterEqual(len(places), 3)
        for place in places:
            for field in ("summary", "body"):
                text = place.get(field) or ""
                for forbidden in ("#", "**", "[[", "]]", "`"):
                    self.assertNotIn(
                        forbidden,
                        text,
                        f"{place['id']} {field} leaked {forbidden!r}: {text[:120]!r}",
                    )
        budapest = next(entry for entry in places if entry["id"] == "place.budapest")
        self.assertIn("Judit Polgár", budapest["summary"])
        self.assertIn("Buda, Pest, and Óbuda", budapest["body"])

    def test_lb01_render_atlas_cleans_and_escapes_html(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        atlas_fn = _extract_js_function(js, "renderAtlas")
        self.assertIn("escapeHtml(cleanPlainProse(place.summary", atlas_fn)
        self.assertIn("escapeHtml(cleanPlainProse(place.body", atlas_fn)

        clean_fn = _extract_js_function(js, "cleanPlainProse")
        script = (
            "function titleForSlug(s){return ({'susan-polgar':'Susan Polgár'})[s]||s.replace(/-/g,' ');}\n"
            + clean_fn
            + "\nconst sample = '# Budapest\\n**Budapest** with [[susan-polgar]] and `UNVERIFIED` [WH-12] <img src=x>';"
            + "\nconsole.log(JSON.stringify(cleanPlainProse(sample)));"
        )
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        for forbidden in ("#", "**", "[[", "]]", "`", "[WH-12]"):
            self.assertNotIn(forbidden, out)
        self.assertIn("Susan Polgár", out)
        self.assertIn("UNVERIFIED", out)

    def test_lb02_citation_meta_preserves_abbreviations_and_initials(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        fn_extract = _extract_js_function(js, "extractCitationAuthor")
        fn_meta = _extract_js_function(js, "citationMeta")
        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        targets = [row for row in bib if row["id"] in {"CH-01", "CH-02", "BK-02", "WH-08", "WH-14"}]
        self.assertEqual(len(targets), 5)

        script = (
            fn_extract
            + "\n"
            + fn_meta
            + "\nconst rows = "
            + json.dumps(targets)
            + ";\nconsole.log(JSON.stringify(rows.map(r => ({id: r.id, withSource: citationMeta(r.citation, r).author, fallback: citationMeta(r.citation).author}))));"
        )
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        results = {row["id"]: row for row in json.loads(res.stdout.strip())}

        for sid in ("CH-01", "BK-02"):
            self.assertIn("(ed.)", results[sid]["withSource"])
            self.assertIn("(ed.)", results[sid]["fallback"])
        self.assertEqual(results["CH-02"]["withSource"], "Helms, Hermann (ed.)")
        self.assertEqual(results["CH-02"]["fallback"], "Helms, Hermann (ed.)")
        self.assertTrue(results["WH-08"]["withSource"].startswith("U.S. Department of State"))
        self.assertTrue(results["WH-08"]["fallback"].startswith("U.S. Department of State"))
        self.assertTrue(results["WH-14"]["withSource"].startswith("White, Raymond A."))
        self.assertTrue(results["WH-14"]["fallback"].startswith("White, Raymond A."))

        lib_fn = _extract_js_function(js, "renderLibrary")
        self.assertIn("citationMeta(source.citation, source)", lib_fn)
        self.assertIn("book.first_year", lib_fn)

    def test_lb03_all_full_article_decks_are_clean_and_balanced(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        self.assertEqual(len(articles), 161)
        for article in articles:
            deck = article.get("deck") or ""
            slug = article["slug"]
            self.assertTrue(deck, f"{slug}: empty deck")
            self.assertFalse(deck.endswith("…"), f"{slug}: clipped deck: {deck!r}")
            self.assertEqual(deck.count("**") % 2, 0, f"{slug}: unbalanced ** in deck")
            self.assertEqual(deck.replace("**", "").count("*") % 2, 0, f"{slug}: unbalanced * in deck")
            self.assertEqual(deck.count("("), deck.count(")"), f"{slug}: unbalanced () in deck")
            self.assertRegex(deck, r'[.!?]["”’\)*]*$', f"{slug}: deck does not end cleanly: {deck!r}")
            self.assertNotIn("(New York) (New York)", deck)
            self.assertNotIn("International Chess Tournament International Chess Tournament", deck)

    def test_f01_selected_timeline_marker_meets_wcag_aa(self) -> None:
        tokens_text = TOKENS_CSS.read_text(encoding="utf-8")
        tokens = dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})\s*;", tokens_text))
        css = APP_CSS.read_text(encoding="utf-8")
        track_match = re.search(r"\.track\s*\{[^}]*background:\s*var\((--[a-z0-9-]+)\)", css)
        sel_match = re.search(r"\.marker\.is-selected\s*\{[^}]*color:\s*var\((--[a-z0-9-]+)\)", css)
        self.assertIsNotNone(track_match)
        self.assertIsNotNone(sel_match)
        bg = tokens[track_match.group(1)]
        fg = tokens[sel_match.group(1)]
        ratio = _contrast_ratio(fg, bg)
        self.assertGreaterEqual(ratio, 4.5, f"contrast {ratio:.2f}:1 ({fg} on {bg}) fails WCAG AA")

    def test_import_dialog_focus_trap_and_inert_wired(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        for needle in (
            "function importDialogFocusable()",
            "function setImportBackgroundInert(inert)",
            "function trapImportDialogFocus(event)",
            "setImportBackgroundInert(true);",
            "setImportBackgroundInert(false);",
            "trapImportDialogFocus(event);",
            "#pgn-import-dialog",
            "trigger.focus()",
        ):
            self.assertIn(needle, js)


class PatchSlice1Stage2SafetyTests(unittest.TestCase):
    def test_strip_movetext_handles_nested_brace_comments(self) -> None:
        cleaned = strip_movetext("1. e4 {outer {inner} leaked_word} e5 {second} 2. Nf3 Nc6 1-0")
        self.assertEqual(cleaned["tokens"], ["e4", "e5", "Nf3", "Nc6"])
        self.assertEqual(cleaned["result"], "1-0")
        self.assertEqual(cleaned["stripped_comment_count"], 2)
        self.assertNotIn("leaked_word", " ".join(cleaned["tokens"]))

    def test_canonical_clean_pgn_escapes_quotes_and_backslashes(self) -> None:
        kept = {
            "Event": 'Club "Spring" Open',
            "Site": r"C:\Chess\Hall",
            "Date": "1990.01.01",
            "Round": "1",
            "White": 'A "B" White',
            "Black": "Black",
            "Result": "1-0",
        }
        rendered = canonical_clean_pgn(kept, ["e4", "e5"], "1-0")
        header_lines = rendered.split("\n\n", 1)[0].splitlines()
        parsed = {}
        for line in header_lines:
            pair = parse_tag_pair(line)
            self.assertIsNotNone(pair, f"Tag line failed to round-trip: {line!r}")
            parsed[pair[0]] = pair[1]
        self.assertEqual(parsed, kept)

    def test_pgn_import_cancel_enforces_loopback_ok(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        old_env = os.environ.get("CHESSOPEDIA_DATA_DIR")
        os.environ["CHESSOPEDIA_DATA_DIR"] = tmp.name
        from chessopedia.server import serve

        httpd = serve("127.0.0.1", 0)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            body = json.dumps({"preview_id": "nonexistent"}).encode("utf-8")

            # Foreign Origin rejected with 403
            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request(
                "POST",
                "/api/pgn-import/cancel",
                body=body,
                headers={"Content-Type": "application/json", "Origin": "http://evil.example"},
            )
            resp = conn.getresponse()
            resp.read()
            conn.close()
            self.assertEqual(resp.status, 403)

            # Foreign Host rejected with 403
            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request(
                "POST",
                "/api/pgn-import/cancel",
                body=body,
                headers={"Content-Type": "application/json", "Host": "evil.example"},
            )
            resp = conn.getresponse()
            resp.read()
            conn.close()
            self.assertEqual(resp.status, 403)

            # Valid loopback request succeeds with 200
            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request(
                "POST",
                "/api/pgn-import/cancel",
                body=body,
                headers={"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"},
            )
            resp = conn.getresponse()
            data = json.loads(resp.read())
            conn.close()
            self.assertEqual(resp.status, 200)
            self.assertTrue(data["ok"])
        finally:
            httpd.shutdown()
            httpd.server_close()
            if old_env is None:
                os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
            else:
                os.environ["CHESSOPEDIA_DATA_DIR"] = old_env
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
