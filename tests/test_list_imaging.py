"""list_imaging: studies usable directly with the imaging tool; always exposed; ledger waiver."""

import json
import unittest

from clinical_skill_loop.agent.imaging_catalog import list_imaging
from clinical_skill_loop.agent.patch import ALLOWED_TOOLS
from clinical_skill_loop.agent.tools import ClinicalTools
from clinical_skill_loop.orchestrator.panel import Ledger
from test_clinical import synthetic_case


class ListImagingTests(unittest.TestCase):
    def test_entries_round_trip_through_the_imaging_tool(self):
        case = synthetic_case()
        listed = list_imaging(case)
        self.assertEqual(listed["studies"], [{"region": "Abdomen", "modality": "CT", "count": 2}])
        self.assertNotIn("exam_name", json.dumps(listed))
        tools = ClinicalTools(case)
        study = listed["studies"][0]
        texts = [tools.imaging(study["region"], study["modality"]) for _ in range(study["count"] + 1)]
        self.assertTrue(all("text" in t for t in texts[:-1]))
        self.assertIn("status", texts[-1])

    def test_count_includes_modalities_the_imaging_tool_maps_to_a_broad_one(self):
        case = synthetic_case()
        case.radiology = [{"region": "Abdomen", "modality": "Radiograph", "exam_name": "x", "text": "a"},
                          {"region": "Abdomen", "modality": "ERCP", "exam_name": "y", "text": "b"}]
        counts = {s["modality"]: s["count"] for s in list_imaging(case)["studies"]}
        self.assertEqual(counts, {"ERCP": 1, "Radiograph": 2})

    def test_empty_list_says_nothing_was_recorded(self):
        case = synthetic_case()
        case.radiology = []
        self.assertIn("No imaging", list_imaging(case)["status"])

    def test_tool_is_always_allowed(self):
        self.assertIn("mcp__clinical__list_imaging", ALLOWED_TOOLS)

    def test_ledger_waives_imaging_when_none_is_listed(self):
        ledger = Ledger()
        ledger.add("mcp__clinical__list_imaging", {}, json.dumps({"studies": [
            {"region": "Chest", "modality": "Radiograph", "count": 1}]}))
        self.assertFalse(any(m.startswith("abdominal imaging") for m in ledger.missing_workup()))
        listed = Ledger()
        listed.add("mcp__clinical__list_imaging", {}, json.dumps({"studies": [
            {"region": "Abdomen", "modality": "CT", "count": 1}]}))
        self.assertTrue(any(m.startswith("abdominal imaging") for m in listed.missing_workup()))


if __name__ == "__main__":
    unittest.main()
