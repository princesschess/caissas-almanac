"""Regression checks for #35-#44 (49 articles, continuous #07-#45 run) in TEST 0.3.4-bio49."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from chessopedia import db

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

NEW_SLUGS = (
    "aron-nimzowitsch",
    "elisabeth-pahtz",
    "tigran-petrosian",
    "francois-andre-danican-philidor",
    "harry-nelson-pillsbury",
    "ruslan-ponomariov",
    "samuel-reshevsky",
    "richard-reti",
    "akiba-rubinstein",
    "vasily-smyslov",
)

NEW_CIT_PREFIXES = (
    "CIT-P35-", "CIT-P36-", "CIT-P37-", "CIT-P38-", "CIT-P39-",
    "CIT-P40-", "CIT-P41-", "CIT-P42-", "CIT-P43-", "CIT-P44-",
)

ALL_39_QUERIES = (
    ("Chiburdanidze", "maia-chiburdanidze"),
    ("Chigorin", "mikhail-chigorin"),
    ("La Bourdonnais", "louis-charles-mahe-de-la-bourdonnais"),
    ("Ding Liren", "ding-liren"),
    ("Euwe", "max-euwe"),
    ("Fine", "reuben-fine"),
    ("Fischer", "bobby-fischer"),
    ("Gaprindashvili", "nona-gaprindashvili"),
    ("Gukesh", "dommaraju-gukesh"),
    ("Hou Yifan", "hou-yifan"),
    ("Karpov", "anatoly-karpov"),
    ("Kasimdzhanov", "rustam-kasimdzhanov"),
    ("Kasparov", "garry-kasparov"),
    ("Keres", "paul-keres"),
    ("Khalifman", "alexander-khalifman"),
    ("Koneru Humpy", "koneru-humpy"),
    ("Korchnoi", "viktor-korchnoi"),
    ("Spassky", "boris-spassky"),
    ("Kosteniuk", "alexandra-kosteniuk"),
    ("Kramnik", "vladimir-kramnik"),
    ("Krush", "irina-krush"),
    ("Lagno", "kateryna-lagno"),
    ("Larsen", "bent-larsen"),
    ("Maróczy", "geza-maroczy"),
    ("Marshall", "frank-marshall"),
    ("McDonnell", "alexander-mcdonnell"),
    ("Morphy", "paul-morphy"),
    ("Muzychuk", "mariya-muzychuk"),
    ("Najdorf", "miguel-najdorf"),
    ("Nimzowitsch", "aron-nimzowitsch"),
    ("Pähtz", "elisabeth-pahtz"),
    ("Paehtz", "elisabeth-pahtz"),
    ("Petrosian", "tigran-petrosian"),
    ("Philidor", "francois-andre-danican-philidor"),
    ("Pillsbury", "harry-nelson-pillsbury"),
    ("Ponomariov", "ruslan-ponomariov"),
    ("Reshevsky", "samuel-reshevsky"),
    ("Réti", "richard-reti"),
    ("Reti", "richard-reti"),
    ("Rubinstein", "akiba-rubinstein"),
    ("Smyslov", "vasily-smyslov"),
)


class Bio49IntegrationTests(unittest.TestCase):
    def test_49_articles_and_reti_cross_links_preserved(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]
        games = json.loads((CONTENT / "games.json").read_text(encoding="utf-8"))["games"]
        press = json.loads((CONTENT / "press.json").read_text(encoding="utf-8"))

        self.assertEqual(len(articles), 161)
        self.assertEqual(len(stubs), 17)
        self.assertEqual(len(entities), 1343)
        self.assertEqual(len(catalog), 1233)

        for slug in NEW_SLUGS:
            art = next(a for a in articles if a["slug"] == slug)
            self.assertEqual(art["completeness"], "unverified", slug)
            self.assertIsNone(art.get("image_id"), slug)
            deck = art.get("deck") or ""
            self.assertTrue(deck, slug)
            self.assertFalse(deck.endswith("…"), slug)
            self.assertEqual(deck.count("**") % 2, 0, slug)
            self.assertEqual(deck.replace("**", "").count("*") % 2, 0, slug)
            self.assertEqual(deck.count("("), deck.count(")"), slug)
            self.assertEqual(
                [e["id"] for e in entities if e.get("route") == f"#/article/{slug}"],
                [f"person.{slug}"],
                slug,
            )
            self.assertFalse(any(s["slug"] == slug for s in stubs), slug)
            cat = next(c for c in catalog if c["slug"] == slug)
            self.assertTrue(cat["full_article"], slug)
            self.assertFalse(cat["encyclopedia_stub"], slug)

        # #42 Réti preserves opening.reti-opening, both games.json links, and all 7 press.json links
        self.assertTrue(any(e["id"] == "opening.reti-opening" for e in entities))
        g1 = next(g for g in games if g["id"] == "game.reti-capablanca-1924")
        g2 = next(g for g in games if g["id"] == "game.capablanca-reti-ny1924")
        self.assertEqual(g1["white_id"], "person.richard-reti")
        self.assertEqual(g2["black_id"], "person.richard-reti")
        reti_press = [
            p["id"]
            for p in press["newspaper_coverage"] + press["magazine_coverage"]
            if any(s["slug"] == "richard-reti" for s in p.get("related_subjects") or [])
        ]
        self.assertEqual(len(reti_press), 7)

    def test_required_facts_and_55_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        self.assertIn("withheld", by_slug["aron-nimzowitsch"])
        self.assertIn("My System", by_slug["aron-nimzowitsch"])
        self.assertIn("4641833", by_slug["elisabeth-pahtz"])
        self.assertIn("November 2022", by_slug["elisabeth-pahtz"])
        self.assertIn("Game 2", by_slug["tigran-petrosian"])
        self.assertIn("Game 1", by_slug["tigran-petrosian"])
        self.assertIn("zero audio", by_slug["francois-andre-danican-philidor"])
        self.assertIn("16½ / 21", by_slug["harry-nelson-pillsbury"])
        self.assertIn("+15 −3 =3", by_slug["harry-nelson-pillsbury"])
        self.assertIn("14103320", by_slug["ruslan-ponomariov"])
        self.assertIn("Moscow", by_slug["ruslan-ponomariov"])
        self.assertIn("7", by_slug["samuel-reshevsky"])
        self.assertIn("8", by_slug["samuel-reshevsky"])
        self.assertIn("1880", by_slug["akiba-rubinstein"])
        self.assertIn("1882", by_slug["akiba-rubinstein"])
        self.assertIn("12½ / 19", by_slug["akiba-rubinstein"])
        self.assertIn("+9 −1 =18", by_slug["vasily-smyslov"])
        self.assertIn("not undefeated", by_slug["vasily-smyslov"])
        self.assertIn("zero audio", by_slug["vasily-smyslov"])

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 55)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])

    def test_all_39_biographies_rank_first_and_surnames_exact(self) -> None:
        expected_sorts = {
            "person.aron-nimzowitsch": ("Nimzowitsch, Aron", "N"),
            "person.elisabeth-pahtz": ("Pähtz, Elisabeth", "P"),
            "person.tigran-petrosian": ("Petrosian, Tigran", "P"),
            "person.francois-andre-danican-philidor": ("Philidor, François-André Danican", "P"),
            "person.harry-nelson-pillsbury": ("Pillsbury, Harry Nelson", "P"),
            "person.ruslan-ponomariov": ("Ponomariov, Ruslan", "P"),
            "person.samuel-reshevsky": ("Reshevsky, Samuel", "R"),
            "person.richard-reti": ("Réti, Richard", "R"),
            "person.akiba-rubinstein": ("Rubinstein, Akiba", "R"),
            "person.vasily-smyslov": ("Smyslov, Vasily", "S"),
            "person.dommaraju-gukesh": ("Gukesh, Dommaraju", "G"),
        }
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "b49.sqlite", DATA / "seed.json")
            try:
                db.populate_extra_search(conn, DATA)
                entries = {e["id"]: e for e in db.list_entries(conn)}
                for eid, (sort_name, letter) in expected_sorts.items():
                    self.assertEqual(entries[eid]["sort_name"], sort_name, eid)
                    self.assertEqual(entries[eid]["letter"], letter, eid)
                for q, slug in ALL_39_QUERIES:
                    hits = db.search(conn, q, limit=10)
                    self.assertTrue(hits, q)
                    self.assertEqual(hits[0]["id"], f"person.{slug}", f"{q} -> {hits[:3]}")
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
