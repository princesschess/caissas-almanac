import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "web" / "css" / "app.css"
FONT_DIR = ROOT / "static" / "fonts"
TEMPLATE_GLOBS = (
    ROOT / "web" / "index.html",
    *sorted((ROOT / "web" / "css").glob("*.css")),
    *sorted((ROOT / "web" / "js").glob("*.js")),
)
FONT_FACE_RE = re.compile(
    r"@font-face\s*\{(?P<body>.*?)\}",
    re.IGNORECASE | re.DOTALL,
)
WOFF2_URL_RE = re.compile(r"""url\(\s*['"]?(?P<url>/static/fonts/[^'")\s]+\.woff2)['"]?\s*\)""")
EXTERNAL_URL_RE = re.compile(r"""https?://[^\s"' )>]+""", re.IGNORECASE)


class OfflineFontTests(unittest.TestCase):
    def test_font_face_woff2_files_exist_and_have_woff2_magic(self) -> None:
        css = CSS_PATH.read_text(encoding="utf-8")
        faces = FONT_FACE_RE.findall(css)
        self.assertGreaterEqual(len(faces), 6)
        urls = WOFF2_URL_RE.findall(css)
        self.assertGreaterEqual(len(urls), 6)
        self.assertEqual(len(urls), len(set(urls)))
        for url in urls:
            self.assertTrue(url.startswith("/static/fonts/"), url)
            path = FONT_DIR / Path(url).name
            self.assertTrue(path.is_file(), path)
            data = path.read_bytes()
            self.assertGreater(len(data), 1000, path)
            self.assertEqual(data[:4], b"wOF2", path)
        for required in (
            "LibreBaskerville-Regular.woff2",
            "LibreBaskerville-Italic.woff2",
            "LibreBaskerville-Bold.woff2",
            "SourceSans3-Regular.woff2",
            "SourceSans3-Semibold.woff2",
            "SourceSans3-Bold.woff2",
        ):
            self.assertTrue((FONT_DIR / required).is_file(), required)
        self.assertTrue((FONT_DIR / "OFL-LibreBaskerville.txt").is_file())
        self.assertTrue((FONT_DIR / "OFL-SourceSans3.txt").is_file())

    def test_templates_have_no_external_runtime_urls(self) -> None:
        for path in TEMPLATE_GLOBS:
            text = path.read_text(encoding="utf-8")
            matches = EXTERNAL_URL_RE.findall(text)
            self.assertEqual(matches, [], f"{path} contains external URLs: {matches}")
            lowered = text.lower()
            self.assertNotIn("fonts.googleapis.com", lowered)
            self.assertNotIn("fonts.gstatic.com", lowered)
            self.assertNotIn("cdn.", lowered)

    def test_manifest_lists_bundled_woff2_fonts(self) -> None:
        manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
        files = manifest["fonts"]["files"]
        self.assertGreaterEqual(len(files), 6)
        for row in files:
            path = ROOT / row["filename"]
            self.assertTrue(path.is_file(), path)
            data = path.read_bytes()
            self.assertEqual(data[:4], b"wOF2")
            self.assertEqual(len(data), row["bytes"])


if __name__ == "__main__":
    unittest.main()
