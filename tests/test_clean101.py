"""Regression checks for Kit's 3 final polish items in TEST 0.4.2-clean101."""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Clean101PolishTests(unittest.TestCase):
    def test_f01_app_shell_grid_column_and_narrow_large_overrides(self) -> None:
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn("grid-template-columns: minmax(0, 1fr);", css)
        self.assertIn("overflow-x: hidden;", css)
        self.assertIn('html[data-text="large"] .search-form input', css)
        self.assertIn(".az-strip", css)
        self.assertIn(".crumb-row", css)

    def test_ux_b_event_sub_caption(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("No archival photograph is bundled until item-level rights are cleared.", js)
        self.assertIn("No portrait is bundled until item-level rights are cleared.", js)

    def test_ux_a_dynamic_typeahead_group_ordering(self) -> None:
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        start = js.index("function sortTypeaheadGroups(")
        end = js.index("function renderTypeahead(")
        fn = js[start:end]
        script = f"""
{fn}
const groups = [
  {{ kind: "person", label: "PEOPLE", results: [{{ id: "person.bobby-fischer" }}] }},
  {{ kind: "event", label: "EVENTS", results: [{{ id: "event.world-chess-championship-1972" }}] }},
];
const rankedEventFirst = [
  {{ id: "event.world-chess-championship-1972" }},
  {{ id: "person.bobby-fischer" }},
];
const rankedPersonFirst = [
  {{ id: "person.mikhail-chigorin" }},
  {{ id: "event.hastings-1895-international-chess-congress" }},
];
const chigGroups = [
  {{ kind: "person", label: "PEOPLE", results: [{{ id: "person.mikhail-chigorin" }}] }},
  {{ kind: "event", label: "EVENTS", results: [{{ id: "event.hastings-1895-international-chess-congress" }}] }},
];
console.log(JSON.stringify({{
  eventFirst: sortTypeaheadGroups(groups, rankedEventFirst).map((g) => g.kind),
  personFirst: sortTypeaheadGroups(chigGroups, rankedPersonFirst).map((g) => g.kind),
  fallback: sortTypeaheadGroups(groups, []).map((g) => g.kind),
}}));
"""
        proc = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        out = json.loads(proc.stdout)
        self.assertEqual(out["eventFirst"], ["event", "person"])
        self.assertEqual(out["personFirst"], ["person", "event"])
        self.assertEqual(out["fallback"], ["person", "event"])


if __name__ == "__main__":
    unittest.main()
