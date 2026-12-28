"""Milestone regression checks for ALL 58/58 people (#01-#58, 68 articles) in TEST 0.3.6-all58."""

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
    "viswanathan-anand",
    "adolf-anderssen",
    "efim-bogoljubow",
    "mikhail-botvinnik",
    "david-bronstein",
    "magnus-carlsen",
)

NEW_CIT_PREFIXES = (
    "CIT-P01-", "CIT-P02-", "CIT-P03-", "CIT-P04-", "CIT-P05-", "CIT-P06-",
)

ALL_58_QUERIES = (
    ("Anand", "viswanathan-anand"),
    ("Anderssen", "adolf-anderssen"),
    ("Bogoljubow", "efim-bogoljubow"),
    ("Botvinnik", "mikhail-botvinnik"),
    ("Bronstein", "david-bronstein"),
    ("Carlsen", "magnus-carlsen"),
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
    ("Petrosian", "tigran-petrosian"),
    ("Philidor", "francois-andre-danican-philidor"),
    ("Pillsbury", "harry-nelson-pillsbury"),
    ("Ponomariov", "ruslan-ponomariov"),
    ("Reshevsky", "samuel-reshevsky"),
    ("Réti", "richard-reti"),
    ("Rubinstein", "akiba-rubinstein"),
    ("Smyslov", "vasily-smyslov"),
    ("Spassky", "boris-spassky"),
    ("Staunton", "howard-staunton"),
    ("Stefanova", "antoaneta-stefanova"),
    ("Steinitz", "wilhelm-steinitz"),
    ("Sultan Khan", "mir-sultan-khan"),
    ("Tal", "mikhail-tal"),
    ("Tarrasch", "siegbert-tarrasch"),
    ("Tartakower", "savielly-tartakower"),
    ("Topalov", "veselin-topalov"),
    ("Ushenina", "anna-ushenina"),
    ("Xie Jun", "xie-jun"),
    ("Xu Yuhua", "xu-yuhua"),
    ("Zhu Chen", "zhu-chen"),
    ("Zukertort", "johannes-zukertort"),
)


class All58MilestoneTests(unittest.TestCase):
    def test_68_articles_12_stubs_and_all_10_dups_reconciled(self) -> None:
        articles_doc = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))
        articles = articles_doc["articles"]
        stubs = articles_doc["stubs"]
        entities = json.loads((CONTENT / "entities.json").read_text(encoding="utf-8"))["entries"]
        catalog = json.loads((CONTENT / "catalog.json").read_text(encoding="utf-8"))["entries"]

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

        # Tartakower IM-01 still preserved
        tart = next(a for a in articles if a["slug"] == "savielly-tartakower")
        self.assertEqual(tart.get("image_id"), "IM-01")

    def test_required_facts_and_23_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        self.assertIn("5000017", by_slug["viswanathan-anand"])
        self.assertIn("6½–4½", by_slug["viswanathan-anand"])
        self.assertIn("3–8", by_slug["adolf-anderssen"])
        self.assertIn("+2 −7 =2", by_slug["adolf-anderssen"])
        self.assertIn("not three wins", by_slug["adolf-anderssen"])
        self.assertIn("15½ / 20", by_slug["efim-bogoljubow"])
        self.assertIn("Bogo-Indian", by_slug["efim-bogoljubow"])
        self.assertIn("1951", by_slug["mikhail-botvinnik"])
        self.assertIn("1963", by_slug["mikhail-botvinnik"])
        self.assertIn("Bila Tserkva", by_slug["david-bronstein"])
        self.assertIn("Minsk", by_slug["david-bronstein"])
        self.assertIn("Zurich International Chess Tournament, 1953", by_slug["david-bronstein"])
        self.assertIn("1503014", by_slug["magnus-carlsen"])
        self.assertIn("2882", by_slug["magnus-carlsen"])
        self.assertIn("relinquished", by_slug["magnus-carlsen"])
        self.assertIn("2026 FIDE Freestyle", by_slug["magnus-carlsen"])

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 23)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])

    def test_all_58_biographies_rank_first_and_surnames_exact(self) -> None:
        expected_sorts = {
            "person.viswanathan-anand": ("Anand, Viswanathan", "A"),
            "person.adolf-anderssen": ("Anderssen, Adolf", "A"),
            "person.efim-bogoljubow": ("Bogoljubow, Efim", "B"),
            "person.mikhail-botvinnik": ("Botvinnik, Mikhail", "B"),
            "person.david-bronstein": ("Bronstein, David", "B"),
            "person.magnus-carlsen": ("Carlsen, Magnus", "C"),
            "person.dommaraju-gukesh": ("Gukesh, Dommaraju", "G"),
            "person.mir-sultan-khan": ("Sultan Khan, Mir", "S"),
            "person.xie-jun": ("Xie, Jun", "X"),
            "person.xu-yuhua": ("Xu, Yuhua", "X"),
            "person.zhu-chen": ("Zhu, Chen", "Z"),
        }
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "a58.sqlite", DATA / "seed.json")
            try:
                db.populate_extra_search(conn, DATA)
                entries = {e["id"]: e for e in db.list_entries(conn)}
                for eid, (sort_name, letter) in expected_sorts.items():
                    self.assertEqual(entries[eid]["sort_name"], sort_name, eid)
                    self.assertEqual(entries[eid]["letter"], letter, eid)
                for q, slug in ALL_58_QUERIES:
                    hits = db.search(conn, q, limit=10)
                    self.assertTrue(hits, q)
                    self.assertEqual(hits[0]["id"], f"person.{slug}", f"{q} -> {hits[:3]}")
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
