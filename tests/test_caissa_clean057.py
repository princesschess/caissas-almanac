"""Regression checks for TEST 0.5.7-caissa-clean: CA-01, CA-02, cabinet contrast, timeline top padding, Pre-1900 axis."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class CaissaClean057Tests(unittest.TestCase):
    def test_ca01_stubs_flagged_directly_on_index_entries(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("const stubSlugs = new Set(", js)
        self.assertIn("stubSlugs.has(slug) ? { ...entry, isStub: true } : entry", js)
        stubs = json.loads((ROOT / "data" / "content" / "articles.json").read_text(encoding="utf-8"))["stubs"]
        self.assertEqual(len(stubs), 17)

    def test_ca02_rights_dedup_and_pub_label_cleanup(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("const rightsLabels = [...new Set(rows.map((item) => pressRightsInfo(item.rights_status).label)", js)
        self.assertIn("const pubOptionLabel = (p) =>", js)
        self.assertIn("(Pending)", js)

    def test_cabinet_kicker_contrast_and_timeline_top_padding(self) -> None:
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn(".cabinet-view .kicker {\n  color: #564622;\n}", css)
        self.assertIn("min-height: 21rem;", css)
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('const topLanes = ["34%", "20%", "6%"];', js)

    def test_pre1900_non_linear_origins_axis_shows_all_9_milestones(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn('const isOriginsAxis = state.timelineEra === "origins";', js)
        self.assertIn('const isAllErasAxis = state.timelineEra === "all";', js)
        self.assertIn('const isEvenAxis = isOriginsAxis || isAllErasAxis;', js)
        self.assertIn("is-all-eras-axis", js)
        self.assertIn("timeline-era-band", js)
        self.assertIn("const visible = mode === \"list\" || isEvenAxis", js)
        self.assertIn("is-origins-axis", js)
        self.assertIn("NON-LINEAR ORIGINS AXIS", js)
        tl = json.loads((ROOT / "data" / "content" / "timeline.json").read_text(encoding="utf-8"))["events"]
        pre1900 = [e for e in tl if e["year"] < 1900]
        self.assertEqual(len(pre1900), 9)
        self.assertEqual(len(tl), 35)
        self.assertIn("No sourced world-history notes are linked to this milestone yet.", js)
