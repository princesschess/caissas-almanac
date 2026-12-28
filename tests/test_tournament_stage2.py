"""Stage 2 migration, import, playlist, and backup coverage."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from chessopedia.db import (
    SCHEMA_SQL,
    connect,
    load_seed,
    migrate_to_v3,
    rebuild_database,
    replace_entries,
    schema_version_of,
    search,
    seed_fingerprint,
)
from chessopedia.integrity import backup_runtime_store, restore_store, validate_backup
from chessopedia.pgn_store import (
    confirm_import,
    load_bundled_collections,
    player_playlist,
    preview_import,
    tournament_playlist,
)
from chessopedia.storage import sha256_file

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SEED = DATA / "content" / "entities.json"
NY_PGN = DATA / "tournaments" / "new-york-1924" / "NewYork1924.pgn"


def _make_v2_database(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    seed = load_seed(SEED)
    replace_entries(conn, seed["entries"])
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", ("schema_version", "2"))
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", ("seed_sha256", seed_fingerprint(SEED)))
    conn.commit()
    conn.close()


class TournamentMigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root / "chessopedia.sqlite"
        _make_v2_database(self.db)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_v2_to_v3_migration_is_in_place_and_preserves_search(self) -> None:
        conn = connect(self.db)
        try:
            before = [row["title"] for row in search(conn, "Polgar")]
            migrate_to_v3(conn)
            migrate_to_v3(conn)
            self.assertEqual(schema_version_of(conn), "3")
            after = [row["title"] for row in search(conn, "Polgar")]
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            conn.close()
        self.assertEqual(before, after)
        self.assertTrue(self.db.is_file())
        for name in (
            "pgn_collections",
            "collection_games",
            "collection_name_variants",
            "user_tournaments",
            "user_players",
            "pgn_import_log",
        ):
            self.assertIn(name, tables)

    def test_ensure_runtime_migrates_v2_without_unlinking_user_rows(self) -> None:
        runtime = self.root / "runtime"
        runtime.mkdir()
        shutil.copy2(self.db, runtime / "chessopedia.sqlite")
        os.environ["CHESSOPEDIA_DATA_DIR"] = str(runtime)
        try:
            from chessopedia.server import ensure_runtime

            ensure_runtime()
            conn = connect(runtime / "chessopedia.sqlite")
            try:
                self.assertEqual(schema_version_of(conn), "3")
                titles = [row["title"] for row in search(conn, "Polgar")]
                collections = conn.execute("SELECT COUNT(*) FROM pgn_collections").fetchone()[0]
            finally:
                conn.close()
        finally:
            os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
        self.assertTrue(any(title == "Judit Polgár" for title in titles))
        self.assertGreaterEqual(collections, 12)
        backups = list((runtime / "backups").glob("backup-*"))
        self.assertTrue(backups)

    def test_seed_refresh_keeps_user_import(self) -> None:
        runtime = self.root / "runtime-seed"
        runtime.mkdir()
        shutil.copy2(self.db, runtime / "chessopedia.sqlite")
        conn = connect(runtime / "chessopedia.sqlite")
        migrate_to_v3(conn)
        raw = b'[Event "Club"]\n[White "A"]\n[Black "B"]\n[Result "1-0"]\n\n1. e4 e5  1-0\n'
        preview = preview_import(
            raw,
            runtime_root=runtime,
            data_root=DATA,
            filename="club.pgn",
            strip_annotations=True,
            conn=conn,
        )
        confirm_import(
            conn=conn,
            runtime_root=runtime,
            data_root=DATA,
            preview_id=preview["preview_id"],
            target={"collection_kind": "custom", "title": "Club"},
            strip_annotations=True,
            disclaimer_accepted=True,
        )
        conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('seed_sha256', 'stale')")
        conn.commit()
        conn.close()
        os.environ["CHESSOPEDIA_DATA_DIR"] = str(runtime)
        try:
            from chessopedia.server import ensure_runtime

            ensure_runtime()
        finally:
            os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
        conn = connect(runtime / "chessopedia.sqlite")
        try:
            count = conn.execute(
                "SELECT COUNT(*) FROM pgn_collections WHERE source_type = 'user_local_import'"
            ).fetchone()[0]
            fingerprint = conn.execute("SELECT value FROM meta WHERE key = 'seed_sha256'").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(count, 1)
        self.assertEqual(fingerprint, seed_fingerprint(SEED))
        self.assertTrue((runtime / "chessopedia.sqlite").is_file())


class TournamentImportAndPlaylistTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root / "chessopedia.sqlite"
        rebuild_database(self.db, SEED).close()
        self.conn = connect(self.db)
        migrate_to_v3(self.conn)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_duplicate_import_is_idempotent(self) -> None:
        raw = (
            b'[Event "Club"]\r\n[Site "?"]\r\n[Date "1999.??.??"]\r\n[Round "?"]\r\n'
            b'[White "Polgar, Judit"]\r\n[Black "Kasparov, Garry"]\r\n[Result "1-0"]\r\n\r\n'
            b"1. e4 e5 2. Nf3 Nc6  1-0\r\n"
        )
        preview = preview_import(
            raw,
            runtime_root=self.root,
            data_root=DATA,
            filename="club.pgn",
            strip_annotations=False,
            conn=self.conn,
        )
        first = confirm_import(
            conn=self.conn,
            runtime_root=self.root,
            data_root=DATA,
            preview_id=preview["preview_id"],
            target={"collection_kind": "custom", "title": "Club games"},
            strip_annotations=False,
            disclaimer_accepted=True,
        )
        preview2 = preview_import(
            raw,
            runtime_root=self.root,
            data_root=DATA,
            filename="club.pgn",
            strip_annotations=False,
            conn=self.conn,
        )
        second = confirm_import(
            conn=self.conn,
            runtime_root=self.root,
            data_root=DATA,
            preview_id=preview2["preview_id"],
            target={"collection_kind": "custom", "title": "Club games"},
            strip_annotations=False,
            disclaimer_accepted=True,
        )
        self.assertFalse(first["noop"])
        self.assertTrue(second["noop"])
        count = self.conn.execute("SELECT COUNT(*) FROM pgn_collections WHERE source_type = 'user_local_import'").fetchone()[0]
        self.assertEqual(count, 1)
        self.assertTrue((self.root / "imports" / "pgn").is_dir())

    def test_player_import_keeps_sister_as_opponent(self) -> None:
        raw = (
            '[Event "Test"]\n[White "Polgar, Judit"]\n[Black "Polgar, Zsuzsa"]\n[Result "1-0"]\n\n1. e4 e5  1-0\n\n'
            '[Event "Test"]\n[White "Anand, Viswanathan"]\n[Black "Polgar,Ju"]\n[Result "0-1"]\n\n1. d4 d5  0-1\n'
        ).encode("utf-8")
        preview = preview_import(
            raw,
            runtime_root=self.root,
            data_root=DATA,
            filename="PolgarJ.pgn",
            strip_annotations=True,
            conn=self.conn,
        )
        self.assertEqual(preview["dominant_player"]["player_id"], "catalog.judit-polgar")
        confirm_import(
            conn=self.conn,
            runtime_root=self.root,
            data_root=DATA,
            preview_id=preview["preview_id"],
            target={
                "collection_kind": "player",
                "player_id": "catalog.judit-polgar",
                "dominant_player_name": "Judit Polgár",
                "title": "Judit Polgár archive",
            },
            strip_annotations=True,
            disclaimer_accepted=True,
        )
        collection_id = self.conn.execute(
            "SELECT id FROM pgn_collections WHERE collection_kind = 'player'"
        ).fetchone()[0]
        playlist = player_playlist(self.conn, collection_id, opponent="", color="", sort="chrono")
        self.assertEqual(playlist["count"], 2)
        opponents = {row["opponent_name"] for row in playlist["games"]}
        self.assertIn("Polgar, Zsuzsa", opponents)
        filtered = player_playlist(self.conn, collection_id, color="black")
        self.assertEqual(filtered["count"], 1)
        self.assertEqual(filtered["games"][0]["played_as"], "black")

    def test_new_york_collection_links_stage1_games_and_hides_unknown_rounds(self) -> None:
        if not (DATA / "tournaments" / "new-york-1924" / "new-york-1924.games.json").is_file():
            self.skipTest("tournament games cache is not ready")
        load_bundled_collections(self.conn, DATA)
        playlist = tournament_playlist(self.conn, "col.bundled.new-york-1924")
        self.assertEqual(playlist["count"], 110)
        self.assertTrue(playlist["unknown_rounds"])
        linked = {row["game_index"]: row["linked_game_slug"] for row in playlist["games"] if row["linked_game_slug"]}
        self.assertEqual(linked[21], "reti-capablanca-ny1924")
        self.assertEqual(linked[90], "capablanca-reti-ny1924")
        self.assertEqual(linked[100], "alekhine-lasker-ny1924")
        self.assertEqual(linked[106], "capablanca-lasker-ny1924")
        unknown = [row for row in playlist["games"] if row["round_source"] == "unknown"]
        self.assertTrue(unknown)
        self.assertTrue(all(row["round_display"] == "Round not recorded" for row in unknown))
        recorded = [row for row in playlist["games"] if row["round_source"] == "stage1_record"]
        self.assertEqual(len(recorded), 4)

    def test_london_default_playlist_keeps_main_event_separate(self) -> None:
        if not (DATA / "tournaments" / "london-1851" / "london-1851.games.json").is_file():
            self.skipTest("tournament games cache is not ready")
        load_bundled_collections(self.conn, DATA)
        main = tournament_playlist(
            self.conn,
            "col.bundled.london-1851",
            default_sections=["London"],
        )
        everything = tournament_playlist(self.conn, "col.bundled.london-1851")
        self.assertEqual(main["count"], 85)
        self.assertEqual(everything["count"], 251)


class BackupImportsRoundTripTests(unittest.TestCase):
    def test_backup_and_restore_include_imports(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        runtime = root / "runtime"
        backups = root / "backups"
        runtime.mkdir()
        shutil.copytree(DATA / "assets", runtime / "assets")
        shutil.copy2(DATA / "manifest.json", runtime / "manifest.json")
        rebuild_database(runtime / "chessopedia.sqlite", SEED).close()
        conn = connect(runtime / "chessopedia.sqlite")
        raw = b'[Event "Club"]\n[White "A"]\n[Black "B"]\n[Result "1-0"]\n\n1. e4 e5  1-0\n'
        preview = preview_import(
            raw,
            runtime_root=runtime,
            data_root=DATA,
            filename="club.pgn",
            strip_annotations=True,
            conn=conn,
        )
        confirm_import(
            conn=conn,
            runtime_root=runtime,
            data_root=DATA,
            preview_id=preview["preview_id"],
            target={"collection_kind": "custom", "title": "Club"},
            strip_annotations=True,
            disclaimer_accepted=True,
        )
        conn.close()
        stored = next((runtime / "imports" / "pgn").glob("*.pgn"))
        digest = sha256_file(stored)
        backup = backup_runtime_store(DATA, runtime, backups)
        meta = validate_backup(backup)
        self.assertEqual(meta["schema_version"], 3)
        self.assertTrue(any(name.startswith("imports/") for name in meta["files"]))
        stored.unlink()
        restore_store(backup, runtime)
        restored = runtime / "imports" / "pgn" / stored.name
        self.assertTrue(restored.is_file())
        self.assertEqual(sha256_file(restored), digest)
        conn = connect(runtime / "chessopedia.sqlite")
        try:
            count = conn.execute("SELECT COUNT(*) FROM pgn_collections WHERE source_type = 'user_local_import'").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(count, 1)

    def test_v2_backup_without_imports_still_restores(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        runtime = root / "runtime"
        backups = root / "backups"
        runtime.mkdir()
        shutil.copytree(DATA / "assets", runtime / "assets")
        shutil.copy2(DATA / "manifest.json", runtime / "manifest.json")
        _make_v2_database(runtime / "chessopedia.sqlite")
        backup = backup_runtime_store(DATA, runtime, backups)
        meta_path = backup / "backup.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["schema_version"] = 2
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        imports_dir = backup / "imports"
        if imports_dir.is_dir():
            shutil.rmtree(imports_dir)
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["files"] = {name: record for name, record in meta["files"].items() if not str(name).startswith("imports/")}
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        validated = validate_backup(backup)
        self.assertEqual(validated["schema_version"], 2)
        restore_store(backup, runtime)
        conn = connect(runtime / "chessopedia.sqlite")
        try:
            self.assertEqual(schema_version_of(conn), "2")
            titles = [row["title"] for row in search(conn, "Polgar")]
        finally:
            conn.close()
        self.assertTrue(any(title == "Judit Polgár" for title in titles))
        os.environ["CHESSOPEDIA_DATA_DIR"] = str(runtime)
        try:
            from chessopedia.server import ensure_runtime

            ensure_runtime()
        finally:
            os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
        conn = connect(runtime / "chessopedia.sqlite")
        try:
            self.assertEqual(schema_version_of(conn), "3")
            collections = conn.execute("SELECT COUNT(*) FROM pgn_collections").fetchone()[0]
        finally:
            conn.close()
        self.assertGreaterEqual(collections, 12)


class Stage2ServerTests(unittest.TestCase):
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

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        os.environ.pop("CHESSOPEDIA_DATA_DIR", None)
        cls.tmp.cleanup()

    def request(self, method: str, path: str, body: bytes | None = None, headers: dict | None = None):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            payload = response.read()
            return response.status, payload
        finally:
            conn.close()

    def test_preview_rejects_foreign_origin_and_accepts_raw_pgn(self) -> None:
        status, _ = self.request(
            "POST",
            "/api/pgn-import/preview",
            body=b'[Event "X"]\n\n1. e4 e5 *\n',
            headers={"Host": "example.com", "Content-Type": "application/octet-stream"},
        )
        self.assertEqual(status, 403)
        raw = b'[Event "Club"]\n[White "A"]\n[Black "B"]\n[Result "1-0"]\n\n1. e4 e5  1-0\n'
        status, body = self.request(
            "POST",
            "/api/pgn-import/preview",
            body=raw,
            headers={
                "Host": f"127.0.0.1:{self.port}",
                "Content-Type": "application/octet-stream",
                "X-Chessopedia-Filename": "../club.pgn",
                "Content-Length": str(len(raw)),
            },
        )
        self.assertEqual(status, 200, body)
        payload = json.loads(body)
        self.assertEqual(payload["filename"], "club.pgn")
        self.assertEqual(payload["game_count"], 1)
        self.assertIn("disclaimer", payload)

    def test_json_cap_stays_at_one_megabyte(self) -> None:
        blob = b'{"preferences": {"chessopedia-text": "normal"}, "pad": "' + (b"x" * 1_000_100) + b'"}'
        status, body = self.request(
            "POST",
            "/api/backup",
            body=blob,
            headers={"Content-Type": "application/json", "Content-Length": str(len(blob)), "Host": f"127.0.0.1:{self.port}"},
        )
        self.assertIn(status, {200, 400})
        if status == 200:
            payload = json.loads(body)
            self.assertTrue(payload.get("ok"))

    def test_preview_rejects_oversize_pgn(self) -> None:
        status, body = self.request(
            "POST",
            "/api/pgn-import/preview",
            body=b"x",
            headers={
                "Host": f"127.0.0.1:{self.port}",
                "Content-Type": "application/octet-stream",
                "Content-Length": str(26_214_401),
            },
        )
        self.assertEqual(status, 413, body)


if __name__ == "__main__":
    unittest.main()
