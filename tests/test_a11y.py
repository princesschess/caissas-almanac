import re
import threading
import unittest
from pathlib import Path

try:
    from playwright_support import HAS_PLAYWRIGHT, sync_playwright
except ImportError:
    from tests.playwright_support import HAS_PLAYWRIGHT, sync_playwright

from chessopedia.server import serve

ROOT = Path(__file__).resolve().parent.parent
TOKENS = (ROOT / "web" / "css" / "tokens.css").read_text(encoding="utf-8")
APP_CSS = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")


def token(name: str) -> str:
    match = re.search(rf"{re.escape(name)}:\s*(#[0-9a-fA-F]{{6}})", TOKENS)
    if not match:
        raise AssertionError(f"missing color token {name}")
    return match.group(1)


def _channel(value: int) -> float:
    scaled = value / 255
    return scaled / 12.92 if scaled <= 0.04045 else ((scaled + 0.055) / 1.055) ** 2.4


def contrast(foreground: str, background: str) -> float:
    def luminance(color: str) -> float:
        raw = color.lstrip("#")
        red, green, blue = int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
        return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)

    lighter, darker = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


class ContrastTokenTests(unittest.TestCase):
    def test_wcag_aa_token_pairs(self) -> None:
        navy = token("--navy")
        paper = token("--paper")
        pairs = [
            (token("--bronze-label"), navy, 4.5, "bronze labels on navy"),
            (token("--bronze"), navy, 4.5, "bronze on navy"),
            (token("--badge"), paper, 4.5, "unverified badge on paper"),
            (token("--cite"), paper, 4.5, "citation links on paper"),
            (token("--cream-text"), navy, 4.5, "cream text on navy"),
            (token("--focus"), navy, 3.0, "focus gold on navy"),
        ]
        for foreground, background, minimum, label in pairs:
            ratio = contrast(foreground, background)
            self.assertGreaterEqual(ratio, minimum, f"{label}: {ratio:.2f}")

    def test_focus_visible_rules_cover_archive_controls(self) -> None:
        self.assertIn(":focus-visible", APP_CSS)
        for selector in (
            ".tb-btn:focus-visible",
            ".move-btn:focus-visible",
            ".game-switcher input:focus-visible",
            ".game-switcher select:focus-visible",
            ".board-resize-handle:focus-visible",
        ):
            self.assertIn(selector, APP_CSS)


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright not installed")
class ArchiveAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.httpd = serve("127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}/"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-gpu"],
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.playwright.stop()
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self) -> None:
        self.context = self.browser.new_context(viewport={"width": 1440, "height": 900})
        self.page = self.context.new_page()
        self.page.goto(self.base, wait_until="networkidle")

    def tearDown(self) -> None:
        self.context.close()

    def test_toolbar_aria_current_and_text_size_pressed(self) -> None:
        self.page.wait_for_selector("[data-view=home]")
        self.assertEqual(self.page.locator("#btn-home").get_attribute("aria-current"), "page")
        self.assertIsNone(self.page.locator("#btn-games").get_attribute("aria-current"))
        self.assertEqual(self.page.locator("#btn-text-normal").get_attribute("aria-pressed"), "true")
        self.assertEqual(self.page.locator("#btn-text-large").get_attribute("aria-pressed"), "false")
        self.page.click("#btn-games")
        self.page.wait_for_selector("[data-view=games]")
        self.assertEqual(self.page.locator("#btn-games").get_attribute("aria-current"), "page")
        self.assertIsNone(self.page.locator("#btn-home").get_attribute("aria-current"))
        self.page.click("#btn-text-large")
        self.assertEqual(self.page.locator("#btn-text-large").get_attribute("aria-pressed"), "true")
        self.assertEqual(self.page.locator("#btn-text-normal").get_attribute("aria-pressed"), "false")

    def test_game_archive_single_ply_transport_live_region_and_switcher(self) -> None:
        self.page.goto(self.base + "#/game/reti-capablanca-ny1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game]")
        self.page.click("[data-testid=board-size-m]")
        self.page.wait_for_timeout(120)
        self.assertEqual(self.page.locator("[data-testid=game-status-line]").count(), 1)
        self.assertEqual(self.page.locator("[data-testid=game-status-line-bottom]").count(), 0)
        self.assertEqual(self.page.locator("[data-testid=game-transport] .tb-btn").count(), 6)
        for testid, label in (
            ("btn-first", "Go to start"),
            ("btn-prev", "Previous move"),
            ("btn-play", "Play"),
            ("btn-next", "Next move"),
            ("btn-last", "Go to end"),
            ("btn-flip", "Flip board"),
        ):
            button = self.page.locator(f"[data-testid={testid}]")
            self.assertTrue(button.is_visible(), testid)
            self.assertEqual(button.get_attribute("aria-label"), label)
        announcer = self.page.locator("[data-testid=move-announcer]")
        self.assertEqual(announcer.get_attribute("aria-live"), "polite")
        self.assertEqual(announcer.inner_text(), "Starting position")
        self.assertTrue(self.page.locator("[data-testid=game-switcher]").is_visible())
        self.assertEqual(self.page.locator("[data-testid=game-switch-select] option").count(), 6)
        self.page.click("[data-testid=btn-next]")
        self.assertIn("Ply 1", self.page.locator("[data-testid=move-announcer]").inner_text())
        self.assertEqual(
            self.page.locator("[data-testid=captured-white]").get_attribute("aria-label"),
            "White has captured no pieces",
        )

        layout = self.page.evaluate(
            """() => {
              const banner = document.querySelector('[data-testid=game-mockup-banner]').getBoundingClientRect();
              const toolbar = document.querySelector('.toolbar').getBoundingClientRect();
              const status = document.querySelector('.status-bar').getBoundingClientRect();
              const bottom = document.querySelector('[data-testid=player-bar-bottom]').getBoundingClientRect();
              const controls = document.querySelector('[data-testid=game-transport]').getBoundingClientRect();
              const board = document.querySelector('.board-frame').getBoundingClientRect();
              const sheet = document.querySelector('.scoresheet-wrap').getBoundingClientRect();
              return {
                bannerClear: banner.top >= toolbar.bottom - 1,
                bottomClear: bottom.bottom <= status.top + 1 && bottom.top >= toolbar.bottom,
                bottomVisible: bottom.height > 16 && bottom.bottom <= status.top + 1,
                controlsClear: controls.bottom <= status.top + 1 && controls.top >= toolbar.bottom,
                sheetMatch: Math.abs(sheet.height - board.height) <= 8,
              };
            }"""
        )
        self.assertTrue(layout["bannerClear"], layout)
        self.assertTrue(layout["bottomClear"], layout)
        self.assertTrue(layout["bottomVisible"], layout)
        self.assertTrue(layout["controlsClear"], layout)
        self.assertTrue(layout["sheetMatch"], layout)

        self.page.goto(self.base + "#/game/polgar-kasparov-moscow2002", wait_until="networkidle")
        self.page.wait_for_selector("[data-game='polgar-kasparov-moscow2002']")
        self.page.click("[data-testid=board-size-m]")
        self.page.wait_for_timeout(160)
        kasparov = self.page.evaluate(
            """() => {
              const status = document.querySelector('.status-bar').getBoundingClientRect();
              const bottom = document.querySelector('[data-testid=player-bar-bottom]').getBoundingClientRect();
              const controls = document.querySelector('[data-testid=game-transport]').getBoundingClientRect();
              const white = document.querySelector('[data-testid=player-bar-white]').innerText;
              return {
                bottomClear: bottom.bottom <= status.top + 1 && bottom.height > 16,
                controlsClear: controls.bottom <= status.top + 1,
                ratingVisible: white.includes('2681'),
              };
            }"""
        )
        self.assertTrue(kasparov["bottomClear"], kasparov)
        self.assertTrue(kasparov["controlsClear"], kasparov)
        self.assertTrue(kasparov["ratingVisible"], kasparov)
        self.page.click("[data-testid=board-size-l]")
        self.page.wait_for_timeout(160)
        large_board = self.page.evaluate(
            """() => {
              const status = document.querySelector('.status-bar').getBoundingClientRect();
              const bottom = document.querySelector('[data-testid=player-bar-bottom]').getBoundingClientRect();
              const controls = document.querySelector('[data-testid=game-transport]').getBoundingClientRect();
              return {
                bottomClear: bottom.bottom <= status.top + 1 && bottom.height > 16,
                controlsClear: controls.bottom <= status.top + 1,
              };
            }"""
        )
        self.assertTrue(large_board["bottomClear"], large_board)
        self.assertTrue(large_board["controlsClear"], large_board)

        self.page.fill("[data-testid=game-filter]", "Kasparov")
        options = self.page.locator("[data-testid=game-switch-select] option").all_inner_texts()
        self.assertEqual(len(options), 1)
        self.assertIn("Kasparov", options[0])
        self.page.click("[data-testid=game-switch-go]")
        self.page.wait_for_selector("[data-game='polgar-kasparov-moscow2002']")
        self.assertIn("Kasparov", self.page.locator("h1").inner_text())

    def test_focus_visible_and_large_text_toolbar_reflow(self) -> None:
        self.page.locator("#btn-home").focus()
        outline = self.page.locator("#btn-home").evaluate(
            "el => getComputedStyle(el).outlineStyle + ' ' + getComputedStyle(el).outlineWidth"
        )
        self.assertIn("solid", outline)
        self.page.click("#btn-text-large")
        for width, height in ((1440, 900), (1280, 800)):
            self.page.set_viewport_size({"width": width, "height": height})
            overflow = self.page.evaluate(
                "() => document.querySelector('.toolbar').scrollWidth > window.innerWidth + 1"
            )
            self.assertFalse(overflow, f"toolbar overflow at {width}x{height}")
        self.page.goto(self.base + "#/game/reti-capablanca-ny1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game]")
        self.page.click("#btn-text-large")
        self.page.wait_for_timeout(180)
        for width, height in ((1440, 900), (1280, 800)):
            self.page.set_viewport_size({"width": width, "height": height})
            self.page.wait_for_timeout(220)
            clear = self.page.evaluate(
                """() => {
                  const main = document.querySelector('#main');
                  const board = document.querySelector('[data-testid=chess-board]');
                  const boardBox = board.getBoundingClientRect();
                  const ranks = [...document.querySelectorAll('[data-testid=board-coord-rank]')].map((node) => node.innerText.trim());
                  const files = [...document.querySelectorAll('[data-testid=board-coord-file]')].map((node) => node.innerText.trim());
                  const handle = document.querySelector('[data-testid=board-resize-handle]').getBoundingClientRect();
                  const fileH = document.querySelectorAll('[data-testid=board-coord-file]')[7].getBoundingClientRect();
                  const sheet = document.querySelector('.scoresheet-wrap').getBoundingClientRect();
                  const frame = document.querySelector('.board-frame').getBoundingClientRect();
                  const toolbar = document.querySelector('.toolbar');
                  const controls = document.querySelector('[data-testid=game-transport]');
                  const bottom = document.querySelector('[data-testid=player-bar-bottom]');
                  controls.scrollIntoView({ block: 'nearest' });
                  const status = document.querySelector('.status-bar').getBoundingClientRect();
                  const controlsBox = controls.getBoundingClientRect();
                  const bottomBox = bottom.getBoundingClientRect();
                  return {
                    square: Math.abs(boardBox.width - boardBox.height) <= 1,
                    minHeight: boardBox.height >= 279,
                    ranks,
                    files,
                    handleClear: handle.left >= fileH.right - 1,
                    sheetMatch: Math.abs(sheet.height - frame.height) <= 8,
                    mainScroll: getComputedStyle(main).overflowY,
                    controlsReachable: controlsBox.height > 16 && controlsBox.bottom <= status.top + 2,
                    bottomReachable: bottomBox.height > 16,
                    toolbarOverflow: toolbar.scrollWidth > window.innerWidth + 1,
                  };
                }"""
            )
            self.assertTrue(clear["square"], clear)
            self.assertTrue(clear["minHeight"], clear)
            self.assertEqual(clear["ranks"], ["8", "7", "6", "5", "4", "3", "2", "1"])
            self.assertEqual(clear["files"], ["a", "b", "c", "d", "e", "f", "g", "h"])
            self.assertTrue(clear["handleClear"], clear)
            self.assertTrue(clear["sheetMatch"], clear)
            self.assertIn(clear["mainScroll"], ("auto", "scroll"))
            self.assertTrue(clear["controlsReachable"], clear)
            self.assertTrue(clear["bottomReachable"], clear)
            self.assertFalse(clear["toolbarOverflow"], clear)


if __name__ == "__main__":
    unittest.main()
