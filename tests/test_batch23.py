"""Regression checks for Batch 23 (#09-#12, #14-#23) & FTS5 ranking in TEST 0.3.1-batch23."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chessopedia import db

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

BATCH23_SLUGS = (
    "louis-charles-mahe-de-la-bourdonnais",
    "ding-liren",
    "max-euwe",
    "reuben-fine",
    "nona-gaprindashvili",
    "dommaraju-gukesh",
    "hou-yifan",
    "anatoly-karpov",
    "rustam-kasimdzhanov",
    "garry-kasparov",
    "paul-keres",
    "alexander-khalifman",
    "koneru-humpy",
    "viktor-korchnoi",
)

ALL_17_QUERIES = (
    ("Chiburdanidze", "maia-chiburdanidze"),
    ("Maia Chiburdanidze", "maia-chiburdanidze"),
    ("Chigorin", "mikhail-chigorin"),
    ("Mikhail Chigorin", "mikhail-chigorin"),
    ("La Bourdonnais", "louis-charles-mahe-de-la-bourdonnais"),
    ("Louis-Charles Mahé de La Bourdonnais", "louis-charles-mahe-de-la-bourdonnais"),
    ("Ding", "ding-liren"),
    ("Ding Liren", "ding-liren"),
    ("Euwe", "max-euwe"),
    ("Max Euwe", "max-euwe"),
    ("Fine", "reuben-fine"),
    ("Reuben Fine", "reuben-fine"),
    ("Fischer", "bobby-fischer"),
    ("Bobby Fischer", "bobby-fischer"),
    ("Gaprindashvili", "nona-gaprindashvili"),
    ("Nona Gaprindashvili", "nona-gaprindashvili"),
    ("Gukesh", "dommaraju-gukesh"),
    ("Dommaraju Gukesh", "dommaraju-gukesh"),
    ("Hou", "hou-yifan"),
    ("Hou Yifan", "hou-yifan"),
    ("Karpov", "anatoly-karpov"),
    ("Anatoly Karpov", "anatoly-karpov"),
    ("Kasimdzhanov", "rustam-kasimdzhanov"),
    ("Rustam Kasimdzhanov", "rustam-kasimdzhanov"),
    ("Kasparov", "garry-kasparov"),
    ("Garry Kasparov", "garry-kasparov"),
    ("Keres", "paul-keres"),
    ("Paul Keres", "paul-keres"),
    ("Khalifman", "alexander-khalifman"),
    ("Alexander Khalifman", "alexander-khalifman"),
    ("Koneru", "koneru-humpy"),
    ("Humpy", "koneru-humpy"),
    ("Koneru Humpy", "koneru-humpy"),
    ("Korchnoi", "viktor-korchnoi"),
    ("Viktor Korchnoi", "viktor-korchnoi"),
)

NEW_CIT_PREFIXES = (
    "CIT-P09-", "CIT-P10-", "CIT-P11-", "CIT-P12-", "CIT-P14-",
    "CIT-P15-", "CIT-P16-", "CIT-P17-", "CIT-P18-", "CIT-P19-",
    "CIT-P20-", "CIT-P21-", "CIT-P22-", "CIT-P23-",
)


class Batch23IntegrationTests(unittest.TestCase):
    def test_all_27_articles_reconciled_with_zero_duplicate_routes(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)
        self.assertEqual(len(catalog), 1233)

        for slug in BATCH23_SLUGS:
            art = next(a for a in articles if a["slug"] == slug)
            self.assertEqual(art["completeness"], "unverified", slug)
            self.assertIsNone(art.get("image_id"), slug)
            self.assertEqual(
                [e["id"] for e in entities if e.get("route") == f"#/article/{slug}"],
                [f"person.{slug}"],
                slug,
            )
            self.assertFalse(any(s["slug"] == slug for s in stubs), slug)
            cat = next(c for c in catalog if c["slug"] == slug)
            self.assertTrue(cat["full_article"], slug)
            self.assertFalse(cat["encyclopedia_stub"], slug)
            self.assertEqual(cat["route"], f"#/article/{slug}", slug)

    def test_required_historical_and_2026_facts_preserved(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        # #09 La Bourdonnais: birth dispute & 82 vs 85 McDonnell game gap
        lb = by_slug["louis-charles-mahe-de-la-bourdonnais"]
        for needle in ("1795", "1796", "May 25, 1797", "43–26", "45–27", "82", "85"):
            self.assertIn(needle, lb)

        # #15 Gukesh: 2024-2026 reign, Sindarov 7½–5½, +3 −1 =9, Geneva Dec 10, 2026
        dg = by_slug["dommaraju-gukesh"]
        for needle in ("2024–2026", "Sindarov", "7½–5½", "+3 −1 =9", "December 10, 2026", "Geneva"):
            self.assertIn(needle, dg)

        # #17 Karpov: FIDE ID 4100026
        self.assertIn("4100026", by_slug["anatoly-karpov"])

        # #22 Koneru Humpy: 2025 bronze and late-December 2026 event flagged pending
        kh = by_slug["koneru-humpy"]
        self.assertIn("2025", kh)
        self.assertIn("Bronze", kh)
        self.assertIn("2026", kh)
        self.assertIn("pending", kh.lower())

        # All 71 new bibliography entries remain pending with HOLD rights and honest notes
        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 71)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])
            self.assertIn("search_web summary, direct-fetch pending, 2026-12-27.", src["notes"], src["id"])

        compiled_bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        self.assertEqual(len(compiled_bib), 625)

    def test_all_17_integrated_biographies_rank_first_in_fts5(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "rank.sqlite", DATA / "seed.json")
            try:
                db.populate_extra_search(conn, DATA)
                for query, slug in ALL_17_QUERIES:
                    hits = db.search(conn, query, limit=10)
                    self.assertTrue(hits, f"No hits for {query!r}")
                    self.assertEqual(
                        hits[0]["id"],
                        f"person.{slug}",
                        f"{query!r} ranked {hits[0]['id']!r} instead of person.{slug} (top5={[h['id'] for h in hits[:5]]})",
                    )
            finally:
                conn.close()

    def test_person_entries_sorted_by_surname_with_explicit_sort_name(self) -> None:
        expected = {
            "person.boris-spassky": ("Spassky, Boris", "S"),
            "person.maia-chiburdanidze": ("Chiburdanidze, Maia", "C"),
            "person.ding-liren": ("Ding, Liren", "D"),
            "person.hou-yifan": ("Hou, Yifan", "H"),
            "person.koneru-humpy": ("Koneru, Humpy", "K"),
            "person.louis-charles-mahe-de-la-bourdonnais": ("La Bourdonnais, Louis-Charles Mahé de", "L"),
            "person.judit-polgar": ("Polgár, Judit", "P"),
            "person.jose-raul-capablanca": ("Capablanca, José Raúl", "C"),
            "person.dommaraju-gukesh": ("Gukesh, Dommaraju", "G"),
        }
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "az.sqlite", DATA / "seed.json")
            try:
                entries = db.list_entries(conn)
                by_id = {e["id"]: e for e in entries}
                for eid, (sort_name, letter) in expected.items():
                    row = by_id[eid]
                    self.assertEqual(row["sort_name"], sort_name, eid)
                    self.assertEqual(row["letter"], letter, eid)
                # Non-person entries continue sorting by title
                self.assertEqual(by_id["place.budapest"]["letter"], "B")
                self.assertEqual(by_id["opening.reti-opening"]["letter"], "R")
                # Every person entry has an explicit sort_name and list_entries is sorted diacritic-insensitively
                people = [e for e in entries if e["kind"] == "person"]
                self.assertEqual(len(people), 266)
                sort_keys = [db.fold_diacritics(e["sort_name"]).lower() for e in people]
                self.assertEqual(sort_keys, sorted(sort_keys))
                # Catalog JSON also carries sort_name on every person row
                catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]
                cat_people = [c for c in catalog if c["kind"] == "person"]
                self.assertTrue(cat_people)
                self.assertTrue(all(c.get("sort_name") for c in cat_people))
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
