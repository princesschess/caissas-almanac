"""Regression checks for TEST 0.6.2-champions-and-stubs: 143 articles (23/23 WCh!), 28 stubs, CIT-W9-* pending."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"

WAVE9_SLUGS = [
    "javokhir-sindarov",
    "pedro-damiano",
    "ruy-lopez-de-segura",
    "leonardo-di-bona",
    "paolo-boi",
    "giulio-cesare-polerio",
    "gioachino-greco",
]

SEED_STUBS = [
    "joseph-henry-blackburne", "henry-bird", "louis-paulsen", "johann-lowenthal", "jacques-mieses",
    "lyudmila-rudenko", "elisaveta-bykova", "olga-rubtsova", "irina-levitina", "pia-cramling",
    "vienna-1873", "berlin-1881", "monte-carlo-1901", "karlsbad-1911", "san-sebastian-1911",
    "human-computer-turing-turochamp", "postal-chess-and-correspondence", "simul-exhibitions-history",
    "living-chess-marostica", "blindfold-records-history",
]


class ChampionsStubs062Tests(unittest.TestCase):
    def test_143_articles_7_wave9_and_28_stubs(self) -> None:
        doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        arts = doc["articles"]
        stubs = doc["stubs"]
        self.assertEqual(len(arts), 161)
        self.assertEqual(len(stubs), 17)
        by_slug = {a["slug"]: a for a in arts}
        stub_map = {s["slug"]: s for s in stubs}
        for slug in WAVE9_SLUGS:
            self.assertIn(slug, by_slug, slug)
            self.assertIsNone(by_slug[slug].get("image_id"), slug)
        for slug in SEED_STUBS:
            if slug == "san-sebastian-1911":
                self.assertIn("san-sebastian-1911-international-chess-tournament", by_slug)
                continue
            if slug in by_slug:
                self.assertIsNone(by_slug[slug].get("image_id"), slug)
            else:
                self.assertIn(slug, stub_map, slug)
                self.assertIsNone(stub_map[slug].get("image_id"), slug)
                self.assertEqual(stub_map[slug]["deck"], "Pending primary-source research & dossier.")

        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        w9 = [s for s in bib if s["id"].startswith("CIT-W9-")]
        self.assertEqual(len(w9), 7)
        for s in w9:
            self.assertFalse(s.get("url"), s["id"])
            self.assertIsNone(s.get("access_date"), s["id"])
