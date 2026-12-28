import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

try:
    from playwright_support import HAS_PLAYWRIGHT, sync_playwright
except ImportError:
    from tests.playwright_support import HAS_PLAYWRIGHT, sync_playwright

from chessopedia.db import connect, rebuild_database, search
from chessopedia.integrity import (
    IntegrityError,
    backup_store,
    normalize_preferences,
    preferences_checksum,
    restore_store,
    sqlite_integrity_ok,
    validate_backup,
)
from chessopedia.paths import resolve_runtime_root
from chessopedia.server import serve
from chessopedia.storage import sha256_file

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CSP = (
    "default-src 'self'; img-src 'self' data:; media-src 'self'; style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'"
)


def _json_request(port: int, method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
    conn = HTTPConnection("127.0.0.1", port, timeout=12)
    try:
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        return response.status, json.loads(raw.decode("utf-8"))
    finally:
        conn.close()


class WalSafeBackupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "store"
        self.backups = Path(self.tmp.name) / "backups"
        shutil.copytree(DATA / "assets", self.store / "assets")
        shutil.copy2(DATA / "manifest.json", self.store / "manifest.json")
        shutil.copy2(DATA / "seed.json", self.store / "seed.json")
        rebuild_database(self.store / "chessopedia.sqlite", self.store / "seed.json").close()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_wal_safe_backup_verifies_checksums_integrity_and_preferences(self) -> None:
        live = connect(self.store / "chessopedia.sqlite")
        live.execute("CREATE TABLE IF NOT EXISTS wal_probe (id INTEGER PRIMARY KEY, note TEXT)")
        live.execute("INSERT INTO wal_probe(note) VALUES ('uncheckpointed-wal-write')")
        live.commit()
        wal_path = Path(str(self.store / "chessopedia.sqlite") + "-wal")
        self.assertTrue(wal_path.is_file(), "expected a live WAL file before backup")

        prefs = {
            "chessopedia-text": "large",
            "chessopedia-board-theme": "walnut",
            "chessopedia-piece-set": "editorial",
            "chessopedia-board-size": "412",
        }
        backup = backup_store(self.store, self.backups, preferences=prefs)
        live.close()

        meta = validate_backup(backup)
        self.assertEqual(meta["schema_version"], 3)
        self.assertEqual(meta["app_version"], "0.7.2-wave12")
        self.assertTrue(meta["created_at"])
        self.assertEqual(meta["preferences"], prefs)
        self.assertIn("chessopedia.sqlite", meta["files"])
        self.assertIn("manifest.json", meta["files"])
        asset_keys = [key for key in meta["files"] if key.startswith("assets/")]
        self.assertTrue(asset_keys)
        for relative, record in meta["files"].items():
            path = backup / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(record["sha256"], sha256_file(path))
            self.assertEqual(record["bytes"], path.stat().st_size)
        self.assertTrue(sqlite_integrity_ok(backup / "chessopedia.sqlite"))
        self.assertEqual(meta["preferences_sha256"], preferences_checksum(prefs))

        restored = sqlite3.connect(str(backup / "chessopedia.sqlite"))
        try:
            row = restored.execute("SELECT note FROM wal_probe").fetchone()
        finally:
            restored.close()
        self.assertEqual(row[0], "uncheckpointed-wal-write")

        source = (ROOT / "chessopedia" / "integrity.py").read_text(encoding="utf-8")
        self.assertIn("source.backup(dest)", source)
        self.assertNotIn("shutil.copy2(db_path", source)

    def test_failed_backup_cleans_partial_directory(self) -> None:
        missing = Path(self.tmp.name) / "missing-store"
        missing.mkdir()
        with self.assertRaises(Exception):
            backup_store(missing, self.backups)
        leftovers = list(self.backups.glob("backup-*")) if self.backups.exists() else []
        self.assertEqual(leftovers, [])


class RestoreSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "store"
        self.backups = Path(self.tmp.name) / "backups"
        shutil.copytree(DATA / "assets", self.store / "assets")
        shutil.copy2(DATA / "manifest.json", self.store / "manifest.json")
        shutil.copy2(DATA / "seed.json", self.store / "seed.json")
        rebuild_database(self.store / "chessopedia.sqlite", self.store / "seed.json").close()
        self.live_asset = self.store / "assets" / "im-02-judit-polgar-2013.jpg"
        self.live_asset_bytes = self.live_asset.read_bytes()
        conn = connect(self.store / "chessopedia.sqlite")
        try:
            self.live_hits = search(conn, "Polgar")
        finally:
            conn.close()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _assert_live_store_intact(self) -> None:
        self.assertTrue(self.live_asset.is_file())
        self.assertEqual(self.live_asset.read_bytes(), self.live_asset_bytes)
        self.assertTrue(sqlite_integrity_ok(self.store / "chessopedia.sqlite"))
        conn = connect(self.store / "chessopedia.sqlite")
        try:
            hits = search(conn, "Polgar")
        finally:
            conn.close()
        self.assertTrue(any(row["title"] == "Judit Polgár" for row in hits))
        self.assertEqual(len(hits), len(self.live_hits))

    def test_restore_round_trip_returns_preferences(self) -> None:
        prefs = {
            "chessopedia-text": "large",
            "chessopedia-board-theme": "slate",
            "chessopedia-piece-set": "bold",
            "chessopedia-board-size": "360",
        }
        backup = backup_store(self.store, self.backups, preferences=prefs)
        self.live_asset.unlink()
        restored = restore_store(backup, self.store)
        self.assertEqual(restored, prefs)
        self.assertTrue(self.live_asset.is_file())
        self._assert_live_store_intact()

    def test_corrupt_backup_is_rejected_and_live_store_stays_intact(self) -> None:
        backup = backup_store(self.store, self.backups)
        target = backup / "assets" / "im-01-tartakower-edward-lasker.jpg"
        target.write_bytes(target.read_bytes() + b"tamper")
        with self.assertRaises(IntegrityError):
            restore_store(backup, self.store)
        self._assert_live_store_intact()

        backup = backup_store(self.store, self.backups)
        sqlite_path = backup / "chessopedia.sqlite"
        sqlite_path.write_bytes(b"this is not a sqlite database")
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["files"]["chessopedia.sqlite"] = {
            "sha256": sha256_file(sqlite_path),
            "bytes": sqlite_path.stat().st_size,
        }
        (backup / "backup.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        with self.assertRaises(IntegrityError):
            validate_backup(backup)
        with self.assertRaises(IntegrityError):
            restore_store(backup, self.store)
        self._assert_live_store_intact()

    def test_wrong_schema_version_is_rejected_and_live_store_stays_intact(self) -> None:
        backup = backup_store(self.store, self.backups)
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["schema_version"] = 99
        (backup / "backup.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        with self.assertRaises(IntegrityError) as raised:
            validate_backup(backup)
        self.assertIn("unsupported backup schema_version", str(raised.exception))
        with self.assertRaises(IntegrityError):
            restore_store(backup, self.store)
        self._assert_live_store_intact()


class RuntimeIsolationAndStartupTests(unittest.TestCase):
    def test_chessopedia_data_dir_isolates_writable_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["CHESSOPEDIA_DATA_DIR"] = tmp
            env.pop("CHESSOPEDIA_PACKAGED", None)
            script = (
                "from chessopedia.server import ensure_runtime, runtime_root, db_path, backups_root\n"
                "ensure_runtime()\n"
                "print(runtime_root())\n"
                "print(db_path())\n"
                "print(backups_root())\n"
            )
            output = subprocess.check_output(
                [sys.executable, "-c", script],
                cwd=ROOT,
                env=env,
                text=True,
            )
            lines = [line.strip() for line in output.splitlines() if line.strip()]
            self.assertEqual(Path(lines[0]), Path(tmp).resolve())
            self.assertTrue(Path(lines[1]).is_file())
            self.assertTrue(str(Path(lines[1])).startswith(str(Path(tmp).resolve())))
            self.assertFalse(str(Path(lines[1])).startswith(str((ROOT / "data" / "runtime").resolve())))

    def test_packaged_defaults_do_not_use_bundle_resources(self) -> None:
        previous = os.environ.get("CHESSOPEDIA_DATA_DIR")
        packaged = os.environ.get("CHESSOPEDIA_PACKAGED")
        try:
            os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
            os.environ["CHESSOPEDIA_PACKAGED"] = "1"
            runtime = resolve_runtime_root(DATA)
            self.assertNotEqual(runtime, (DATA / "runtime").resolve())
            self.assertNotIn(".app/Contents/Resources", str(runtime))
        finally:
            if previous is None:
                os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
            else:
                os.environ["CHESSOPEDIA_DATA_DIR"] = previous
            if packaged is None:
                os.environ.pop("CHESSOPEDIA_PACKAGED", None)
            else:
                os.environ["CHESSOPEDIA_PACKAGED"] = packaged

    def test_ensure_runtime_detects_corrupt_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["CHESSOPEDIA_DATA_DIR"] = tmp
            Path(tmp, "chessopedia.sqlite").write_bytes(b"corrupt-runtime-db")
            script = (
                "from chessopedia.server import ensure_runtime, recovery_mode, health_payload\n"
                "ensure_runtime()\n"
                "print('recovery' if recovery_mode() else 'healthy')\n"
                "print(health_payload())\n"
            )
            completed = subprocess.run(
                [sys.executable, "-c", script],
                cwd=ROOT,
                env=env,
                text=True,
                capture_output=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("recovery", completed.stdout)
            self.assertIn("recovery_mode", completed.stdout)
            self.assertIn("True", completed.stdout)


class BackupRestoreApiTests(unittest.TestCase):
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

    def test_backup_list_restore_and_preferences_round_trip(self) -> None:
        prefs = {
            "chessopedia-text": "large",
            "chessopedia-board-theme": "walnut",
            "chessopedia-piece-set": "classic",
            "chessopedia-board-size": "400",
        }
        status, payload = _json_request(self.port, "POST", "/api/backup", {"preferences": prefs})
        self.assertEqual(status, 200, payload)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["verified"])
        backup_id = payload["backup"]

        status, listing = _json_request(self.port, "GET", "/api/backups")
        self.assertEqual(status, 200, listing)
        ids = [row["id"] for row in listing["backups"]]
        self.assertIn(backup_id, ids)
        match = next(row for row in listing["backups"] if row["id"] == backup_id)
        self.assertEqual(match["schema_version"], 3)
        self.assertTrue(match["verified"])
        self.assertTrue(match["timestamp"])

        status, restored = _json_request(self.port, "POST", "/api/restore", {"backup_id": backup_id})
        self.assertEqual(status, 200, restored)
        self.assertTrue(restored["ok"])
        self.assertEqual(restored["preferences"], prefs)

        status, health = _json_request(self.port, "GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(health["ok"])

    def test_http_restore_rejects_corrupt_and_wrong_version_backups(self) -> None:
        status, payload = _json_request(self.port, "POST", "/api/backup", {"preferences": {}})
        self.assertEqual(status, 200, payload)
        backup_id = payload["backup"]
        from chessopedia.server import backups_root, db_path

        backup_dir = backups_root() / backup_id
        live_db = db_path()
        asset = DATA / "assets" / "im-02-judit-polgar-2013.jpg"
        asset_bytes = asset.read_bytes()
        status, search_before = _json_request(self.port, "GET", "/api/search?q=Polgar")
        self.assertEqual(status, 200, search_before)

        target = backup_dir / "manifest.json"
        target.write_bytes(target.read_bytes() + b"\n")
        status, rejected = _json_request(self.port, "POST", "/api/restore", {"backup_id": backup_id})
        self.assertEqual(status, 400, rejected)
        self.assertFalse(rejected.get("ok", True))
        self.assertEqual(asset.read_bytes(), asset_bytes)
        self.assertTrue(sqlite_integrity_ok(live_db))
        status, search_after = _json_request(self.port, "GET", "/api/search?q=Polgar")
        self.assertEqual(status, 200, search_after)
        self.assertEqual(
            [row["title"] for row in search_after["results"]],
            [row["title"] for row in search_before["results"]],
        )

        status, payload = _json_request(self.port, "POST", "/api/backup", {"preferences": {}})
        self.assertEqual(status, 200, payload)
        backup_dir = backups_root() / payload["backup"]
        meta = json.loads((backup_dir / "backup.json").read_text(encoding="utf-8"))
        meta["schema_version"] = 42
        (backup_dir / "backup.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        status, rejected = _json_request(
            self.port, "POST", "/api/restore", {"backup_id": payload["backup"]}
        )
        self.assertEqual(status, 400, rejected)
        self.assertIn("schema_version", rejected["error"])
        self.assertTrue(sqlite_integrity_ok(live_db))
        status, search_after = _json_request(self.port, "GET", "/api/search?q=Polgar")
        self.assertEqual(status, 200, search_after)
        self.assertTrue(any(row["title"] == "Judit Polgár" for row in search_after["results"]))

    def test_restore_rejects_backup_id_path_traversal(self) -> None:
        for backup_id in ("../etc", "..\\windows", "backup/../secret", "foo/bar", "/tmp/backup", "backup-1/../../x"):
            status, rejected = _json_request(self.port, "POST", "/api/restore", {"backup_id": backup_id})
            self.assertEqual(status, 400, (backup_id, rejected))
            self.assertIn("path rejected", rejected.get("error", ""))


class QaSurfaceTests(unittest.TestCase):
    def test_index_csp_and_offline_shell_markers(self) -> None:
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'http-equiv="Content-Security-Policy" content="{CSP}"', html)
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('target="_blank" rel="noopener noreferrer"', js)
        self.assertNotIn("Open the verified Stage 1 score", js)
        self.assertNotIn("Archival place index for Stage 1", js)
        articles = (ROOT / "data" / "content" / "articles.json").read_text(encoding="utf-8")
        judit = json.loads(articles)
        article = next(item for item in judit["articles"] if item["slug"] == "judit-polgar")
        blob = json.dumps(article)
        self.assertNotIn("Stage 0", blob)
        self.assertNotIn("Stage 1", blob)
        bibliography = json.loads((ROOT / "data" / "content" / "bibliography.json").read_text(encoding="utf-8"))
        gm01 = next(item for item in bibliography["sources"] if item["id"] == "GM-01")
        self.assertNotIn("no raw PGN has been imported", gm01["status"])
        self.assertIn("Six verified PGN Mentor scores", gm01["status"])
        config = json.loads((ROOT / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8"))
        self.assertEqual(config["bundle"]["macOS"]["minimumSystemVersion"], "12.0")
        script = (ROOT / "scripts" / "build-macos.sh").read_text(encoding="utf-8")
        self.assertNotIn("Installing the Tauri 2 CLI locally", script)
        self.assertIn("will not download it", script)
        self.assertIn("SHA-256", script)
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("state.backupListRequest", js)
        self.assertNotIn("window.confirm", js)
        self.assertNotIn("No Stage 0 entry exists", js)
        self.assertNotIn("Six Stage 1 historical games", js)
        macos = (ROOT / "docs" / "MACOS-DESKTOP.md").read_text(encoding="utf-8")
        self.assertIn("~/Library/Application Support/org.chessopedia.desktop", macos)
        self.assertNotIn("~/Library/Application Support/Chessopedia", macos)
        self.assertIn("ad-hoc signing", macos)
        self.assertIn("sidecar", macos)
        main_rs = (ROOT / "src-tauri" / "src" / "main.rs").read_text(encoding="utf-8")
        self.assertNotIn('.expect("error while building Chessopedia desktop shell")', main_rs)

    def test_large_text_source_column_is_widened(self) -> None:
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn('html[data-text="large"] .game-header > div', css)
        self.assertIn("5.2rem minmax(0, 1fr)", css)


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright not installed")
class QaBrowserTests(unittest.TestCase):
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

    def test_article_toolbar_context_and_initial_toc_highlight(self) -> None:
        self.page.goto(self.base + "#/article/judit-polgar", wait_until="networkidle")
        self.page.wait_for_selector("[data-article='judit-polgar']")
        self.assertEqual(self.page.locator("#btn-index").get_attribute("aria-current"), "page")
        context = self.page.locator("[data-testid=article-context]")
        self.assertTrue(context.is_visible())
        self.assertIn("A–Z Index", context.inner_text())
        self.assertIn("Judit Polgár", context.inner_text())
        first = self.page.locator("[data-testid=article-contents] ol a").first
        self.assertEqual(first.get_attribute("aria-current"), "true")
        self.assertIn("is-active", first.get_attribute("class") or "")
        highlight = first.evaluate(
            """el => {
              const style = getComputedStyle(el);
              return { background: style.backgroundColor, shadow: style.boxShadow };
            }"""
        )
        self.assertNotEqual(highlight["background"], "rgba(0, 0, 0, 0)")
        self.assertIn("rgb", highlight["shadow"])

    def test_library_restore_controls_and_safe_external_links(self) -> None:
        self.page.goto(self.base + "#/library", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=library]")
        self.assertTrue(self.page.locator("[data-testid=create-local-backup]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=restore-backup-select]").is_visible())
        self.assertTrue(self.page.locator("[data-testid=restore-local-backup]").is_visible())
        self.assertIn("Restore from Backup", self.page.locator("[data-view=library]").inner_text())
        gm01 = self.page.locator("[data-testid=library-source-GM-01]")
        self.assertTrue(gm01.is_visible())

        self.page.goto(self.base + "#/source/pl-01", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=source]")
        link = self.page.locator("[data-view=source] a[target='_blank']")
        self.assertTrue(link.is_visible())
        self.assertEqual(link.get_attribute("rel"), "noopener noreferrer")
        self.assertTrue((link.get_attribute("href") or "").startswith("https://"))

    def test_home_featured_game_and_atlas_copy_are_plain_language(self) -> None:
        featured = self.page.locator("[data-testid=home-featured-game]")
        self.assertIn("Open the verified score in the Game Archive.", featured.inner_text())
        self.assertNotIn("Stage 1", featured.inner_text())
        self.page.goto(self.base + "#/atlas", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=atlas]")
        atlas = self.page.locator("[data-view=atlas]").inner_text()
        self.assertNotIn("Stage 0", atlas)
        self.assertNotIn("Stage 1", atlas)
        self.assertIn("playing room", atlas)
        self.assertIn("UNVERIFIED / INCOMPLETE", atlas)
        self.page.goto(self.base + "#/article/judit-polgar", wait_until="networkidle")
        overview = self.page.locator("#overview").inner_text()
        career = self.page.locator("#record-breaking-grandmaster-title-and-peak-career").inner_text()
        self.assertNotIn("Stage 0", overview)
        self.assertNotIn("Stage 1", overview)
        self.assertNotIn("Stage 0", career)
        self.assertNotIn("Stage 1", career)
        self.assertIn("Judit Polgár", overview)

    def test_create_backup_selects_new_dropdown_id(self) -> None:
        self.page.goto(self.base + "#/library", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=library]")
        self.page.click("[data-testid=create-local-backup]")
        self.page.wait_for_function(
            """() => {
              const status = document.querySelector('[data-testid=backup-status]');
              return status && !status.hidden && status.textContent.includes('Local backup saved as ');
            }"""
        )
        status = self.page.locator("[data-testid=backup-status]").inner_text()
        created = status.replace("Local backup saved as ", "").rstrip(".")
        self.page.wait_for_function(
            """(created) => document.querySelector('[data-testid=restore-backup-select]').value === created""",
            arg=created,
        )
        selected = self.page.locator("[data-testid=restore-backup-select]").input_value()
        self.assertEqual(selected, created)

    def test_restore_modal_and_preference_allowlist(self) -> None:
        self.page.goto(self.base + "#/library", wait_until="networkidle")
        self.page.wait_for_selector("[data-view=library]")
        self.page.evaluate(
            """() => {
              localStorage.setItem('chessopedia-text', 'large');
              localStorage.setItem('chessopedia-board-theme', 'walnut');
              localStorage.setItem('chessopedia-piece-set', 'bold');
              localStorage.setItem('chessopedia-board-size', '400');
            }"""
        )
        status, payload = _json_request(
            self.port,
            "POST",
            "/api/backup",
            {
                "preferences": {
                    "chessopedia-text": "giant",
                    "chessopedia-board-theme": "neon",
                    "chessopedia-piece-set": "pixel",
                    "chessopedia-board-size": "12",
                }
            },
        )
        self.assertEqual(status, 200, payload)
        self.page.reload(wait_until="networkidle")
        self.page.wait_for_selector("[data-view=library]")
        self.page.select_option("[data-testid=restore-backup-select]", payload["backup"])
        self.page.click("[data-testid=restore-local-backup]")
        modal = self.page.locator("[data-testid=restore-confirm]")
        modal.wait_for(state="visible")
        self.assertEqual(modal.locator("[role=dialog]").get_attribute("aria-modal"), "true")
        self.assertEqual(self.page.evaluate("() => document.activeElement.dataset.testid"), "restore-confirm-cancel")
        self.assertTrue(self.page.evaluate("() => document.querySelector('#app').hasAttribute('inert')"))
        self.page.keyboard.press("Tab")
        self.assertEqual(self.page.evaluate("() => document.activeElement.dataset.testid"), "restore-confirm-accept")
        self.page.keyboard.press("Tab")
        self.assertEqual(self.page.evaluate("() => document.activeElement.dataset.testid"), "restore-confirm-cancel")
        self.page.keyboard.press("Shift+Tab")
        self.assertEqual(self.page.evaluate("() => document.activeElement.dataset.testid"), "restore-confirm-accept")
        self.page.evaluate(
            """() => {
              document.querySelector('#app').removeAttribute('inert');
              document.getElementById('btn-home').focus();
            }"""
        )
        self.page.keyboard.press("Tab")
        self.assertEqual(self.page.evaluate("() => document.activeElement.dataset.testid"), "restore-confirm-accept")
        self.page.evaluate(
            """() => {
              document.querySelector('#app').removeAttribute('inert');
              document.getElementById('btn-home').focus();
            }"""
        )
        self.page.keyboard.press("Shift+Tab")
        self.assertEqual(self.page.evaluate("() => document.activeElement.dataset.testid"), "restore-confirm-cancel")
        self.page.keyboard.press("?")
        self.assertTrue(self.page.locator("#shortcut-help").is_hidden())
        self.page.keyboard.press("/")
        self.assertNotEqual(self.page.evaluate("() => document.activeElement.id"), "search-field")
        self.page.keyboard.press("Escape")
        modal.wait_for(state="hidden")
        self.assertFalse(self.page.evaluate("() => document.querySelector('#app').hasAttribute('inert')"))
        self.assertEqual(self.page.evaluate("() => document.activeElement.dataset.testid"), "restore-local-backup")
        self.page.click("[data-testid=restore-local-backup]")
        modal.wait_for(state="visible")
        self.page.click("[data-testid=restore-confirm-accept]")
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_selector("[data-view=library]")
        stored = self.page.evaluate(
            """() => ({
              text: localStorage.getItem('chessopedia-text'),
              theme: localStorage.getItem('chessopedia-board-theme'),
              pieces: localStorage.getItem('chessopedia-piece-set'),
              size: localStorage.getItem('chessopedia-board-size'),
            })"""
        )
        self.assertEqual(stored["text"], "large")
        self.assertEqual(stored["theme"], "walnut")
        self.assertEqual(stored["pieces"], "bold")
        self.assertEqual(stored["size"], "400")


class RecoveryModeApiTests(unittest.TestCase):
    def test_corrupt_sqlite_boots_recovery_and_restores(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["CHESSOPEDIA_DATA_DIR"] = tmp
            script = r"""
import json
from http.client import HTTPConnection
from chessopedia.integrity import backup_runtime_store
from chessopedia.server import serve, ensure_runtime, runtime_root, backups_root, DATA_ROOT
from pathlib import Path

ensure_runtime()
backup_root = backups_root()
backup_root.mkdir(parents=True, exist_ok=True)
dest = backup_runtime_store(DATA_ROOT, runtime_root(), backup_root, preferences={"chessopedia-text": "large"})
db = Path(runtime_root() / "chessopedia.sqlite")
db.write_bytes(b"corrupt-runtime-db")
for suffix in ("-wal", "-shm"):
    sidecar = Path(str(db) + suffix)
    if sidecar.exists():
        sidecar.unlink()
httpd = serve("127.0.0.1", 0)
port = httpd.server_address[1]
print(json.dumps({"port": port, "backup": dest.name}), flush=True)
httpd.serve_forever()
"""
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                cwd=ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            try:
                self.assertIsNotNone(proc.stdout)
                ready = proc.stdout.readline()
                if not ready:
                    err = proc.stderr.read() if proc.stderr else ""
                    self.fail(f"recovery server produced no startup line: {err}")
                info = json.loads(ready)
                port = int(info["port"])
                status, health = _json_request(port, "GET", "/api/health")
                self.assertEqual(status, 200, health)
                self.assertTrue(health["ok"])
                self.assertTrue(health["recovery_mode"])
                self.assertIn("integrity check", health["message"])
                status, listing = _json_request(port, "GET", "/api/backups")
                self.assertEqual(status, 200, listing)
                self.assertTrue(any(row["id"] == info["backup"] for row in listing["backups"]))
                status, restored = _json_request(port, "POST", "/api/restore", {"backup_id": info["backup"]})
                self.assertEqual(status, 200, restored)
                self.assertTrue(restored["ok"])
                status, health_after = _json_request(port, "GET", "/api/health")
                self.assertEqual(status, 200, health_after)
                self.assertFalse(health_after["recovery_mode"])
                status, search = _json_request(port, "GET", "/api/search?q=Polgar")
                self.assertEqual(status, 200, search)
                self.assertTrue(any(row["title"] == "Judit Polgár" for row in search["results"]))
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()

    def test_failed_restore_rollback_clears_recovery_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["CHESSOPEDIA_DATA_DIR"] = tmp
            script = r"""
import json
from chessopedia.integrity import backup_runtime_store, sha256_file
from chessopedia.server import serve, ensure_runtime, runtime_root, backups_root, DATA_ROOT
from pathlib import Path

ensure_runtime()
backup_root = backups_root()
backup_root.mkdir(parents=True, exist_ok=True)
dest = backup_runtime_store(DATA_ROOT, runtime_root(), backup_root, preferences={"chessopedia-text": "large"})
asset = next((dest / "assets").glob("*.jpg"))
asset.write_bytes(b"tampered-restored-asset")
meta_path = dest / "backup.json"
meta = json.loads(meta_path.read_text(encoding="utf-8"))
rel = "assets/" + asset.name
meta["files"][rel] = {"sha256": sha256_file(asset), "bytes": asset.stat().st_size}
meta["files"].pop("manifest.json", None)
(dest / "manifest.json").unlink()
meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
httpd = serve("127.0.0.1", 0)
print(json.dumps({"port": httpd.server_address[1], "backup": dest.name}), flush=True)
httpd.serve_forever()
"""
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                cwd=ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            try:
                ready = proc.stdout.readline() if proc.stdout else ""
                if not ready:
                    err = proc.stderr.read() if proc.stderr else ""
                    self.fail(f"rollback recovery server produced no startup line: {err}")
                info = json.loads(ready)
                port = int(info["port"])
                status, search_before = _json_request(port, "GET", "/api/search?q=Polgar")
                self.assertEqual(status, 200, search_before)
                status, restored = _json_request(port, "POST", "/api/restore", {"backup_id": info["backup"]})
                self.assertEqual(status, 400, restored)
                self.assertFalse(restored.get("ok", True))
                status, health = _json_request(port, "GET", "/api/health")
                self.assertEqual(status, 200, health)
                self.assertTrue(health["ok"])
                self.assertFalse(health["recovery_mode"])
                status, search_after = _json_request(port, "GET", "/api/search?q=Polgar")
                self.assertEqual(status, 200, search_after)
                self.assertTrue(any(row["title"] == "Judit Polgár" for row in search_after["results"]))
                status, entries = _json_request(port, "GET", "/api/entries")
                self.assertEqual(status, 200, entries)
                self.assertTrue(entries.get("entries"))
                live_db = Path(tmp) / "chessopedia.sqlite"
                self.assertTrue(sqlite_integrity_ok(live_db))
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()


class PreferenceAllowlistTests(unittest.TestCase):
    def test_normalize_preferences_drops_invalid_values(self) -> None:
        cleaned = normalize_preferences(
            {
                "chessopedia-text": "giant",
                "chessopedia-board-theme": "neon",
                "chessopedia-piece-set": "pixel",
                "chessopedia-board-size": "12",
                "extra": "ignored",
            }
        )
        self.assertEqual(cleaned, {})
        valid = normalize_preferences(
            {
                "chessopedia-text": "large",
                "chessopedia-board-theme": "walnut",
                "chessopedia-piece-set": "bold",
                "chessopedia-board-size": 400,
            }
        )
        self.assertEqual(
            valid,
            {
                "chessopedia-text": "large",
                "chessopedia-board-theme": "walnut",
                "chessopedia-piece-set": "bold",
                "chessopedia-board-size": "400",
            },
        )

    def test_direct_backup_post_drops_invalid_preferences(self) -> None:
        httpd = serve("127.0.0.1", 0)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            status, payload = _json_request(
                port,
                "POST",
                "/api/backup",
                {
                    "preferences": {
                        "chessopedia-text": "giant",
                        "chessopedia-board-theme": "neon",
                        "chessopedia-piece-set": "pixel",
                        "chessopedia-board-size": "999",
                    }
                },
            )
            self.assertEqual(status, 200, payload)
            backup_dir = Path(resolve_runtime_root(DATA)) / "backups" / payload["backup"]
            meta = json.loads((backup_dir / "backup.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["schema_version"], 3)
            self.assertEqual(meta["preferences"], {})
            self.assertEqual(meta["preferences_sha256"], preferences_checksum({}))
        finally:
            httpd.shutdown()
            httpd.server_close()


class BackupSchemaVersionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "store"
        self.backups = Path(self.tmp.name) / "backups"
        shutil.copytree(DATA / "assets", self.store / "assets")
        shutil.copy2(DATA / "manifest.json", self.store / "manifest.json")
        shutil.copy2(DATA / "seed.json", self.store / "seed.json")
        rebuild_database(self.store / "chessopedia.sqlite", self.store / "seed.json").close()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _write_meta(self, backup: Path, meta: dict) -> None:
        (backup / "backup.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    def test_legacy_schema_v1_without_preferences_checksum_is_accepted(self) -> None:
        backup = backup_store(
            self.store,
            self.backups,
            preferences={"chessopedia-text": "large", "chessopedia-board-theme": "slate"},
        )
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["schema_version"] = 1
        meta.pop("preferences_sha256", None)
        self._write_meta(backup, meta)
        validated = validate_backup(backup)
        self.assertEqual(validated["schema_version"], 1)
        self.assertEqual(validated["preferences"]["chessopedia-text"], "large")

    def test_legacy_schema_v1_with_tampered_preferences_checksum_is_rejected(self) -> None:
        backup = backup_store(
            self.store,
            self.backups,
            preferences={"chessopedia-text": "large", "chessopedia-board-theme": "slate"},
        )
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["schema_version"] = 1
        meta["preferences"]["chessopedia-text"] = "normal"
        self._write_meta(backup, meta)
        with self.assertRaises(IntegrityError) as raised:
            validate_backup(backup)
        self.assertIn("preferences checksum mismatch", str(raised.exception))

    def test_schema_v2_valid_backup_is_accepted(self) -> None:
        backup = backup_store(
            self.store,
            self.backups,
            preferences={"chessopedia-text": "normal", "chessopedia-board-size": "328"},
        )
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["schema_version"] = 2
        self._write_meta(backup, meta)
        validated = validate_backup(backup)
        self.assertEqual(validated["schema_version"], 2)
        self.assertTrue(validated["preferences_sha256"])

    def test_schema_v3_valid_backup_is_accepted(self) -> None:
        backup = backup_store(
            self.store,
            self.backups,
            preferences={"chessopedia-text": "normal", "chessopedia-board-size": "328"},
        )
        validated = validate_backup(backup)
        self.assertEqual(validated["schema_version"], 3)
        self.assertTrue(validated["preferences_sha256"])

    def test_schema_v2_tampered_preferences_are_rejected(self) -> None:
        backup = backup_store(
            self.store,
            self.backups,
            preferences={"chessopedia-text": "large"},
        )
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["preferences"]["chessopedia-text"] = "normal"
        self._write_meta(backup, meta)
        with self.assertRaises(IntegrityError) as raised:
            validate_backup(backup)
        self.assertIn("preferences checksum mismatch", str(raised.exception))

    def test_unsupported_schema_version_is_rejected(self) -> None:
        backup = backup_store(self.store, self.backups)
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["schema_version"] = 4
        self._write_meta(backup, meta)
        with self.assertRaises(IntegrityError) as raised:
            validate_backup(backup)
        self.assertIn("unsupported backup schema_version", str(raised.exception))


class AssetRecoveryAndRestoreRollbackTests(unittest.TestCase):
    def test_startup_asset_mismatch_enters_recovery_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = os.environ.copy()
            env["CHESSOPEDIA_DATA_DIR"] = tmp
            script = r"""
import json
import shutil
from pathlib import Path
from chessopedia.server import serve, ensure_runtime, runtime_root, DATA_ROOT

ensure_runtime()
runtime = runtime_root()
shutil.copy2(DATA_ROOT / "manifest.json", runtime / "manifest.json")
shutil.copytree(DATA_ROOT / "assets", runtime / "assets")
target = next((runtime / "assets").glob("*.jpg"))
target.write_bytes(b"tampered-asset")
httpd = serve("127.0.0.1", 0)
print(json.dumps({"port": httpd.server_address[1]}), flush=True)
httpd.serve_forever()
"""
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                cwd=ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            try:
                ready = proc.stdout.readline() if proc.stdout else ""
                if not ready:
                    err = proc.stderr.read() if proc.stderr else ""
                    self.fail(f"asset recovery server produced no startup line: {err}")
                info = json.loads(ready)
                status, health = _json_request(int(info["port"]), "GET", "/api/health")
                self.assertEqual(status, 200, health)
                self.assertTrue(health["ok"])
                self.assertTrue(health["recovery_mode"])
                self.assertIn("asset", health["message"].lower())
                status, listing = _json_request(int(info["port"]), "GET", "/api/backups")
                self.assertEqual(status, 200, listing)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()

    def test_post_swap_verification_failure_rolls_back_live_store(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        store = Path(tmp.name) / "store"
        backups = Path(tmp.name) / "backups"
        shutil.copytree(DATA / "assets", store / "assets")
        shutil.copy2(DATA / "manifest.json", store / "manifest.json")
        shutil.copy2(DATA / "seed.json", store / "seed.json")
        rebuild_database(store / "chessopedia.sqlite", store / "seed.json").close()
        marker = store / "assets" / "im-02-judit-polgar-2013.jpg"
        original = marker.read_bytes()
        backup = backup_store(store, backups, preferences={"chessopedia-text": "large"})
        (store / "chessopedia.sqlite").write_bytes(b"live-store-before-restore")

        def fail_after_swap() -> None:
            raise IntegrityError("post-swap runtime verification failed")

        with self.assertRaises(IntegrityError) as raised:
            restore_store(backup, store, post_check=fail_after_swap)
        self.assertIn("post-swap runtime verification failed", str(raised.exception))
        self.assertEqual((store / "chessopedia.sqlite").read_bytes(), b"live-store-before-restore")
        self.assertEqual(marker.read_bytes(), original)


class TamperedPreferencesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "store"
        self.backups = Path(self.tmp.name) / "backups"
        shutil.copytree(DATA / "assets", self.store / "assets")
        shutil.copy2(DATA / "manifest.json", self.store / "manifest.json")
        shutil.copy2(DATA / "seed.json", self.store / "seed.json")
        rebuild_database(self.store / "chessopedia.sqlite", self.store / "seed.json").close()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_tampered_preferences_checksum_is_rejected(self) -> None:
        backup = backup_store(
            self.store,
            self.backups,
            preferences={"chessopedia-text": "large", "chessopedia-board-theme": "slate"},
        )
        meta = json.loads((backup / "backup.json").read_text(encoding="utf-8"))
        meta["preferences"]["chessopedia-text"] = "normal"
        (backup / "backup.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        with self.assertRaises(IntegrityError) as raised:
            validate_backup(backup)
        self.assertIn("preferences checksum mismatch", str(raised.exception))
        with self.assertRaises(IntegrityError):
            restore_store(backup, self.store)
        self.assertTrue((self.store / "assets" / "im-02-judit-polgar-2013.jpg").is_file())
        self.assertTrue(sqlite_integrity_ok(self.store / "chessopedia.sqlite"))


if __name__ == "__main__":
    unittest.main()
