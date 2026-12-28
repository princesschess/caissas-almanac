"""Regression checks for TEST 0.5.8-meanwhile-polish: 58 world notes (35/35 timeline), #/backups move, book cards, citation register, Grand Register controls."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"


class MeanwhilePolish058Tests(unittest.TestCase):
    def test_58_world_notes_cover_all_35_timeline_milestones(self) -> None:
        wn = json.loads((CONTENT / "world_notes.json").read_text(encoding="utf-8"))["notes"]
        self.assertEqual(len(wn), 58)
        tl = json.loads((CONTENT / "timeline.json").read_text(encoding="utf-8"))["events"]
        covered = {eid for n in wn for eid in (n.get("entity_ids") or [])}
        missing = [e["id"] for e in tl if e["entity_id"] not in covered]
        self.assertEqual(missing, [])

        bib = json.loads((CONTENT / "bibliography.json").read_text(encoding="utf-8"))["sources"]
        mw = [s for s in bib if s["id"].startswith("CIT-MW-")]
        self.assertEqual(len(mw), 48)
        for s in mw:
            self.assertFalse(s.get("url"), s["id"])
            self.assertIsNone(s.get("access_date"), s["id"])

    def test_backups_moved_off_library_and_ui_controls_wired(self) -> None:
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="#/backups" data-testid="more-backups"', html)

        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('else if (view === "backups") renderBackups();', js)
        self.assertIn("function humanRightsLabel(", js)
        self.assertIn("HOLD · Pre-1931 (Scan Pending)", js)
        self.assertIn('data-testid="citation-controls"', js)
        self.assertIn('data-testid="citation-show-more"', js)
        self.assertIn("chessopedia-view-citations", js)
        self.assertIn('data-testid="index-controls"', js)
        self.assertIn('data-testid="index-quick-filter"', js)
        self.assertIn('["stubs", "Stubs only"]', js)
        self.assertIn('event.avro-1938', js)
        self.assertIn('event.st-petersburg-1914', js)
