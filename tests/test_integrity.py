import json
import shutil
import tempfile
import unittest
from pathlib import Path

from chessopedia.db import rebuild_database, search
from chessopedia.integrity import (
    apply_seed_with_rollback,
    backup_store,
    check_store,
    restore_store,
    validate_backup,
)
from chessopedia.storage import load_manifest, sha256_file, verify_manifest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


class ManifestAndIntegrityTests(unittest.TestCase):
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

    def test_shipped_manifest_matches_asset_checksums(self) -> None:
        manifest = load_manifest(DATA / "manifest.json")
        problems = verify_manifest(DATA / "assets", manifest)
        self.assertEqual(problems, [])
        for item in manifest["assets"]:
            path = DATA / "assets" / item["filename"]
            self.assertEqual(sha256_file(path), item["sha256"])
            self.assertTrue(item["creator"])
            self.assertTrue(item["archive"])
            self.assertTrue(item["license"])

    def test_clean_store_passes_integrity(self) -> None:
        self.assertEqual(check_store(self.store), [])

    def test_tampered_asset_fails_integrity(self) -> None:
        target = self.store / "assets" / "im-01-tartakower-edward-lasker.jpg"
        target.write_bytes(target.read_bytes() + b"tamper")
        problems = check_store(self.store)
        self.assertTrue(any("checksum mismatch" in item for item in problems))

    def test_rollback_restores_previous_database_after_bad_seed(self) -> None:
        conn = __import__("chessopedia.db", fromlist=["connect"]).connect(self.store / "chessopedia.sqlite")
        try:
            original = search(conn, "Polgar")
        finally:
            conn.close()
        self.assertTrue(original)
        bad_seed = self.store / "bad-seed.json"
        bad_seed.write_text(json.dumps({"entries": [{"id": "broken"}]}), encoding="utf-8")
        result = apply_seed_with_rollback(self.store, bad_seed, self.backups)
        self.assertFalse(result["ok"])
        self.assertTrue(result["rolled_back"])
        conn = __import__("chessopedia.db", fromlist=["connect"]).connect(self.store / "chessopedia.sqlite")
        try:
            restored = search(conn, "Polgar")
        finally:
            conn.close()
        self.assertTrue(any(row["title"] == "Judit Polgár" for row in restored))

    def test_backup_and_restore_round_trip(self) -> None:
        backup = backup_store(self.store, self.backups)
        meta = validate_backup(backup)
        self.assertEqual(meta["schema_version"], 3)
        self.assertIn("chessopedia.sqlite", meta["files"])
        (self.store / "assets" / "im-02-judit-polgar-2013.jpg").unlink()
        restore_store(backup, self.store)
        self.assertTrue((self.store / "assets" / "im-02-judit-polgar-2013.jpg").is_file())
        self.assertEqual(check_store(self.store), [])


if __name__ == "__main__":
    unittest.main()
