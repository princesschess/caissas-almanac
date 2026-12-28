import threading
import unittest

try:
    from playwright_support import HAS_PLAYWRIGHT, sync_playwright
except ImportError:
    from tests.playwright_support import HAS_PLAYWRIGHT, sync_playwright

from chessopedia.server import serve


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright not installed")
class ShellNavigationTests(unittest.TestCase):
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

    def test_home_renders_primary_landmarks(self) -> None:
        self.page.wait_for_selector("[data-view=home]")
        self.assertTrue(self.page.locator("text=A history worth exploring.").is_visible())
        self.assertTrue(self.page.locator("text=Explore the collection").is_visible())
        self.assertTrue(self.page.locator("#btn-back").is_disabled())

    def test_home_article_game_back_journey(self) -> None:
        self.page.click("[data-testid=home-featured-article]")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.assertTrue(self.page.locator("h1", has_text="Judit Polgár").is_visible())
        self.assertEqual(self.page.locator("[data-testid=completeness-flag]").count(), 0)
        self.assertTrue(self.page.locator("[data-testid=portrait-open] img").is_visible())
        self.assertTrue(self.page.locator("[data-testid=cite-PL-01]").first.is_visible())
        self.page.click("[data-testid=go-to-games]")
        self.page.wait_for_selector("[data-view=game]")
        self.assertTrue(self.page.locator("[data-testid=game-mockup-banner]").is_visible())
        self.assertIn("PGN Mentor", self.page.locator("[data-testid=meta-provenance]").inner_text())
        self.assertGreater(self.page.locator("[data-testid=move-list] .move-btn").count(), 0)
        self.page.click("[data-testid=game-back]")
        self.page.wait_for_selector("[data-article='judit-polgar']")

    def test_article_timeline_event_article_journey(self) -> None:
        self.page.click("[data-testid=home-featured-article]")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.page.click("[data-testid=open-timeline]")
        self.page.wait_for_selector("[data-view=timeline]")
        self.page.click("[data-testid=marker-new-york-1924]")
        self.page.click("[data-testid=read-event-article]")
        self.page.wait_for_selector("[data-article='new-york-1924']")
        self.assertTrue(self.page.locator("h1", has_text="New York 1924").is_visible())

    def test_search_polgar_without_accent(self) -> None:
        self.page.fill("#search-field", "Polgar")
        self.page.click("button.find-btn")
        self.page.wait_for_selector("[data-view=search]")
        self.assertTrue(self.page.locator("strong", has_text="Judit Polgár").first.is_visible())

    def test_text_size_toggle(self) -> None:
        self.page.click("#btn-text-large")
        self.assertEqual(self.page.locator("html").get_attribute("data-text"), "large")
        self.page.click("#btn-text-normal")
        self.assertEqual(self.page.locator("html").get_attribute("data-text"), "normal")

    def test_keyboard_home_and_search_focus(self) -> None:
        self.page.click("[data-testid=home-featured-article]")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.page.keyboard.press("Alt+H")
        self.page.wait_for_selector("[data-view=home]")
        self.page.keyboard.press("/")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "search-field")

    def test_typeahead_groups_and_alias_hint(self) -> None:
        self.page.fill("#search-field", "Reti")
        self.page.wait_for_selector("[data-testid=search-typeahead]:not([hidden])")
        dropdown = self.page.locator("[data-testid=search-typeahead]")
        self.assertTrue(dropdown.locator("[data-group=person] .typeahead-label", has_text="People").is_visible())
        self.assertTrue(dropdown.locator("[data-group=opening] .typeahead-label", has_text="Openings").is_visible())
        self.assertTrue(dropdown.locator("[data-group=person] strong", has_text="Richard Réti").first.is_visible())
        self.assertTrue(dropdown.locator("[data-group=opening] strong", has_text="Réti Opening").is_visible())
        self.assertEqual(dropdown.locator("[data-group=book]").count(), 0)
        self.assertEqual(self.page.locator("#search-field").get_attribute("role"), "combobox")
        self.assertEqual(self.page.locator("#search-field").get_attribute("aria-expanded"), "true")
        self.assertEqual(dropdown.get_attribute("role"), "listbox")

        self.page.fill("#search-field", "Aljechin")
        alekhine = self.page.locator("[data-testid=search-typeahead] [data-group=person] strong", has_text="Alexander Alekhine")
        alekhine.wait_for()
        self.assertTrue(alekhine.is_visible())
        self.assertTrue(self.page.locator("[data-testid=search-typeahead] [data-group=person] .typeahead-alias", has_text="matched alias: Aljechin").is_visible())

    def test_typeahead_keyboard_open_and_escape(self) -> None:
        field = self.page.locator("#search-field")
        field.click()
        field.fill("Aljechin")
        self.page.wait_for_selector("[data-testid=search-typeahead] [role=option]")
        field.press("ArrowDown")
        active = field.get_attribute("aria-activedescendant")
        self.assertTrue(active)
        self.assertEqual(self.page.locator(f"#{active}").get_attribute("aria-selected"), "true")
        field.press("Enter")
        self.page.wait_for_selector("[data-article='alexander-alekhine']")
        self.assertTrue(self.page.locator("h1", has_text="Alexander Alekhine").is_visible())

        field.click()
        field.fill("Tartakover")
        self.page.wait_for_selector("[data-testid=search-typeahead] [role=option]")
        self.assertTrue(self.page.locator("[data-testid=search-typeahead] .typeahead-alias", has_text="matched alias: Tartakover").is_visible())
        field.press("Escape")
        self.page.wait_for_selector("[data-testid=search-typeahead]", state="hidden")
        self.assertEqual(field.get_attribute("aria-expanded"), "false")
        self.assertTrue(self.page.locator("[data-view=article]").is_visible())

    def test_scroll_position_restored_on_back(self) -> None:
        self.page.click("[data-testid=home-featured-article]")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.page.click("#btn-text-large")
        max_scroll = self.page.evaluate(
            "() => { const main = document.querySelector('#main'); return main.scrollHeight - main.clientHeight; }"
        )
        self.assertGreater(max_scroll, 80)
        target = min(360, int(max_scroll))
        self.page.evaluate(f"() => {{ document.querySelector('#main').scrollTop = {target}; }}")
        saved = self.page.evaluate("() => document.querySelector('#main').scrollTop")
        self.assertGreater(saved, 40)
        self.page.click("#btn-timeline")
        self.page.wait_for_selector("[data-view=timeline]")
        self.page.click("#btn-back")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.page.wait_for_timeout(80)
        restored = self.page.evaluate("() => document.querySelector('#main').scrollTop")
        self.assertAlmostEqual(restored, saved, delta=8)

        self.page.keyboard.press("Alt+ArrowRight")
        self.page.wait_for_selector("[data-view=timeline]")
        self.page.keyboard.press("Alt+ArrowLeft")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.page.wait_for_timeout(80)
        restored_again = self.page.evaluate("() => document.querySelector('#main').scrollTop")
        self.assertAlmostEqual(restored_again, saved, delta=8)

    def test_inline_citation_popover(self) -> None:
        self.page.click("[data-testid=home-featured-article]")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        cite = self.page.locator("[data-testid=cite-PL-01]").first
        cite.click()
        popover = self.page.locator("[data-testid=citation-popover]")
        popover.wait_for(state="visible")
        self.assertTrue(popover.locator("text=PL-01").is_visible())
        self.assertTrue(popover.locator("text=FIDE Commission").is_visible())
        self.assertTrue(popover.locator("text=verified inspected").is_visible())
        self.page.keyboard.press("Escape")
        popover.wait_for(state="hidden")
        self.assertEqual(self.page.evaluate("document.activeElement.dataset.testid"), "cite-PL-01")

        cite.focus()
        cite.press("Enter")
        popover.wait_for(state="visible")
        self.page.click("[data-testid=jump-to-sources]")
        popover.wait_for(state="hidden")
        sources = self.page.locator("#sources-credits")
        self.assertTrue(sources.is_visible())
        in_view = self.page.evaluate(
            """() => {
              const main = document.querySelector('#main');
              const sources = document.querySelector('#sources-credits');
              const mainBox = main.getBoundingClientRect();
              const box = sources.getBoundingClientRect();
              return box.top >= mainBox.top - 4 && box.top < mainBox.bottom;
            }"""
        )
        self.assertTrue(in_view)

    def test_reading_history_menu(self) -> None:
        self.page.click("[data-testid=home-featured-article]")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.page.click("#btn-timeline")
        self.page.wait_for_selector("[data-view=timeline]")
        self.page.click("[data-testid=btn-history]")
        menu = self.page.locator("[data-testid=history-menu]")
        menu.wait_for(state="visible")
        self.assertTrue(menu.locator("text=Home").is_visible())
        self.assertTrue(menu.locator("text=Judit Polgár").is_visible())
        self.assertTrue(menu.locator("text=Time Machine").is_visible())
        menu.locator("text=Judit Polgár").click()
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.assertTrue(self.page.locator("h1", has_text="Judit Polgár").is_visible())
        self.assertEqual(self.page.locator("#btn-history").get_attribute("aria-expanded"), "false")

    def open_replay_game(self) -> None:
        self.page.goto(self.base + "#/game/reti-capablanca-ny1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game][data-game='reti-capablanca-ny1924']")

    def test_game_archive_lists_six_stage1_games(self) -> None:
        self.page.goto(self.base + "#/games", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=games]")
        self.assertEqual(self.page.locator("[data-view=games] a[href^='#/game/']").count(), 6)
        self.assertEqual(self.page.locator("text=Stage 0 replay verification sample").count(), 0)
        self.assertTrue(self.page.locator("[data-testid='game-link-game.reti-capablanca-1924']").is_visible())
        self.assertTrue(self.page.locator("[data-testid='game-link-game.judit-kasparov-2002']").is_visible())

    def test_svg_pieces_and_board_coordinates(self) -> None:
        self.open_replay_game()
        self.assertGreaterEqual(self.page.locator("[data-testid=piece-svg]").count(), 32)
        self.assertEqual(self.page.locator("[data-testid=board-coord-file]").first.inner_text(), "a")
        self.assertEqual(self.page.locator("[data-testid=board-coord-rank]").first.inner_text(), "8")
        self.assertIn("PGN Mentor", self.page.locator("[data-testid=game-mockup-banner]").inner_text())

    def board_width(self) -> float:
        box = self.page.locator("[data-testid=chess-board]").bounding_box()
        self.assertIsNotNone(box)
        return box["width"]

    def test_board_themes_are_selectable_and_legible(self) -> None:
        self.open_replay_game()
        self.assertTrue(self.page.locator("[data-testid=board-custom-bar]").is_visible())
        themes = {
            "slate": ("rgb(243, 234, 210)", "rgb(109, 134, 160)"),
            "walnut": ("rgb(244, 230, 196)", "rgb(138, 84, 40)"),
            "green": ("rgb(240, 230, 196)", "rgb(79, 112, 68)"),
            "contrast": ("rgb(255, 253, 246)", "rgb(26, 36, 51)"),
        }
        for theme, (light, dark) in themes.items():
            self.page.select_option("[data-testid=board-theme-select]", theme)
            self.assertEqual(self.page.locator("html").get_attribute("data-board-theme"), theme)
            self.assertEqual(
                self.page.locator(".sq.light").first.evaluate("el => getComputedStyle(el).backgroundColor"),
                light,
            )
            self.assertEqual(
                self.page.locator(".sq.dark").first.evaluate("el => getComputedStyle(el).backgroundColor"),
                dark,
            )
            self.assertTrue(self.page.locator("[data-testid=board-coord-file]").first.is_visible())
            self.assertTrue(self.page.locator("[data-testid=board-coord-rank]").first.is_visible())
            coord_color = self.page.locator("[data-testid=board-coord-file]").first.evaluate(
                "el => getComputedStyle(el).color"
            )
            self.assertEqual(coord_color, "rgb(18, 40, 64)")
        self.page.click("[data-testid=move-ply-5]")
        highlight = self.page.locator("[data-square='b4'].last-to").evaluate(
            "el => getComputedStyle(el).boxShadow"
        )
        self.assertIn("rgb", highlight)

    def test_piece_sets_swap_board_and_captured_icons(self) -> None:
        self.open_replay_game()
        glyphs = ("wk", "wq", "wr", "wb", "wn", "wp", "bk", "bq", "br", "bb", "bn", "bp")
        for piece_set in ("classic", "bold", "editorial"):
            self.page.select_option("[data-testid=piece-set-select]", piece_set)
            self.assertEqual(self.page.locator("html").get_attribute("data-piece-set"), piece_set)
            self.assertEqual(
                self.page.locator("[data-testid=chess-board]").get_attribute("data-piece-set"),
                piece_set,
            )
            srcs = self.page.locator("[data-testid=piece-svg]").evaluate_all(
                "nodes => nodes.map(node => node.getAttribute('src'))"
            )
            self.assertGreaterEqual(len(srcs), 32)
            for src in srcs:
                self.assertTrue(src.startswith(f"/pieces/{piece_set}/"), src)
                self.assertTrue(src.endswith(".svg"), src)
            present = {src.rsplit("/", 1)[-1].replace(".svg", "") for src in srcs}
            self.assertTrue(set(glyphs).issubset(present), present)
        self.page.click("[data-testid=btn-last]")
        captured = self.page.locator("[data-testid=captured-piece]")
        self.assertGreater(captured.count(), 0)
        for src in captured.evaluate_all("nodes => nodes.map(node => node.getAttribute('src'))"):
            self.assertTrue(src.startswith("/pieces/editorial/"), src)

    def test_board_resize_presets_bounds_and_layout(self) -> None:
        self.open_replay_game()
        handle = self.page.locator("[data-testid=board-resize-handle]")
        self.assertTrue(handle.is_visible())
        self.assertEqual(handle.evaluate("el => getComputedStyle(el).cursor"), "nwse-resize")

        self.page.click("[data-testid=board-size-s]")
        self.assertAlmostEqual(self.board_width(), 320, delta=2)
        self.assertEqual(self.page.locator("[data-testid=board-size-s]").get_attribute("aria-pressed"), "true")

        self.page.click("[data-testid=board-size-m]")
        self.assertAlmostEqual(self.board_width(), 420, delta=2)
        board = self.page.locator("[data-testid=chess-board]").bounding_box()
        sheet = self.page.locator("[data-testid=move-list]").bounding_box()
        top_bar = self.page.locator("[data-testid=player-bar-top] .player-bar").bounding_box()
        self.assertGreaterEqual(sheet["x"], board["x"] + board["width"] - 1)
        self.assertAlmostEqual(top_bar["width"], board["width"] + 22, delta=8)

        self.page.click("[data-testid=board-size-l]")
        self.assertAlmostEqual(self.board_width(), 560, delta=2)
        board = self.page.locator("[data-testid=chess-board]").bounding_box()
        sheet = self.page.locator("[data-testid=move-list]").bounding_box()
        self.assertGreaterEqual(sheet["x"], board["x"] + board["width"] - 1)
        self.assertLessEqual(sheet["x"] + sheet["width"], 1440)

        handle.scroll_into_view_if_needed()
        box = handle.bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.mouse.down()
        self.page.mouse.move(box["x"] + 90, box["y"] + 90, steps=8)
        self.page.mouse.up()
        dragged = self.board_width()
        self.assertGreater(dragged, 560)
        self.assertLessEqual(dragged, 642)

        handle = self.page.locator("[data-testid=board-resize-handle]")
        handle.scroll_into_view_if_needed()
        box = handle.bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.mouse.down()
        self.page.mouse.move(box["x"] + 400, box["y"] + 400, steps=10)
        self.page.mouse.up()
        self.assertLessEqual(self.board_width(), 642)
        self.assertGreaterEqual(self.board_width(), 278)

        handle = self.page.locator("[data-testid=board-resize-handle]")
        handle.scroll_into_view_if_needed()
        box = handle.bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.mouse.down()
        self.page.mouse.move(max(8, box["x"] - 500), max(8, box["y"] - 500), steps=10)
        self.page.mouse.up()
        self.assertGreaterEqual(self.board_width(), 278)
        self.assertLessEqual(self.board_width(), 282)

    def test_board_preferences_persist_in_local_storage(self) -> None:
        self.open_replay_game()
        self.page.select_option("[data-testid=board-theme-select]", "walnut")
        self.page.select_option("[data-testid=piece-set-select]", "editorial")
        self.page.click("[data-testid=board-size-l]")
        stored = self.page.evaluate(
            """() => ({
                theme: localStorage.getItem('chessopedia-board-theme'),
                pieces: localStorage.getItem('chessopedia-piece-set'),
                size: localStorage.getItem('chessopedia-board-size'),
            })"""
        )
        self.assertEqual(stored["theme"], "walnut")
        self.assertEqual(stored["pieces"], "editorial")
        self.assertEqual(stored["size"], "560")
        self.page.reload(wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game][data-game='reti-capablanca-ny1924']")
        self.assertEqual(self.page.locator("html").get_attribute("data-board-theme"), "walnut")
        self.assertEqual(self.page.locator("[data-testid=board-theme-select]").input_value(), "walnut")
        self.assertEqual(self.page.locator("[data-testid=piece-set-select]").input_value(), "editorial")
        self.assertTrue(
            self.page.locator("[data-testid=piece-svg]").first.get_attribute("src").startswith("/pieces/editorial/")
        )
        self.assertAlmostEqual(self.board_width(), 560, delta=2)

        self.page.evaluate("() => localStorage.setItem('chessopedia-board-size', '900')")
        self.page.reload(wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game]")
        self.assertLessEqual(self.board_width(), 642)
        self.page.evaluate("() => localStorage.setItem('chessopedia-board-size', '120')")
        self.page.reload(wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game]")
        self.assertGreaterEqual(self.board_width(), 278)

    def test_replay_buttons_and_arrow_keys(self) -> None:
        self.open_replay_game()
        self.page.click("[data-testid=btn-next]")
        self.assertTrue(self.page.locator("[data-testid=move-ply-1].is-active").is_visible())
        self.page.click("[data-testid=btn-next]")
        self.assertTrue(self.page.locator("[data-testid=move-ply-2].is-active").is_visible())
        self.page.keyboard.press("ArrowLeft")
        self.assertTrue(self.page.locator("[data-testid=move-ply-1].is-active").is_visible())
        self.page.keyboard.press("ArrowRight")
        self.assertTrue(self.page.locator("[data-testid=move-ply-2].is-active").is_visible())
        self.page.click("[data-testid=btn-first]")
        self.assertEqual(self.page.locator(".move-btn.is-active").count(), 0)
        self.page.click("[data-testid=btn-last]")
        self.assertTrue(self.page.locator("[data-testid=move-ply-61].is-active").is_visible())
        self.page.click("[data-testid=btn-prev]")
        self.assertTrue(self.page.locator("[data-testid=move-ply-60].is-active").is_visible())

    def test_click_move_highlights_last_move(self) -> None:
        self.open_replay_game()
        self.page.click("[data-testid=move-ply-5]")
        self.assertTrue(self.page.locator("[data-testid=move-ply-5].is-active").is_visible())
        self.assertEqual(self.page.locator("[data-square='b2'].last-from").count(), 1)
        self.assertEqual(self.page.locator("[data-square='b4'].last-to").count(), 1)

    def test_board_flip_reverses_coordinates(self) -> None:
        self.open_replay_game()
        self.page.click("[data-testid=btn-flip]")
        self.assertEqual(self.page.locator("[data-testid=board-coord-file]").first.inner_text(), "h")
        self.assertEqual(self.page.locator("[data-testid=board-coord-rank]").first.inner_text(), "1")
        self.page.keyboard.press("f")
        self.assertEqual(self.page.locator("[data-testid=board-coord-file]").first.inner_text(), "a")
        self.assertEqual(self.page.locator("[data-testid=board-coord-rank]").first.inner_text(), "8")

    def test_raw_pgn_toggle(self) -> None:
        self.open_replay_game()
        self.assertEqual(self.page.locator("[data-testid=raw-pgn]").count(), 0)
        self.page.click("[data-testid=toggle-raw-pgn]")
        raw = self.page.locator("[data-testid=raw-pgn]")
        raw.wait_for(state="visible")
        self.assertIn('[White "Reti, Richard"]', raw.inner_text())
        self.assertIn("1.Nf3 Nf6", raw.inner_text())
        self.page.click("[data-testid=toggle-raw-pgn]")
        self.assertEqual(self.page.locator("[data-testid=raw-pgn]").count(), 0)

    def test_player_bars_show_names_and_swap_on_flip(self) -> None:
        self.open_replay_game()
        top = self.page.locator("[data-testid=player-bar-top]")
        bottom = self.page.locator("[data-testid=player-bar-bottom]")
        self.assertIn("José Raúl Capablanca", top.inner_text())
        self.assertIn("Richard Réti", bottom.inner_text())
        self.assertEqual(top.locator("[data-testid=player-bar-black]").count(), 1)
        self.assertEqual(bottom.locator("[data-testid=player-bar-white]").count(), 1)
        self.page.click("[data-testid=btn-flip]")
        self.assertIn("Richard Réti", top.inner_text())
        self.assertIn("José Raúl Capablanca", bottom.inner_text())
        self.assertEqual(top.locator("[data-testid=player-bar-white]").count(), 1)
        self.assertEqual(bottom.locator("[data-testid=player-bar-black]").count(), 1)

    def test_historical_game_metadata_and_player_links(self) -> None:
        self.page.goto(self.base + "#/game/polgar-kasparov-moscow2002", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game][data-game='polgar-kasparov-moscow2002']")
        header = self.page.locator("[data-testid=game-header]")
        self.assertEqual(header.locator("[data-testid=meta-white]").inner_text(), "Judit Polgár")
        self.assertEqual(header.locator("[data-testid=meta-black]").inner_text(), "Garry Kasparov")
        self.assertEqual(header.locator("[data-testid=meta-event]").inner_text(), "Russia vs. Rest of the World")
        self.assertEqual(header.locator("[data-testid=meta-site]").inner_text(), "Moscow")
        self.assertEqual(header.locator("[data-testid=meta-date]").inner_text(), "September 9, 2002")
        self.assertEqual(header.locator("[data-testid=meta-round]").inner_text(), "5")
        self.assertEqual(header.locator("[data-testid=meta-result]").inner_text(), "1–0")
        self.assertIn("C67", header.locator("[data-testid=meta-eco]").inner_text())
        self.assertIn("PGN Mentor (pgnmentor.com)", header.locator("[data-testid=meta-provenance]").inner_text())
        self.assertIn("players/PolgarJ.zip -> PolgarJ.pgn", header.locator("[data-testid=meta-provenance]").inner_text())
        self.assertIn("2026-12-25", header.locator("[data-testid=meta-provenance]").inner_text())
        self.assertGreater(self.page.locator("[data-testid=move-list] .move-btn").count(), 0)
        self.assertIn("Judit Polgár", self.page.locator("[data-testid=player-bar-bottom]").inner_text())
        self.assertIn("Garry Kasparov", self.page.locator("[data-testid=player-bar-top]").inner_text())
        self.assertIn("GM", self.page.locator("[data-testid=player-bar-bottom]").inner_text())
        self.assertIn("2681", self.page.locator("[data-testid=player-bar-bottom]").inner_text())
        self.assertIn("2838", self.page.locator("[data-testid=player-bar-top]").inner_text())
        self.page.click("[data-testid=player-name-white]")
        self.page.wait_for_selector("[data-article='judit-polgar']")

        self.page.goto(self.base + "#/game/reti-capablanca-ny1924", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game][data-game='reti-capablanca-ny1924']")
        reti = self.page.locator("[data-testid=game-header]")
        self.assertEqual(reti.locator("[data-testid=meta-white]").inner_text(), "Richard Réti")
        self.assertEqual(reti.locator("[data-testid=meta-black]").inner_text(), "José Raúl Capablanca")
        self.assertEqual(reti.locator("[data-testid=meta-event]").inner_text(), "New York 1924")
        self.assertEqual(reti.locator("[data-testid=meta-site]").inner_text(), "Hotel Alamac (New York)")
        self.assertIn("1924", reti.locator("[data-testid=meta-date]").inner_text())
        self.assertEqual(reti.locator("[data-testid=meta-round]").inner_text(), "5")
        self.assertIn("A15", reti.locator("[data-testid=meta-eco]").inner_text())
        self.assertIn("events/NewYork1924.pgn", reti.locator("[data-testid=meta-provenance]").inner_text())
        self.assertGreater(self.page.locator("[data-testid=move-list] .move-btn").count(), 0)

        self.page.goto(self.base + "#/game/polgar-spassky-budapest1993", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=game][data-game='polgar-spassky-budapest1993']")
        spassky = self.page.locator("[data-testid=player-name-black]")
        self.assertEqual(spassky.inner_text(), "Boris Spassky")
        self.assertEqual(spassky.evaluate("el => el.tagName"), "A")
        self.assertEqual(spassky.get_attribute("href"), "#/article/boris-spassky")
        self.assertIn("1993", self.page.locator("[data-testid=meta-date]").inner_text())

    def test_two_column_scoresheet_jumps_to_ply(self) -> None:
        self.open_replay_game()
        sheet = self.page.locator("[data-testid=move-list] table.scoresheet")
        self.assertTrue(sheet.is_visible())
        headers = [text.strip() for text in sheet.locator("thead th").all_inner_texts()]
        self.assertEqual(headers, ["#", "White", "Black"])
        self.assertEqual(sheet.locator("thead th").first.get_attribute("aria-label"), "Move number")
        self.assertEqual(self.page.locator("[data-testid=game-status-line]").inner_text(), "Starting position")
        self.page.click("[data-testid=move-ply-6]")
        self.assertTrue(self.page.locator("[data-testid=move-ply-6].is-active").is_visible())
        self.assertEqual(self.page.locator("[data-testid=game-status-line]").inner_text(), "Ply 6 · 3…Bg7 · White to move")
        self.assertEqual(self.page.locator("[data-square='f8'].last-from").count(), 1)
        self.assertEqual(self.page.locator("[data-square='g7'].last-to").count(), 1)

    def test_play_pause_advances_moves(self) -> None:
        self.open_replay_game()
        play = self.page.locator("[data-testid=btn-play]")
        self.assertEqual(play.inner_text(), "Play")
        play.click()
        self.assertEqual(play.inner_text(), "Pause")
        self.page.wait_for_selector("[data-testid=move-ply-1].is-active", timeout=2500)
        play.click()
        self.assertEqual(self.page.locator("[data-testid=btn-play]").inner_text(), "Play")
        paused_ply = self.page.locator(".move-btn.is-active").get_attribute("data-ply")
        self.page.wait_for_timeout(900)
        self.assertEqual(self.page.locator(".move-btn.is-active").get_attribute("data-ply"), paused_ply)

    def test_bibliography_source_page(self) -> None:
        self.page.click("#btn-library")
        self.page.click("[data-testid=open-bibliography]")
        self.page.wait_for_selector("[data-view=bibliography]")
        self.page.click("text=IM-02")
        self.page.wait_for_selector("[data-view=source]")
        self.assertTrue(self.page.locator("text=Przemysław Jahr").first.is_visible())
        self.assertTrue(self.page.locator("text=CC BY-SA 3.0").first.is_visible())


if __name__ == "__main__":
    unittest.main()
