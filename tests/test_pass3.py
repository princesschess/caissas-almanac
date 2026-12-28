import json
import re
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

try:
    from playwright_support import HAS_PLAYWRIGHT, sync_playwright
except ImportError:
    from tests.playwright_support import HAS_PLAYWRIGHT, sync_playwright

from chessopedia.server import serve

ROOT = Path(__file__).resolve().parent.parent
APP_CSS = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")


class Pass3CssGuardrailTests(unittest.TestCase):
    def test_large_text_board_and_sidebar_css_rules(self) -> None:
        self.assertRegex(APP_CSS, r"--board-square:\s*calc\(var\(--board-inner\)\s*/\s*8\)")
        self.assertRegex(APP_CSS, r"\.board\s*\{[^}]*flex-shrink:\s*0")
        self.assertRegex(APP_CSS, r"\.board\s*\{[^}]*min-height:\s*280px")
        self.assertRegex(APP_CSS, r"\.board\s*\{[^}]*box-sizing:\s*border-box")
        self.assertIn('html[data-text="large"] .stage.is-game-view', APP_CSS)
        self.assertIn('html[data-text="large"] #main.is-game-view', APP_CSS)
        self.assertRegex(
            APP_CSS,
            r'html\[data-text="large"\] \.stage\.is-game-view,\s*html\[data-text="large"\] #main\.is-game-view\s*\{[^}]*overflow-y:\s*auto',
        )
        contents = re.search(r"\.contents-box\s*\{([^}]+)\}", APP_CSS)
        self.assertIsNotNone(contents)
        block = contents.group(1)
        self.assertIn("max-height:", block)
        self.assertIn("overflow-y: auto", block)


class Pass3ServerBackupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.httpd = serve("127.0.0.1", 0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_local_backup_endpoint_creates_offline_copy(self) -> None:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=8)
        try:
            conn.request("POST", "/api/backup", body=b"")
            response = conn.getresponse()
            body = response.read()
        finally:
            conn.close()
        self.assertEqual(response.status, 200)
        payload = json.loads(body)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["offline"])
        from chessopedia.server import backups_root

        dest = backups_root() / payload["backup"]
        self.assertTrue(dest.is_dir(), dest)
        self.assertTrue((dest / "chessopedia.sqlite").is_file())
        self.assertTrue((dest / "manifest.json").is_file())
        self.assertTrue((dest / "backup.json").is_file())
        meta = json.loads((dest / "backup.json").read_text(encoding="utf-8"))
        self.assertTrue(meta["offline"])
        self.assertEqual(meta["schema_version"], 3)
        self.assertIn("files", meta)
        self.assertIn("chessopedia.sqlite", meta["files"])
        self.assertTrue(payload["verified"])


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright not installed")
class Pass3ViewTests(unittest.TestCase):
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

    def test_meanwhile_and_linked_game_cards_on_articles(self) -> None:
        self.page.goto(self.base + "#/article/judit-polgar", wait_until="networkidle")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        meanwhile = self.page.locator("[data-testid=meanwhile-cards]")
        self.assertTrue(meanwhile.is_visible())
        self.assertIn("Meanwhile, in the World", meanwhile.inner_text())
        self.assertTrue(self.page.locator('[data-testid="meanwhile-card-mw-2002-euro"]').is_visible())
        self.assertIn("January 1, 2002", meanwhile.inner_text())
        self.assertIn("day precision", meanwhile.inner_text())
        self.assertEqual(
            self.page.locator('[data-testid="meanwhile-basis-mw-2002-euro"]').inner_text().strip(),
            "same year",
        )
        games = self.page.locator("[data-testid=linked-game-cards]")
        self.assertTrue(games.is_visible())
        kasparov = self.page.locator("[data-testid='linked-game-game.judit-kasparov-2002']")
        self.assertTrue(kasparov.is_visible())
        card_text = kasparov.inner_text()
        self.assertIn("Judit Polgár vs. Garry Kasparov", card_text)
        self.assertIn("Russia vs. Rest of the World", card_text)
        self.assertIn("September 9, 2002", card_text)
        self.assertIn("1-0", card_text)
        self.assertIn("C67", card_text)
        self.assertIn("Replay game →", card_text)
        self.assertTrue(self.page.locator("[data-testid='linked-game-game.polgar-spassky-budapest1993']").is_visible())
        self.assertTrue(self.page.locator("[data-testid=article-cross-links]").is_visible())
        self.assertTrue(self.page.locator("[data-testid='place-link-place.budapest']").is_visible())
        self.assertTrue(self.page.locator("[data-testid='place-link-place.moscow']").is_visible())
        self.assertTrue(self.page.locator("[data-testid='library-link-book.polgar-trilogy']").is_visible())
        kasparov.click()
        self.page.wait_for_selector("[data-view=game][data-game='polgar-kasparov-moscow2002']")
        self.assertIn("Kasparov", self.page.locator("h1").inner_text())

        self.page.goto(self.base + "#/article/new-york-1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-article='new-york-1924']")
        ny_notes = self.page.locator("[data-testid=meanwhile-cards]")
        self.assertTrue(ny_notes.is_visible())
        self.assertEqual(self.page.locator('[data-testid^="meanwhile-card-mw-1924"]').count(), 5)
        self.assertIn("1924", ny_notes.inner_text())
        self.assertIn("year precision", ny_notes.inner_text())
        self.assertIn("same year", ny_notes.inner_text())
        self.assertEqual(self.page.locator("[data-testid=linked-game-cards] a").count(), 4)
        reti = self.page.locator("[data-testid='linked-game-game.reti-capablanca-1924']")
        self.assertIn("Richard Réti vs. José Raúl Capablanca", reti.inner_text())
        self.assertIn("A15", reti.inner_text())
        self.assertTrue(self.page.locator("[data-testid='place-link-place.hotel-alamac']").is_visible())
        self.assertTrue(self.page.locator("[data-testid='library-link-book.ny1924-alekhine']").is_visible())

    def test_secondary_views_timeline_atlas_index_library(self) -> None:
        self.page.goto(self.base + "#/timeline", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=timeline]")
        self.assertTrue(self.page.locator("[data-testid=timeline-track]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=marker-new-york-1924] .dot").is_visible())
        self.assertGreaterEqual(self.page.locator("[data-testid^=timeline-grid-]").count(), 8)
        self.assertTrue(self.page.locator("[data-testid=timeline-grid-1900]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=timeline-grid-1925]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=timeline-filters]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=timeline-era-1920s]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=timeline-category-world]").is_visible())
        meanwhile = self.page.locator("[data-testid=timeline-meanwhile-cards]")
        self.assertTrue(meanwhile.is_visible())
        self.assertGreaterEqual(self.page.locator("[data-testid=timeline-meanwhile-cards] .meanwhile-card").count(), 3)
        self.page.click("[data-testid=timeline-era-1920s]")
        self.assertEqual(self.page.locator("[data-testid=timeline-era-1920s]").get_attribute("aria-pressed"), "true")
        self.assertTrue(self.page.locator("[data-testid=marker-new-york-1924]").is_visible())
        self.assertEqual(self.page.locator("[data-testid=marker-cambridge-springs-1904]").count(), 0)

        self.page.goto(self.base + "#/atlas", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=atlas]")
        self.assertTrue(self.page.locator("[data-testid=atlas-place-grid]").is_visible())
        budapest = self.page.locator("[data-testid='place-card-place.budapest']")
        alamac = self.page.locator("[data-testid='place-card-place.hotel-alamac']")
        moscow = self.page.locator("[data-testid='place-card-place.moscow']")
        self.assertTrue(budapest.is_visible())
        self.assertTrue(alamac.is_visible())
        self.assertTrue(moscow.is_visible())
        self.assertIn("Judit Polgár", budapest.inner_text())
        self.assertIn("playing room", alamac.inner_text())
        self.assertIn("Moscow", moscow.inner_text())
        alamac.locator("a", has_text="New York 1924").click()
        self.page.wait_for_selector("[data-article='new-york-1924']")

        self.page.goto(self.base + "#/index", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=index]")
        strip = self.page.locator("[data-testid=index-letter-strip]")
        self.assertTrue(strip.is_visible())
        letter_a = self.page.locator("[data-testid=index-letter-A]").bounding_box()
        self.assertGreaterEqual(letter_a["width"], 24)
        self.assertGreaterEqual(letter_a["height"], 24)
        self.assertTrue(self.page.locator("[data-testid=entity-pill-person]").first.is_visible())
        self.assertTrue(self.page.locator("[data-testid=entity-pill-event]").first.is_visible())
        self.assertTrue(self.page.locator("[data-testid=entity-pill-opening]").first.is_visible())
        self.assertTrue(self.page.locator("[data-testid=entity-pill-place]").first.is_visible())
        self.assertTrue(self.page.locator("[data-testid=entity-pill-book]").first.is_visible())
        self.page.click("[data-testid=index-letter-J]")
        self.page.wait_for_selector("[data-view=index]")
        self.assertTrue(self.page.locator("a[href='#/article/judit-polgar']").is_visible())
        self.assertEqual(self.page.locator(".letter-block h2").all_inner_texts(), ["J"])

        self.page.goto(self.base + "#/library", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=library]")
        self.assertTrue(self.page.locator("[data-testid=library-card-BK-01]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=library-source-PL-01]").is_visible())
        self.assertIn("BK-01", self.page.locator("[data-testid=library-card-BK-01]").inner_text())
        self.assertIn("Quality Chess", self.page.locator("[data-testid=library-card-BK-01]").inner_text())
        backup = self.page.locator("[data-testid=create-local-backup]")
        self.assertTrue(backup.is_visible())
        backup.click()
        status = self.page.locator("[data-testid=backup-status]")
        status.wait_for(state="visible")
        self.assertIn("Local backup saved", status.inner_text())

    def test_large_text_board_unclipped_and_sidebar_scroll(self) -> None:
        self.page.goto(self.base + "#/game/reti-capablanca-ny1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game]")
        self.page.click("#btn-text-large")
        self.page.wait_for_timeout(220)
        layout = self.page.evaluate(
            """() => {
              const board = document.querySelector('[data-testid=chess-board]').getBoundingClientRect();
              const ranks = [...document.querySelectorAll('[data-testid=board-coord-rank]')];
              const files = [...document.querySelectorAll('[data-testid=board-coord-file]')];
              const handle = document.querySelector('[data-testid=board-resize-handle]').getBoundingClientRect();
              const fileH = files[files.length - 1].getBoundingClientRect();
              const sheet = document.querySelector('.scoresheet-wrap').getBoundingClientRect();
              const frame = document.querySelector('.board-frame').getBoundingClientRect();
              const rankBoxes = ranks.map((node) => node.getBoundingClientRect());
              const fileBoxes = files.map((node) => node.getBoundingClientRect());
              return {
                square: Math.abs(board.width - board.height) <= 1,
                minHeight: board.height >= 279,
                rankCount: ranks.length,
                fileCount: files.length,
                ranksVisible: rankBoxes.every((box) => box.height > 6 && box.width > 4),
                filesVisible: fileBoxes.every((box) => box.height > 6 && box.width > 4),
                handleClear: handle.left >= fileH.right - 1,
                sheetMatch: Math.abs(sheet.height - frame.height) <= 8,
                mainOverflow: getComputedStyle(document.querySelector('#main')).overflowY,
              };
            }"""
        )
        self.assertTrue(layout["square"], layout)
        self.assertTrue(layout["minHeight"], layout)
        self.assertEqual(layout["rankCount"], 8)
        self.assertEqual(layout["fileCount"], 8)
        self.assertTrue(layout["ranksVisible"], layout)
        self.assertTrue(layout["filesVisible"], layout)
        self.assertTrue(layout["handleClear"], layout)
        self.assertTrue(layout["sheetMatch"], layout)
        self.assertIn(layout["mainOverflow"], ("auto", "scroll"))

        self.page.goto(self.base + "#/article/judit-polgar", wait_until="networkidle")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.page.click("#btn-text-large")
        self.page.set_viewport_size({"width": 1280, "height": 700})
        self.page.wait_for_timeout(160)
        sidebar = self.page.evaluate(
            """() => {
              const box = document.querySelector('[data-testid=article-contents]');
              const style = getComputedStyle(box);
              const games = document.querySelector('[data-testid=go-to-games]');
              const timeline = document.querySelector('[data-testid=open-timeline]');
              box.scrollTop = box.scrollHeight;
              const boxRect = box.getBoundingClientRect();
              const gamesRect = games.getBoundingClientRect();
              const timelineRect = timeline.getBoundingClientRect();
              return {
                maxHeight: style.maxHeight,
                overflowY: style.overflowY,
                gamesReachable: gamesRect.bottom <= boxRect.bottom + 2 && gamesRect.top >= boxRect.top - 2,
                timelineReachable: timelineRect.bottom <= boxRect.bottom + 2 && timelineRect.top >= boxRect.top - 2,
              };
            }"""
        )
        self.assertNotEqual(sidebar["maxHeight"], "none")
        self.assertEqual(sidebar["overflowY"], "auto")
        self.assertTrue(sidebar["gamesReachable"], sidebar)
        self.assertTrue(sidebar["timelineReachable"], sidebar)

    def test_stage1_pages_and_collapsible_game_layout(self) -> None:
        self.page.goto(self.base + "#/article/judit-polgar", wait_until="networkidle")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.assertTrue(self.page.locator("[data-testid=portrait-open] img").is_visible())
        self.assertIn("CC BY-SA 3.0", self.page.locator(".portrait-block").inner_text())
        self.assertTrue(self.page.locator("[data-testid=cite-PL-01]").first.is_visible())
        self.assertTrue(self.page.locator("[data-testid=crosslink-budapest]").first.is_visible())

        self.page.click("[data-testid=btn-more]")
        self.page.wait_for_selector("[data-testid=more-menu]:not([hidden])")
        self.page.click("[data-testid=more-newspapers]")
        self.page.wait_for_selector("[data-view=newspapers]")
        self.assertGreaterEqual(self.page.locator(".coverage-card").count(), 13)
        self.assertIn("Public Domain (US)", self.page.locator("[data-view=newspapers]").inner_text())
        self.page.fill("[data-testid=newspapers-search]", "Capablanca")
        self.page.wait_for_timeout(80)
        self.assertGreater(self.page.locator(".coverage-card").count(), 0)

        self.page.click("[data-testid=btn-more]")
        self.page.click("[data-testid=more-magazines]")
        self.page.wait_for_selector("[data-view=magazines]")
        self.assertGreaterEqual(self.page.locator(".coverage-card").count(), 14)
        self.assertIn("Citation & Original Summary", self.page.locator("[data-view=magazines]").inner_text())

        self.page.click("[data-testid=btn-more]")
        self.page.click("[data-testid=more-achievements]")
        self.page.wait_for_selector("[data-view=achievements]")
        self.assertEqual(self.page.locator(".coverage-card").count(), 18)
        self.page.select_option("[data-testid=achievements-scope]", "institutional")
        self.assertEqual(self.page.locator(".coverage-card").count(), 6)

        self.page.click("[data-testid=btn-more]")
        self.page.click("[data-testid=more-catalog]")
        self.page.wait_for_selector("[data-view=catalog]")
        self.assertIn("UNVERIFIED / INCOMPLETE", self.page.locator("[data-view=catalog]").inner_text())
        self.page.select_option("[data-testid=catalog-tier]", "verified")
        self.assertIn("Verified stub", self.page.locator("[data-view=catalog]").inner_text())

        self.page.goto(self.base + "#/game/reti-capablanca-ny1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game]")
        self.assertTrue(self.page.locator("[data-testid=chess-board]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=move-list]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=game-metadata]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=meta-provenance]").is_visible())
        open_board = self.page.locator("[data-testid=chess-board]").bounding_box()
        header_cols = self.page.locator("[data-testid=game-header]").evaluate(
            "el => getComputedStyle(el).gridTemplateColumns.split(' ').length"
        )
        self.assertEqual(header_cols, 1)
        self.page.click("[data-testid=toggle-scoresheet]")
        self.assertFalse(self.page.locator("[data-testid=move-list]").is_visible())
        self.page.click("[data-testid=toggle-metadata]")
        self.assertFalse(self.page.locator("[data-testid=meta-provenance]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=chess-board]").is_visible())
        self.page.wait_for_timeout(80)
        board = self.page.locator("[data-testid=chess-board]").bounding_box()
        self.assertAlmostEqual(board["width"], board["height"], delta=1)
        self.assertGreater(board["width"], open_board["width"] + 8)


if __name__ == "__main__":
    unittest.main()
