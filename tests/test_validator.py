import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from chessopedia.storage import sha256_file
from chessopedia.validate import format_report, validate_content

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def copy_data(tmp: str) -> Path:
    dest = Path(tmp) / "data"
    shutil.copytree(DATA / "content", dest / "content")
    shutil.copytree(DATA / "assets", dest / "assets")
    shutil.copytree(DATA / "pgn", dest / "pgn")
    if (DATA / "tournaments").is_dir():
        shutil.copytree(DATA / "tournaments", dest / "tournaments")
    shutil.copy2(DATA / "manifest.json", dest / "manifest.json")
    return dest


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class ValidatorSeedTests(unittest.TestCase):
    def test_shipped_content_pack_passes(self) -> None:
        errors = validate_content(DATA)
        self.assertEqual(errors, [], format_report(errors))

    def test_cli_passes_on_seed_dataset(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "chessopedia.validate"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS  content set is valid", result.stdout)

    def test_day_precision_may_use_january_first(self) -> None:
        notes = read_json(DATA / "content" / "world_notes.json")
        euro = next(item for item in notes["notes"] if item["id"] == "mw-2002-euro")
        self.assertEqual(euro["date"]["precision"], "day")
        self.assertEqual(euro["date"]["start_iso"], "2002-01-01")
        self.assertEqual(validate_content(DATA), [])


class ValidatorNegativeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.data = copy_data(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def errors(self) -> list[str]:
        return validate_content(self.data)

    def assertFails(self, needle: str) -> None:
        found = self.errors()
        self.assertTrue(found, "expected validation to fail")
        joined = "\n".join(found)
        self.assertIn(needle, joined)

    def test_missing_citation_fails(self) -> None:
        path = self.data / "content" / "articles.json"
        payload = read_json(path)
        payload["articles"][0]["sections"][0]["paragraphs"][0]["citations"] = []
        write_json(path, payload)
        self.assertFails("missing citation")

    def test_unknown_citation_id_fails(self) -> None:
        path = self.data / "content" / "world_notes.json"
        payload = read_json(path)
        payload["notes"][0]["citations"] = ["ZZ-99"]
        write_json(path, payload)
        self.assertFails("unknown citation ID ZZ-99")

    def test_missing_image_creator_fails(self) -> None:
        path = self.data / "content" / "images.json"
        payload = read_json(path)
        payload["images"][0]["creator"] = ""
        write_json(path, payload)
        self.assertFails("missing image rights field creator")

    def test_missing_image_rights_status_fails(self) -> None:
        path = self.data / "content" / "images.json"
        payload = read_json(path)
        payload["images"][1]["rights_status"] = ""
        write_json(path, payload)
        self.assertFails("missing image rights field rights_status")

    def test_rights_unclear_image_cannot_be_publishable(self) -> None:
        path = self.data / "content" / "images.json"
        payload = read_json(path)
        payload["images"][0]["rights_status"] = "unclear"
        payload["images"][0]["publishable"] = True
        write_json(path, payload)
        self.assertFails("rights-unclear asset cannot be marked publishable")

    def test_silent_year_january_first_fails(self) -> None:
        path = self.data / "content" / "entities.json"
        payload = read_json(path)
        judit = next(item for item in payload["entries"] if item["id"] == "person.judit-polgar")
        judit["date"] = {
            "start_iso": "1976-01-01",
            "end_iso": "1976-01-01",
            "precision": "year",
            "display_label": "1976",
        }
        write_json(path, payload)
        self.assertFails("silently inserts January 1")

    def test_silent_month_january_first_fails(self) -> None:
        path = self.data / "content" / "world_notes.json"
        payload = read_json(path)
        payload["notes"][1]["date"] = {
            "start_iso": "1924-01-01",
            "end_iso": "1924-01-01",
            "precision": "month",
            "display_label": "January 1924",
        }
        write_json(path, payload)
        self.assertFails("silently inserts January 1")

    def test_missing_relationship_basis_fails(self) -> None:
        path = self.data / "content" / "world_notes.json"
        payload = read_json(path)
        payload["notes"][0].pop("relationship_basis", None)
        write_json(path, payload)
        self.assertFails("missing relationship_basis")

    def test_dead_internal_link_fails(self) -> None:
        path = self.data / "content" / "entities.json"
        payload = read_json(path)
        judit = next(item for item in payload["entries"] if item["id"] == "person.judit-polgar")
        judit["related_ids"] = ["person.does-not-exist"]
        write_json(path, payload)
        self.assertFails("dead internal link related_ids person.does-not-exist")

    def test_missing_completeness_flag_fails(self) -> None:
        path = self.data / "content" / "entities.json"
        payload = read_json(path)
        judit = next(item for item in payload["entries"] if item["id"] == "person.judit-polgar")
        judit.pop("completeness", None)
        write_json(path, payload)
        self.assertFails("missing completeness flag")

    def test_pgn_checksum_mismatch_fails(self) -> None:
        pgn_name = "fixture-mismatch.pgn"
        pgn_path = self.data / "pgn" / pgn_name
        pgn_path.write_text('[Event "Fixture"]\n\n*\n', encoding="utf-8")
        actual = sha256_file(pgn_path)
        manifest_path = self.data / "manifest.json"
        manifest = read_json(manifest_path)
        manifest["pgn"] = [
            {
                "filename": pgn_name,
                "sha256": "0" * 64,
            }
        ]
        write_json(manifest_path, manifest)
        games_path = self.data / "content" / "games.json"
        games = read_json(games_path)
        games["games"][0]["pgn_file"] = pgn_name
        games["games"][0]["sha256"] = actual
        write_json(games_path, games)
        self.assertFails("PGN checksum mismatch")

    def test_cli_exits_nonzero_on_invalid_pack(self) -> None:
        path = self.data / "content" / "books.json"
        payload = read_json(path)
        target = next(book for book in payload["books"] if book.get("citations"))
        target["citations"] = []
        write_json(path, payload)
        result = subprocess.run(
            [sys.executable, "-m", "chessopedia.validate", "--data", str(self.data)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("FAIL", result.stdout)
        self.assertIn("missing citation", result.stdout)


if __name__ == "__main__":
    unittest.main()
