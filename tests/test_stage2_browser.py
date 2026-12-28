"""Browser checks for Stage 2 navigation and the five QA visual tweaks."""

from __future__ import annotations

import os
import tempfile
import threading
import unittest
from pathlib import Path

try:
    from playwright_support import HAS_PLAYWRIGHT, sync_playwright
except ImportError:
    from tests.playwright_support import HAS_PLAYWRIGHT, sync_playwright

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright not installed")
class Stage2BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory()
        cls.runtime = Path(cls.tmp.name) / "runtime"
        cls.runtime.mkdir()
        os.environ["CHESSOPEDIA_DATA_DIR"] = str(cls.runtime)
        from chessopedia.server import serve

        cls.httpd = serve("127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}/"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(channel="chrome", headless=True, args=["--disable-gpu"])

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.playwright.stop()
        cls.httpd.shutdown()
        cls.httpd.server_close()
        os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
        cls.tmp.cleanup()

    def setUp(self) -> None:
        self.context = self.browser.new_context(viewport={"width": 1440, "height": 900})
        self.page = self.context.new_page()

    def tearDown(self) -> None:
        self.context.close()

    def test_portrait_caption_wraps_long_urls(self) -> None:
        self.page.goto(self.base + "#/article/jose-raul-capablanca", wait_until="networkidle")
        caption = self.page.locator(".portrait-block figcaption")
        wrap = caption.evaluate("el => getComputedStyle(el).overflowWrap")
        self.assertEqual(wrap, "anywhere")
        text = caption.inner_text()
        self.assertEqual(text.count("https://www.loc.gov/pictures/item/2020630083/"), 1)
        self.assertEqual(text.count("A Library of Congress rights statement is not a legal warranty of public domain."), 1)
        box = caption.bounding_box()
        figure = self.page.locator(".portrait-block").bounding_box()
        self.assertIsNotNone(box)
        self.assertIsNotNone(figure)
        self.assertLessEqual(box["x"] + box["width"], figure["x"] + figure["width"] + 2)

    def test_lightbox_keeps_caption_visible_at_1440x900(self) -> None:
        self.page.goto(self.base + "#/article/new-york-1924", wait_until="networkidle")
        opener = self.page.locator("[data-open-lightbox]").first
        if opener.count() == 0:
            self.page.goto(self.base + "#/article/jose-raul-capablanca", wait_until="networkidle")
            opener = self.page.locator("[data-open-lightbox]").first
        opener.click()
        card = self.page.locator(".lightbox-card")
        self.page.wait_for_selector("[data-testid=archival-lightbox]")
        title = self.page.locator("#lightbox-title").inner_text()
        self.assertTrue(title)
        self.assertLess(len(title), 180)
        caption = self.page.locator("[data-testid=lightbox-caption]")
        self.assertTrue(caption.is_visible())
        overflow = card.evaluate("el => getComputedStyle(el).overflowY")
        max_height = card.evaluate("el => getComputedStyle(el).maxHeight")
        self.assertEqual(overflow, "auto")
        self.assertTrue(max_height.endswith("px") or "vh" in max_height or max_height != "none")
        card_box = card.bounding_box()
        caption_box = caption.bounding_box()
        self.assertLessEqual(caption_box["y"] + caption_box["height"], card_box["y"] + card_box["height"] + 1)
        card.evaluate("el => { el.scrollTop = el.scrollHeight; }")
        last_visible = card.evaluate(
            """el => {
              const last = el.lastElementChild.getBoundingClientRect();
              const box = el.getBoundingClientRect();
              return last.bottom <= box.bottom + 1 && last.top >= box.top - 1;
            }"""
        )
        self.assertTrue(last_visible)

    def test_large_text_size_s_board_fits_1180x800(self) -> None:
        self.page.set_viewport_size({"width": 1180, "height": 800})
        self.page.goto(self.base + "#/game/reti-capablanca-ny1924", wait_until="networkidle")
        self.page.click("#btn-text-large")
        self.page.click("[data-board-preset='s']")
        self.page.wait_for_timeout(200)
        rank = self.page.locator("[data-testid=board-coord-rank]").last
        files = self.page.locator("[data-testid=board-coord-file]").first
        white = self.page.locator("[data-testid=player-bar-white], [data-testid=player-bar-bottom]")
        transport = self.page.locator("[data-testid=game-transport]")
        status = self.page.locator(".status-bar").bounding_box()
        self.assertIsNotNone(status)
        for locator in (rank, files, white.first, transport):
            box = locator.bounding_box()
            self.assertIsNotNone(box)
            self.assertLessEqual(box["y"] + box["height"], 800)
            self.assertLessEqual(box["y"] + box["height"], status["y"] + 1)
        self.assertTrue(white.first.is_visible())

    def test_listening_strip_sliders_use_navy_accent(self) -> None:
        self.page.goto(self.base + "#/article/new-york-1924", wait_until="networkidle")
        slider = self.page.locator(".listening-strip input[type=range]").first
        self.page.wait_for_selector(".listening-strip input[type=range]")
        accent = slider.evaluate("el => getComputedStyle(el).accentColor")
        self.assertIn(accent.replace(" ", ""), {"rgb(18,40,64)", "#122840"})

    def test_achievements_figure_pills_are_title_cased(self) -> None:
        self.page.goto(self.base + "#/achievements", wait_until="networkidle")
        pill = self.page.locator(".figure-pill").first
        self.page.wait_for_selector(".figure-pill")
        label = pill.inner_text().split(":")[0]
        self.assertEqual(label, label[:1].upper() + label[1:])
        self.assertNotIn("_", label)

    def test_new_york_playlist_prev_next_and_keyboard(self) -> None:
        self.page.goto(self.base + "#/article/new-york-1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-testid=tournament-games]")
        self.page.locator("[data-testid=tournament-table] a").first.click()
        self.page.wait_for_selector("[data-testid=game-strip]")
        count = self.page.locator("[data-testid=game-strip-count]").inner_text()
        self.assertIn("Game 1 of", count)
        banner = self.page.locator("[data-testid=game-mockup-banner]").inner_text()
        self.assertNotIn("No moves have been invented", banner)
        self.assertTrue(self.page.locator("[data-testid=move-list]").is_visible())
        self.page.keyboard.press("ArrowRight")
        self.page.wait_for_timeout(100)
        ply_status = self.page.locator("[data-testid=game-status-line]").inner_text()
        self.assertNotEqual(ply_status, "Starting position")
        self.page.keyboard.press("Shift+ArrowRight")
        self.page.locator("[data-testid=game-strip-count]").filter(has_text="Game 2 of").wait_for()
        self.page.keyboard.press("[")
        self.page.locator("[data-testid=game-strip-count]").filter(has_text="Game 1 of").wait_for()
        self.page.select_option("[data-testid=playlist-round]", "unrecorded")
        self.page.locator("[data-testid=game-strip-count]").filter(has_text="Game 1 of 106").wait_for()
        filtered = self.page.locator("[data-testid=game-strip-count]").inner_text()
        self.assertIn("Game 1 of 106", filtered)
        self.assertNotIn("Game – of", filtered)
        banner = self.page.locator("[data-testid=game-mockup-banner]").inner_text()
        self.assertNotIn("No moves have been invented", banner)
        self.assertIn("Moves and factual headers", banner)
        self.assertTrue(self.page.locator("[data-testid=move-list]").is_visible())

    def test_import_dialog_closes_on_escape(self) -> None:
        self.page.goto(self.base + "#/article/judit-polgar", wait_until="networkidle")
        self.page.wait_for_selector("[data-testid=import-player-pgn]")
        self.page.click("[data-testid=import-player-pgn]")
        self.page.wait_for_selector("[data-testid=pgn-import-dialog]")
        self.assertTrue(self.page.locator("#pgn-import-dialog").is_visible())
        self.page.keyboard.press("Escape")
        self.page.locator("#pgn-import-dialog").wait_for(state="hidden")
        self.assertTrue(self.page.locator("#pgn-import-dialog").is_hidden())


if __name__ == "__main__":
    unittest.main()
