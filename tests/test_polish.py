import threading
import unittest

try:
    from playwright_support import HAS_PLAYWRIGHT, sync_playwright
except ImportError:
    from tests.playwright_support import HAS_PLAYWRIGHT, sync_playwright

from chessopedia.server import serve


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright not installed")
class ArticleHomePolishTests(unittest.TestCase):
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

    def test_article_toc_parity_az_targets_and_lightbox(self) -> None:
        self.page.goto(self.base + "#/article/judit-polgar", wait_until="networkidle")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        headings = self.page.locator(".article-body h2").all_inner_texts()
        toc = self.page.locator("[data-testid=article-contents] ol a").all_inner_texts()
        toc_labels = [item.replace("\n", " ").split(" ", 1)[-1].strip() for item in toc]
        self.assertEqual(toc_labels, headings)
        self.assertIn("Overview", headings)
        self.assertIn("Early Life and Homeschooling", headings)
        self.assertEqual(len(toc), len(headings))

        az_box = self.page.locator("[data-testid=az-A]").bounding_box()
        self.assertIsNotNone(az_box)
        self.assertGreaterEqual(az_box["width"], 24)
        self.assertGreaterEqual(az_box["height"], 24)
        self.assertTrue(self.page.locator("[data-testid=article-utility-strip]").is_visible())

        self.page.click("[data-testid=portrait-open]")
        dialog = self.page.locator("[data-testid=archival-lightbox]")
        dialog.wait_for(state="visible")
        self.assertEqual(dialog.get_attribute("role"), "dialog")
        self.assertEqual(dialog.get_attribute("aria-modal"), "true")
        self.assertIn("Przemysław Jahr", dialog.inner_text())
        self.assertIn("Wikimedia Commons", dialog.inner_text())
        self.assertIn("CC BY-SA 3.0", dialog.inner_text())
        self.page.keyboard.press("Escape")
        self.page.wait_for_selector("[data-testid=archival-lightbox]", state="hidden")
        self.assertEqual(self.page.evaluate("document.activeElement.dataset.testid"), "portrait-open")

        self.page.click("[data-testid=image-record]")
        dialog.wait_for(state="visible")
        self.page.keyboard.press("Escape")
        self.page.wait_for_selector("[data-testid=archival-lightbox]", state="hidden")
        self.assertEqual(self.page.evaluate("document.activeElement.dataset.testid"), "image-record")

        self.page.evaluate("() => { const main = document.querySelector('#main'); main.scrollTop = main.scrollHeight; }")
        self.page.wait_for_timeout(80)
        self.assertEqual(
            self.page.locator("[data-testid=toc-sources-credits]").get_attribute("aria-current"),
            "true",
        )
        sticky = self.page.locator("[data-testid=article-contents]").evaluate(
            "el => getComputedStyle(el).position"
        )
        self.assertEqual(sticky, "sticky")

    def test_home_callout_and_collection_balance(self) -> None:
        self.page.wait_for_selector("[data-view=home]")
        callout = self.page.locator("[data-testid=home-featured-callout]")
        self.assertTrue(callout.is_visible())
        self.assertIn("Judit Polgár", callout.inner_text())
        helper = self.page.locator(".choose-line")
        self.assertTrue(helper.is_visible())
        color = helper.evaluate("el => getComputedStyle(el).color")
        self.assertNotEqual(color, "rgb(29, 79, 134)")
        panel = self.page.locator(".collection-panel").bounding_box()
        frame = self.page.locator(".home-frame").bounding_box()
        self.assertLess(panel["height"], frame["height"] * 0.92)
        self.assertTrue(self.page.locator("[data-testid=home-featured-game]").is_visible())

    def test_large_text_archive_layout_tweaks(self) -> None:
        self.page.goto(self.base + "#/game/polgar-kasparov-moscow2002", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game]")
        self.page.click("#btn-text-large")
        self.page.wait_for_timeout(220)
        self.assertEqual(self.page.locator("#search-field").get_attribute("placeholder"), "Search…")
        placeholder_fit = self.page.locator("#search-field").evaluate(
            """el => {
              const style = getComputedStyle(el);
              const canvas = document.createElement('canvas');
              const ctx = canvas.getContext('2d');
              ctx.font = style.font;
              return ctx.measureText(el.placeholder).width <= el.clientWidth - 8;
            }"""
        )
        self.assertTrue(placeholder_fit)

        source = self.page.locator("[data-testid=meta-provenance]")
        source_style = source.evaluate(
            "el => ({ wrap: getComputedStyle(el).whiteSpace, overflow: getComputedStyle(el).textOverflow, clipped: el.scrollWidth > el.clientWidth + 1 })"
        )
        self.assertEqual(source_style["wrap"], "normal")
        self.assertFalse(source_style["clipped"], source_style)
        self.assertIn("PGN Mentor", source.inner_text())

        header = self.page.locator(".scoresheet thead th").first
        self.assertEqual(header.inner_text().strip(), "#")
        self.assertEqual(header.get_attribute("aria-label"), "Move number")
        header_box = header.bounding_box()
        self.assertLess(header_box["height"], 36)

        layout = self.page.evaluate(
            """() => {
              const board = document.querySelector('[data-testid=chess-board]').getBoundingClientRect();
              const white = document.querySelector('[data-testid=player-bar-white]').getBoundingClientRect();
              const black = document.querySelector('[data-testid=player-bar-black]').getBoundingClientRect();
              const handle = document.querySelector('[data-testid=board-resize-handle]').getBoundingClientRect();
              const files = [...document.querySelectorAll('[data-testid=board-coord-file]')];
              const fileH = files[files.length - 1].getBoundingClientRect();
              const pressed = [...document.querySelectorAll('[data-board-preset]')]
                .filter((btn) => btn.getAttribute('aria-pressed') === 'true')
                .map((btn) => btn.dataset.boardPreset);
              return {
                whiteMatch: Math.abs(white.width - (board.width + 22)) <= 10,
                blackMatch: Math.abs(black.width - (board.width + 22)) <= 10,
                handleClear: handle.left >= fileH.right - 1,
                pressed,
              };
            }"""
        )
        self.assertTrue(layout["whiteMatch"], layout)
        self.assertTrue(layout["blackMatch"], layout)
        self.assertTrue(layout["handleClear"], layout)
        self.assertEqual(len(layout["pressed"]), 1)
        self.assertIn("Kasparov", self.page.locator("[data-testid=player-bar-black]").inner_text())
        self.assertIn("Polgár", self.page.locator("[data-testid=player-bar-white]").inner_text())
        clipped = self.page.evaluate(
            """() => [...document.querySelectorAll('.player-name')].some((node) => node.scrollWidth > node.clientWidth + 1)"""
        )
        self.assertFalse(clipped)
        self.assertGreaterEqual(
            self.page.locator("[data-testid=player-bar-black]").bounding_box()["width"],
            280,
        )


if __name__ == "__main__":
    unittest.main()
