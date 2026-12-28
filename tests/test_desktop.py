import json
import subprocess
import sys
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from chessopedia.__main__ import build_parser
from chessopedia.server import serve

ROOT = Path(__file__).resolve().parent.parent
TAURI = ROOT / "src-tauri"


class DesktopPackagingTests(unittest.TestCase):
    def test_cli_accepts_no_browser_host_and_port(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["--host", "127.0.0.1", "--port", "8765", "--no-browser"])
        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 8765)
        self.assertTrue(args.no_browser)
        help_text = subprocess.check_output(
            [sys.executable, "-m", "chessopedia", "--help"],
            cwd=ROOT,
            text=True,
        )
        self.assertIn("--no-browser", help_text)
        self.assertIn("--port", help_text)
        self.assertIn("--host", help_text)

    def test_health_endpoint_and_local_woff2_are_served(self) -> None:
        httpd = serve("127.0.0.1", 0)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/api/health")
            response = conn.getresponse()
            payload = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertTrue(payload["ok"])
            self.assertTrue(payload["offline"])
            conn.close()

            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/static/fonts/LibreBaskerville-Regular.woff2")
            response = conn.getresponse()
            body = response.read()
            content_type = response.getheader("Content-Type") or ""
            conn.close()
            self.assertEqual(response.status, 200)
            self.assertIn("font/woff2", content_type)
            self.assertEqual(body[:4], b"wOF2")

            conn = HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/static/fonts/missing.woff2")
            response = conn.getresponse()
            missing = response.read()
            conn.close()
            self.assertEqual(response.status, 404)
            self.assertNotIn(b"<html", missing.lower())
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_tauri_config_structure_is_localhost_only(self) -> None:
        required = [
            TAURI / "Cargo.toml",
            TAURI / "tauri.conf.json",
            TAURI / "build.rs",
            TAURI / "src" / "main.rs",
            TAURI / "capabilities" / "default.json",
            TAURI / "icons" / "32x32.png",
            TAURI / "icons" / "128x128.png",
            TAURI / "icons" / "128x128@2x.png",
            TAURI / "icons" / "icon.icns",
            TAURI / "icons" / "icon.ico",
        ]
        for path in required:
            self.assertTrue(path.is_file(), path)

        config = json.loads((TAURI / "tauri.conf.json").read_text(encoding="utf-8"))
        window = config["app"]["windows"][0]
        self.assertEqual(window["title"], "Caïssa’s Almanac — The Multimedia Encyclopedia of Chess (TEST 0.7.2-wave12)")
        self.assertEqual(window["width"], 1440)
        self.assertEqual(window["height"], 900)
        self.assertEqual(window["minWidth"], 1024)
        self.assertEqual(window["minHeight"], 700)
        csp = config["app"]["security"]["csp"]
        self.assertIn("127.0.0.1", csp)
        self.assertNotIn("https://", csp)
        self.assertEqual(config["bundle"]["macOS"]["signingIdentity"], "-")
        self.assertEqual(config["bundle"]["macOS"]["minimumSystemVersion"], "12.0")
        resources = config["bundle"]["resources"]
        self.assertEqual(resources["../chessopedia"], "resources/chessopedia")
        self.assertNotIn("../data", resources)
        self.assertNotIn("data/runtime", json.dumps(resources))
        self.assertIn("../data/content", resources)
        self.assertIn("../data/pgn", resources)
        self.assertIn("../data/tournaments", resources)
        self.assertIn("../data/manifest.json", resources)
        build_script = (ROOT / "scripts" / "build-macos.sh").read_text(encoding="utf-8")
        self.assertIn("Contents/Resources", build_script)
        self.assertIn("*.sqlite", build_script)
        self.assertIn("data/runtime", build_script)
        self.assertIn("data/stage1", build_script)
        self.assertIn("../data/assets", resources)

        capabilities = json.loads((TAURI / "capabilities" / "default.json").read_text(encoding="utf-8"))
        self.assertEqual(capabilities["windows"], ["main"])
        self.assertEqual(capabilities["permissions"], ["core:default"])
        self.assertNotIn("http://", json.dumps(capabilities))
        self.assertNotIn("https://", json.dumps(capabilities))

        main_rs = (TAURI / "src" / "main.rs").read_text(encoding="utf-8")
        self.assertIn("--no-browser", main_rs)
        self.assertIn("/api/health", main_rs)
        self.assertIn("127.0.0.1", main_rs)
        self.assertIn("child.kill()", main_rs)
        self.assertIn("CHESSOPEDIA_DATA_DIR", main_rs)
        self.assertIn("app_data_dir", main_rs)
        self.assertNotIn("panic!", main_rs)
        self.assertIn("chessopedia-python", main_rs)
        self.assertNotIn('.expect("error while building Chessopedia desktop shell")', main_rs)

        cargo = (TAURI / "Cargo.toml").read_text(encoding="utf-8")
        self.assertIn('tauri = { version = "2"', cargo)
        self.assertTrue((ROOT / "scripts" / "dev-desktop.sh").is_file())
        self.assertTrue((ROOT / "scripts" / "build-macos.sh").is_file())
        self.assertTrue((ROOT / "docs" / "MACOS-DESKTOP.md").is_file())


if __name__ == "__main__":
    unittest.main()
