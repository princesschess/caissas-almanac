import json
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from chessopedia.server import serve

ROOT = Path(__file__).resolve().parent.parent


class ServerTests(unittest.TestCase):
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

    def get(self, path: str) -> tuple[int, bytes, str]:
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            body = response.read()
            return response.status, body, response.getheader("Content-Type") or ""
        finally:
            conn.close()

    def test_health_is_offline(self) -> None:
        status, body, _ = self.get("/api/health")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["offline"])

    def test_home_page_is_served(self) -> None:
        status, body, content_type = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("CAÏSSA’S ALMANAC".encode("utf-8"), body)

    def test_search_polgar_returns_accented_title(self) -> None:
        status, body, _ = self.get("/api/search?q=Polgar")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        titles = [row["title"] for row in payload["results"]]
        self.assertIn("Judit Polgár", titles)

    def test_search_reti_returns_accented_opening(self) -> None:
        status, body, _ = self.get("/api/search?q=Reti")
        self.assertEqual(status, 200)
        titles = [row["title"] for row in json.loads(body)["results"]]
        self.assertIn("Réti Opening", titles)

    def test_search_alias_and_typeahead_groups(self) -> None:
        status, body, _ = self.get("/api/search?q=Aljechin")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        titles = [row["title"] for row in payload["results"]]
        self.assertIn("Alexander Alekhine", titles)
        alekhine = next(row for row in payload["results"] if row["title"] == "Alexander Alekhine")
        self.assertEqual(alekhine["matched_alias"], "Aljechin")
        labels = [group["label"] for group in payload["groups"]]
        self.assertIn("People", labels)
        self.assertNotIn("Books", labels)

    def test_asset_is_served_locally(self) -> None:
        status, body, content_type = self.get("/assets/im-01-tartakower-edward-lasker.jpg")
        self.assertEqual(status, 200)
        self.assertIn("image/jpeg", content_type)
        self.assertGreater(len(body), 1000)

    def test_bundled_piece_sets_are_local_svg(self) -> None:
        glyphs = ("wk", "wq", "wr", "wb", "wn", "wp", "bk", "bq", "br", "bb", "bn", "bp")
        for folder in ("classic", "bold", "editorial"):
            for glyph in glyphs:
                status, body, content_type = self.get(f"/pieces/{folder}/{glyph}.svg")
                self.assertEqual(status, 200, f"{folder}/{glyph}")
                self.assertIn("svg", content_type)
                self.assertIn(b"<svg", body)
                self.assertNotIn(b"<html", body.lower())
                self.assertNotIn(b"href=\"http", body)
                self.assertNotIn(b"url(http", body)
                self.assertNotIn(b"src=\"http", body)
                disk = ROOT / "web" / "pieces" / folder / f"{glyph}.svg"
                self.assertTrue(disk.is_file(), disk)
                if folder == "editorial" and glyph.startswith("b"):
                    self.assertIn(b'stroke="#F5F0DF"', body)
                if folder == "bold":
                    self.assertIn(b'stroke-width="2.2"', body)

    def test_asset_traversal_is_rejected(self) -> None:
        status, body, _ = self.get("/assets/../manifest.json")
        self.assertIn(status, (400, 404))

    def test_integrity_endpoint(self) -> None:
        status, body, _ = self.get("/api/integrity")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertTrue(payload["ok"], payload)

    def test_stage1_content_payload_is_wired(self) -> None:
        status, body, _ = self.get("/api/content")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertGreaterEqual(len(payload["bibliography"]["sources"]), 57)
        self.assertTrue(any(item["id"] == "IM-06" for item in payload["bibliography"]["sources"]))
        self.assertEqual(len(payload["plates"]), 5)
        self.assertEqual(len(payload["audio"]), 2)
        self.assertEqual(len(payload["articles"]["articles"]), 161)
        self.assertEqual(len(payload["press"]["newspaper_coverage"]), 38)
        self.assertEqual(len(payload["press"]["magazine_coverage"]), 33)
        self.assertEqual(len(payload["achievements"]), 36)
        self.assertEqual(len(payload["catalog"]), 1233)
        judit = next(item for item in payload["articles"]["articles"] if item["slug"] == "judit-polgar")
        self.assertEqual(judit["completeness"], "verified")
        self.assertEqual(judit["image_id"], "IM-02")
        self.assertNotIn("Stage 0", json.dumps(judit))
        self.assertNotIn("Stage 1", json.dumps(judit))


if __name__ == "__main__":
    unittest.main()
