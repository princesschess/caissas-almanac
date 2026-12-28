"""Regression checks for #46-#58 (62 articles, continuous #07-#58 run) in TEST 0.3.5-bio62."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from chessopedia import db

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
DATA = ROOT / "data"

NEW_SLUGS = (
    "howard-staunton",
    "antoaneta-stefanova",
    "wilhelm-steinitz",
    "mir-sultan-khan",
    "mikhail-tal",
    "siegbert-tarrasch",
    "savielly-tartakower",
    "veselin-topalov",
    "anna-ushenina",
    "xie-jun",
    "xu-yuhua",
    "zhu-chen",
    "johannes-zukertort",
)

NEW_CIT_PREFIXES = (
    "CIT-P46-", "CIT-P47-", "CIT-P48-", "CIT-P49-", "CIT-P50-",
    "CIT-P51-", "CIT-P52-", "CIT-P53-", "CIT-P54-", "CIT-P55-",
    "CIT-P56-", "CIT-P57-", "CIT-P58-",
)

ALL_52_QUERIES = (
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


class Bio62IntegrationTests(unittest.TestCase):
    def test_62_articles_and_tartakower_im01_preserved(self) -> None:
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
            if slug == "savielly-tartakower":
                self.assertEqual(art.get("image_id"), "IM-01", slug)
            else:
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

    def test_required_facts_and_56_pending_citations(self) -> None:
        articles = json.loads((CONTENT / "articles.json").read_text(encoding="utf-8"))["articles"]
        by_slug = {a["slug"]: json.dumps(a, ensure_ascii=False) for a in articles}

        self.assertIn("c. April 1810", by_slug["howard-staunton"])
        self.assertIn("Nathaniel Cook", by_slug["howard-staunton"])
        self.assertIn("John Jaques of London", by_slug["howard-staunton"])
        self.assertIn("2902257", by_slug["antoaneta-stefanova"])
        self.assertIn("+10 −8 =5", by_slug["wilhelm-steinitz"])
        self.assertIn("12½–10½", by_slug["wilhelm-steinitz"])
        self.assertIn("1903", by_slug["mir-sultan-khan"])
        self.assertIn("1905", by_slug["mir-sultan-khan"])
        self.assertIn("February 2, 2024", by_slug["mir-sultan-khan"])
        self.assertIn("12½–8½", by_slug["mikhail-tal"])
        self.assertIn("8–13", by_slug["mikhail-tal"])
        self.assertIn("5½–10½", by_slug["siegbert-tarrasch"])
        self.assertIn("ggbain.36710", by_slug["savielly-tartakower"])
        self.assertIn("IM-01", by_slug["savielly-tartakower"])
        self.assertIn("2900084", by_slug["veselin-topalov"])
        self.assertIn("7½–8½", by_slug["veselin-topalov"])
        self.assertIn("14110911", by_slug["anna-ushenina"])
        self.assertIn("1½–5½", by_slug["anna-ushenina"])
        self.assertIn("8600147", by_slug["xie-jun"])
        self.assertIn("8½–6½", by_slug["xie-jun"])
        self.assertIn("8600635", by_slug["xu-yuhua"])
        self.assertIn("8600546", by_slug["zhu-chen"])
        self.assertIn("+5 −10 =5", by_slug["johannes-zukertort"])
        self.assertIn("7½–12½", by_slug["johannes-zukertort"])

        stage1_bib = json.loads((DATA / "stage1" / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        new_stage1 = [s for s in stage1_bib if s["id"].startswith(NEW_CIT_PREFIXES)]
        self.assertEqual(len(new_stage1), 56)
        for src in new_stage1:
            self.assertEqual(src["review_status"], "pending_direct_verification", src["id"])
            self.assertIsNone(src["accessed_date"], src["id"])
            self.assertIn("HOLD", src["rights_code"], src["id"])

    def test_all_52_biographies_rank_first_and_surnames_exact(self) -> None:
        expected_sorts = {
            "person.howard-staunton": ("Staunton, Howard", "S"),
            "person.antoaneta-stefanova": ("Stefanova, Antoaneta", "S"),
            "person.wilhelm-steinitz": ("Steinitz, Wilhelm", "S"),
            "person.mir-sultan-khan": ("Sultan Khan, Mir", "S"),
            "person.mikhail-tal": ("Tal, Mikhail", "T"),
            "person.siegbert-tarrasch": ("Tarrasch, Siegbert", "T"),
            "person.savielly-tartakower": ("Tartakower, Savielly", "T"),
            "person.veselin-topalov": ("Topalov, Veselin", "T"),
            "person.anna-ushenina": ("Ushenina, Anna", "U"),
            "person.xie-jun": ("Xie, Jun", "X"),
            "person.xu-yuhua": ("Xu, Yuhua", "X"),
            "person.zhu-chen": ("Zhu, Chen", "Z"),
            "person.johannes-zukertort": ("Zukertort, Johannes", "Z"),
            "person.dommaraju-gukesh": ("Gukesh, Dommaraju", "G"),
        }
        with tempfile.TemporaryDirectory() as td:
            conn = db.rebuild_database(Path(td) / "b62.sqlite", DATA / "seed.json")
            try:
                db.populate_extra_search(conn, DATA)
                entries = {e["id"]: e for e in db.list_entries(conn)}
                for eid, (sort_name, letter) in expected_sorts.items():
                    self.assertEqual(entries[eid]["sort_name"], sort_name, eid)
                    self.assertEqual(entries[eid]["letter"], letter, eid)
                for q, slug in ALL_52_QUERIES:
                    hits = db.search(conn, q, limit=10)
                    self.assertTrue(hits, q)
                    self.assertEqual(hits[0]["id"], f"person.{slug}", f"{q} -> {hits[:3]}")
            finally:
                conn.close()

    def test_typeahead_source_title_prefix_helper(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("function splitSourceTitle(", js)
        self.assertIn("typeahead-code", js)
        start = js.index("function splitSourceTitle(")
        end = js.index("function renderTypeahead(")
        fn = js[start:end]
        script = f"""
{fn}
const out = [
  splitSourceTitle("CIT-P08-MCG-02 — Mikhail Chigorin reference"),
  splitSourceTitle("GM-02 — New York 1924 Tournament Book"),
  splitSourceTitle("IM-01 — Tartakower and Edward Lasker"),
  splitSourceTitle("New York 1924 — Tournament Book"),
];
console.log(JSON.stringify(out));
"""
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(proc.stdout)
        self.assertEqual(out[0], {"code": "CIT-P08-MCG-02", "title": "Mikhail Chigorin reference"})
        self.assertEqual(out[1], {"code": "GM-02", "title": "New York 1924 Tournament Book"})
        self.assertEqual(out[2], {"code": "IM-01", "title": "Tartakower and Edward Lasker"})
        self.assertEqual(out[3], {"code": "", "title": "New York 1924 — Tournament Book"})


if __name__ == "__main__":
    unittest.main()
