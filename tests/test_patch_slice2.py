"""Targeted regression tests for Patch Slice 2 (F-03, F-06, Atlas breaks, N-01..N-04)."""

from __future__ import annotations

import json
import re
import subprocess
import unittest
from pathlib import Path

from chessopedia.compile_stage1 import _strip_emphasis
from chessopedia.pgn_collection import strip_movetext

ROOT = Path(__file__).resolve().parent.parent
APP_JS = ROOT / "web" / "js" / "app.js"
APP_CSS = ROOT / "web" / "css" / "app.css"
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


class PatchSlice2Tests(unittest.TestCase):
    def test_f03_lightbox_removes_cramped_height_caps_and_wires_zoom_pan_a11y(self) -> None:
        css = APP_CSS.read_text(encoding="utf-8")
        self.assertNotIn("max-height: 10.5rem;", css)
        self.assertNotIn("max-height: 18rem;", css)
        self.assertIn(".lightbox-viewport", css)
        self.assertIn(".lightbox-viewport.is-zoomed", css)
        self.assertIn(".lightbox-viewport.is-dragging", css)

        js = APP_JS.read_text(encoding="utf-8")
        for needle in (
            "function setLightboxBackgroundInert(inert)",
            "function applyLightboxTransform()",
            "function setLightboxZoom(nextZoom)",
            "function panLightboxBy(dx, dy)",
            "function bindLightboxInteractions(card)",
            'data-lightbox-zoom="in"',
            'data-lightbox-zoom="out"',
            'data-lightbox-zoom="reset"',
            'data-testid="lightbox-zoom-level"',
            "setLightboxBackgroundInert(true);",
            "setLightboxBackgroundInert(false);",
            "viewport.addEventListener(",
            '"wheel"',
            '"pointerdown"',
            '"pointermove"',
            "setLightboxZoom(state.lightbox.zoom + 0.25);",
            "panLightboxBy(48, 0);",
            "if (!items.includes(active))",
        ):
            self.assertIn(needle, js, f"Missing lightbox behavior: {needle}")

    def test_f06_shortcuts_guarded_and_help_and_more_menu_accessible(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        for needle in (
            "function shortcutHelpFocusable()",
            "function setShortcutHelpBackgroundInert(inert)",
            "function openShortcutHelp(trigger)",
            "function closeShortcutHelp(restoreFocus = true)",
            "function trapShortcutHelpFocus(event)",
            "function moreMenuItems()",
            "function openMoreMenu(focusPosition = null)",
            "function closeMoreMenu(restoreFocus = false)",
            'if (event.key === "?" && !typing && !event.metaKey && !event.ctrlKey && !event.altKey)',
            '(event.key === "/" && !typing && !event.metaKey && !event.ctrlKey && !event.altKey)',
            '$("#btn-more").addEventListener("keydown"',
            '$("#more-menu").addEventListener("keydown"',
            'event.key === "Home"',
            'event.key === "End"',
            "closeMoreMenu(true);",
            "closeShortcutHelp(true);",
        ):
            self.assertIn(needle, js, f"Missing F-06 keyboard handling: {needle}")

        # Verify typing guard runs BEFORE '?' and '/' handlers
        idx_typing = js.index("const typing = Boolean(")
        idx_q = js.index('if (event.key === "?" && !typing')
        idx_slash = js.index('(event.key === "/" && !typing')
        self.assertLess(idx_typing, idx_q)
        self.assertLess(idx_typing, idx_slash)

    def test_atlas_budapest_subheading_paragraph_breaks(self) -> None:
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        bp = next(entry for entry in entities if entry["id"] == "place.budapest")
        blocks = bp["body"].split("\n\n")
        self.assertIn("Historical Formation", blocks)
        self.assertIn("Chess Heritage in Chessopedia", blocks)
        self.assertGreaterEqual(len(blocks), 5)
        for ch in ("#", "**", "[[", "]]", "`", "*"):
            self.assertNotIn(ch, bp["body"])

        js = APP_JS.read_text(encoding="utf-8")
        atlas_fn = _extract_js_function(js, "renderAtlas")
        self.assertIn("preserveParagraphs: true", atlas_fn)
        self.assertIn('class="place-subheading"', atlas_fn)
        self.assertIn("escapeHtml(cleanPlainProse(place.body", atlas_fn)

        clean_fn = _extract_js_function(js, "cleanPlainProse")
        script = (
            "function titleForSlug(s){return s.replace(/-/g,' ');}\n"
            + clean_fn
            + "\nconsole.log(JSON.stringify(cleanPlainProse('Intro.\\n\\n## Historical Formation\\n\\nBody text.', { preserveParagraphs: true })));"
        )
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        self.assertEqual(out.split("\n\n"), ["Intro.", "Historical Formation", "Body text."])

    def test_n01_nested_emphasis_stripped_cleanly(self) -> None:
        self.assertEqual(_strip_emphasis("**outer *inner* outer**"), "outer inner outer")
        self.assertEqual(_strip_emphasis("**a *b `c`* d**"), "a b c d")

        js = APP_JS.read_text(encoding="utf-8")
        clean_fn = _extract_js_function(js, "cleanPlainProse")
        script = (
            "function titleForSlug(s){return s;}\n"
            + clean_fn
            + "\nconsole.log(JSON.stringify([cleanPlainProse('**outer *inner* outer**'), cleanPlainProse('**a *b `c`* d**')]));"
        )
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        self.assertEqual(out, ["outer inner outer", "a b c d"])

    def test_n02_extract_citation_author_stops_after_jr_and_initials(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        fn_extract = _extract_js_function(js, "extractCitationAuthor")
        cases = [
            "Smith, John Jr. Title of Book. 2020.",
            "Smith, John R., Jr. Chess History. 2021.",
            "White, Raymond A. Title of Essay. 2024.",
            "White, Raymond A. (Library of Congress Music Division). “Rhapsody in Blue” at 100. February 9, 2024.",
            "Smith, J. R. Collected Games. 1995.",
            "Helms, Hermann (ed.). American Chess Bulletin, Jan–Mar 1924. 1924.",
            "U.S. Department of State, Office of the Historian. The Collapse of the Soviet Union. Archived.",
        ]
        script = (
            fn_extract
            + "\nconsole.log(JSON.stringify("
            + json.dumps(cases)
            + ".map(c => extractCitationAuthor(c))));"
        )
        res = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(res.stdout.strip())
        self.assertEqual(
            out,
            [
                "Smith, John Jr.",
                "Smith, John R., Jr.",
                "White, Raymond A.",
                "White, Raymond A. (Library of Congress Music Division)",
                "Smith, J. R.",
                "Helms, Hermann (ed.)",
                "U.S. Department of State, Office of the Historian",
            ],
        )

    def test_n03_strip_movetext_tracks_braces_inside_variations(self) -> None:
        cleaned = strip_movetext("1. e4 (1... c5 {watch ) here} 2. Nf3) e5 2. Nf3 (2. Bc4 {nested { ) } end} Nc6) Nc6 1-0")
        self.assertEqual(cleaned["tokens"], ["e4", "e5", "Nf3", "Nc6"])
        self.assertEqual(cleaned["result"], "1-0")
        joined = " ".join(cleaned["tokens"])
        for leaked in ("here}", "watch", "end}", "nested", "c5", "Bc4"):
            self.assertNotIn(leaked, joined)

    def test_n04_no_duplicate_import_dialog_branch_in_escape(self) -> None:
        js = APP_JS.read_text(encoding="utf-8")
        # Extract only the Escape handler block inside the document keydown listener
        esc_match = re.search(r'if \(event\.key === "Escape"\) \{(.*?)\n      return;\n    \}', js, re.DOTALL)
        # First match is inside restoreConfirm; find the standalone top-level Escape block after lightbox
        after_lb = js[js.index("if (state.lightbox.open) {"):]
        top_esc = re.search(r'\n    if \(event\.key === "Escape"\) \{(.*?)\n    \}', after_lb, re.DOTALL)
        self.assertIsNotNone(top_esc)
        self.assertNotIn("state.importDialog", top_esc.group(1))
        # Confirm unreachable duplicate closeImportDialog(true); no longer appears inside Escape
        self.assertEqual(js.count("closeImportDialog(true);"), 1)


if __name__ == "__main__":
    unittest.main()
