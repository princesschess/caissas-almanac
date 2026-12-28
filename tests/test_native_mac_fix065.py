"""Regression checks for TEST 0.6.7-events-gold: T2-01 Option/Alt preventDefault+code, T2-02 typeahead close on Esc/route, T2-03 All eras bottom year ticks."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "web" / "js" / "app.js"


class NativeMacFix065Tests(unittest.TestCase):
    def test_t2_01_option_alt_shortcuts_use_code_and_prevent_default(self):
        src = JS.read_text(encoding="utf-8")
        self.assertIn('const code = event.code || "";', src)
        self.assertIn('code === "KeyH"', src)
        self.assertIn('code === "Digit1"', src)
        self.assertIn('code === "Digit5"', src)
        self.assertIn("if (handled) event.preventDefault();", src)
        self.assertIn("blurIfInput()", src)

    def test_t2_02_typeahead_closes_on_escape_render_and_hashchange(self):
        src = JS.read_text(encoding="utf-8")
        self.assertIn("if (state.typeahead.open || (boxEl && !boxEl.hidden))", src)
        self.assertIn("clearTimeout(state.typeahead.timer);", src)
        self.assertIn("updateChrome();\n    closeTypeahead();\n    unbindArticleChrome();", src)
        self.assertIn('window.addEventListener("hashchange", () => {\n    closeTypeahead();', src)

    def test_t2_03_all_eras_axis_uses_bottom_year_row(self):
        src = JS.read_text(encoding="utf-8")
        self.assertIn('<div class="track is-all-eras-axis"', src)
        all_eras_block = src.split('class="track is-all-eras-axis"', 1)[1].split("</div></div>", 1)[0]
        self.assertIn("year-row year-row-bottom is-origins-years", all_eras_block)
        self.assertNotIn('<div class="year-row is-origins-years">', all_eras_block)


if __name__ == "__main__":
    unittest.main()
