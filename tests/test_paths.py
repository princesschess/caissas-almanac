import tempfile
import unittest
from pathlib import Path

from chessopedia.paths import PathSafetyError, safe_join


class PathSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_safe_join_allows_nested_relative_path(self) -> None:
        target = safe_join(self.root, "assets", "im-01.jpg")
        self.assertEqual(target, (self.root / "assets" / "im-01.jpg").resolve())

    def test_rejects_parent_traversal(self) -> None:
        with self.assertRaises(PathSafetyError):
            safe_join(self.root, "..", "etc", "passwd")

    def test_rejects_absolute_segment(self) -> None:
        with self.assertRaises(PathSafetyError):
            safe_join(self.root, "/etc/passwd")

    def test_rejects_dotdot_prefix_segment(self) -> None:
        with self.assertRaises(PathSafetyError):
            safe_join(self.root, "..secret")


if __name__ == "__main__":
    unittest.main()
