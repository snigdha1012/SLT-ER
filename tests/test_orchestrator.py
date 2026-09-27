"""MAI-DxO-style panel: decision parsing, acceptance gate, costs, and multi-round driving."""

import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from clinical_skill_loop.agent.harness import run_session
from clinical_skill_loop.agent.settings import HarnessSettings
from clinical_skill_loop.orchestrator import PanelDriver, PanelSettings, load_panel, render_panel_prompt
from clinical_skill_loop.orchestrator.costs import call_cost
from clinical_skill_loop.orchestrator.panel import Ledger, PanelState, next_prompt, parse_decision


def decision_text(action, confidence=0.9, leading="Acute appendicitis"):
    return ("Dr. Hypothesis: A 0.9\n" + "DECISION: " +
            json.dumps({"action": action, "leading_diagnosis": leading, "confidence": confidence}))


def tool_event(name, arguments):
    return {"type": "tool/call", "data": {"name": name, "arguments": json.dumps(arguments)}}


class PanelTests(unittest.TestCase):
    def test_parse_decision_reads_last_valid_line(self):
        text = decision_text("order_tests", 0.4) + "\n" + decision_text("diagnose", 1.7)
        self.assertEqual(parse_decision(text).action, "diagnose")
        self.assertEqual(parse_decision(text).confidence, 1.0)
        self.assertEqual(parse_decision("no decision here").action, "missing")
        self.assertEqual(parse_decision('DECISION: {"action": "guess"}').action, "missing")

    def test_gate_requires_evidence_confidence_and_one_challenge(self):
        panel = PanelSettings(min_evidence_rounds=2, confidence_threshold=0.8)
        state = PanelState(round=1, evidence_rounds=1)
        self.assertIn("evidence round", next_prompt(parse_decision(decision_text("diagnose")), 0, panel, state))
        state.evidence_rounds = 2
        self.assertIn("below 0.80", next_prompt(parse_decision(decision_text("diagnose", 0.5)), 0, panel, state))
        self.assertIn("Challenger", next_prompt(parse_decision(decision_text("diagnose")), 0, panel, state))
        self.assertTrue(state.challenged)
        self.assertIsNone(next_prompt(parse_decision(decision_text("diagnose")), 0, panel, state))

    def test_checklist_catches_missing_calls_and_budget_forces_diagnosis(self):
        panel = PanelSettings(budget_usd=500)
        state = PanelState(round=1)
        self.assertIn("no observation was ordered", next_prompt(parse_decision(decision_text("order_tests")), 0, panel, state))
        state.spent_usd = 600
        self.assertIn("budget is exhausted", next_prompt(parse_decision(decision_text("order_tests")), 1, panel, state))
        self.assertIsNone(next_prompt(parse_decision(decision_text("diagnose", 0.1)), 0, panel, state))

    def test_costs_and_prompt_rendering(self):
        self.assertEqual(call_cost("mcp__clinical__laboratory_tests", {"tests": ["CBC", "Lipase"]}), 100)
        self.assertEqual(call_cost("mcp__clinical__imaging", {"region": "Abdomen", "modality": "CT"}), 1200)
        self.assertEqual(call_cost("skill", {}), 0)
        rendered = render_panel_prompt("{{max_tests}} / {{confidence_threshold}}", PanelSettings())
        self.assertEqual(rendered, "3 / 0.85")

    def test_ledger_separates_obtained_and_unrecorded_observations(self):
        ledger = Ledger()
        ledger.add("mcp__clinical__physical_examination", {}, "Abd: tender RLQ")
        labs = {"tests": [{"requested": "CBC", "results": [{"test": "WBC"}]},
                          {"requested": "CRP", "status": "Not available or name not recognized."}]}
        ledger.add("mcp__clinical__laboratory_tests", {"tests": ["CBC", "CRP"]}, json.dumps(labs))
        ledger.add("mcp__clinical__laboratory_tests", {"tests": ["crp"]}, json.dumps(
            {"tests": [{"requested": "crp", "status": "Not available or name not recognized."}]}))
        ledger.add("mcp__clinical__imaging", {"region": "Abdomen", "modality": "MRI"},
                   '{"status": "No further report available for this region and modality."}')
        self.assertEqual(ledger.obtained, ["physical examination", "CBC"])
        self.assertEqual(ledger.unavailable, ["CRP", "imaging Abdomen MRI"])
        state = PanelState(round=1, evidence_rounds=1, ledger=ledger)
        prompt = next_prompt(parse_decision(decision_text("order_tests")), 1, PanelSettings(), state)
        self.assertIn("do not re-request under other names): CRP, imaging Abdomen MRI", prompt)

    def test_workup_gate_names_missing_items_and_accepts_unrecorded_attempts(self):
        panel = PanelSettings(min_evidence_rounds=1, challenger_review=False, workup_check=True)
        state = PanelState(round=1, evidence_rounds=1)
        state.ledger.add("mcp__clinical__physical_examination", {}, "exam")
        state.ledger.add("mcp__clinical__laboratory_tests", {"tests": ["CBC", "LFTs"]},
                         json.dumps({"tests": [{"requested": "CBC", "results": [{"test": "WBC"}]},
                                               {"requested": "LFTs", "results": [{"test": "ALT"}]}]}))
        state.ledger.add("mcp__clinical__imaging", {"region": "Abdomen", "modality": "US"},
                         '{"status": "No further report available for this region and modality."}')
        prompt = next_prompt(parse_decision(decision_text("diagnose")), 0, panel, state)
        self.assertIn("lipase", prompt)
        self.assertIn("not recorded: ultrasound; request ct", prompt)
        self.assertNotIn("physical examination;", prompt)
        state.ledger.add("mcp__clinical__laboratory_tests", {"tests": ["Lipase"]},
                         json.dumps({"tests": [{"requested": "Lipase", "status": "Not available or name not recognized."}]}))
        state.ledger.add("mcp__clinical__imaging", {"region": "RUQ", "modality": "CT abdomen"}, '{"text": "report"}')
        self.assertEqual(state.ledger.missing_workup(), [])
        self.assertIsNone(next_prompt(parse_decision(decision_text("diagnose")), 0, panel, state))

    def test_workup_gate_gives_up_after_its_nudge_budget(self):
        panel = PanelSettings(min_evidence_rounds=1, challenger_review=False, workup_check=True, max_workup_nudges=1)
        state = PanelState(round=1, evidence_rounds=1)
        self.assertIn("incomplete", next_prompt(parse_decision(decision_text("diagnose")), 0, panel, state))
        self.assertIsNone(next_prompt(parse_decision(decision_text("diagnose")), 0, panel, state))

    def test_load_panel_validates(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "panel.toml"
            path.write_text("[panel]\nmax_rounds = 4\nmin_evidence_rounds = 2\n")
            self.assertEqual(load_panel(path).max_rounds, 4)
            path.write_text("[panel]\nmax_rounds = 2\nmin_evidence_rounds = 3\n")
            with self.assertRaises(ValueError):
                load_panel(path)
            path.write_text("[panel]\nunknown = 1\n")
            with self.assertRaises(ValueError):
                load_panel(path)


class DriverTests(unittest.TestCase):
    def run_driver(self, replies, panel):
        prompts = []

        class Harness:
            def __init__(self, **kwargs):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def run(self, prompt, session_id=None, on_notification=None):
                prompts.append((prompt, session_id))
                text, events = replies.pop(0)
                return types.SimpleNamespace(final_response=text, finish_reason="completed", events=events)

        with tempfile.TemporaryDirectory() as temp, \
                patch.dict("sys.modules", {"deepseek_harness": types.SimpleNamespace(DeepSeekHarness=Harness)}):
            result = run_session(Path(temp), "http://127.0.0.1:1/v1", HarnessSettings(), None,
                                 "Patient history:\nRLQ pain", driver=PanelDriver(panel))
        return result, prompts

    def test_rounds_share_one_session_and_end_with_final_answer(self):
        lab = [tool_event("mcp__clinical__laboratory_tests", {"tests": ["CBC"]})]
        final = '{"diagnosis": "Acute appendicitis", "treatment": "Appendectomy"}'
        replies = [(decision_text("diagnose"), []),            # too early: no evidence
                   (decision_text("order_tests"), lab),
                   (decision_text("diagnose"), []),            # challenger review
                   (decision_text("diagnose"), []),            # accepted
                   (final, [])]
        result, prompts = self.run_driver(replies, PanelSettings(min_evidence_rounds=1))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["final_response"], final)
        self.assertEqual(len({session for _, session in prompts}), 1)
        self.assertIn("RLQ pain", prompts[0][0])
        self.assertIn("Return only one JSON object", prompts[-1][0])
        summary = result["orchestrator"]
        self.assertEqual((summary["round_count"], summary["evidence_rounds"]), (4, 1))
        self.assertEqual((summary["stop_reason"], summary["challenged"]), ("accepted", True))
        self.assertEqual(summary["estimated_cost_usd"], 50)

    def test_max_rounds_forces_final_answer(self):
        lab = [tool_event("mcp__clinical__laboratory_tests", {"tests": ["CBC"]})]
        replies = [(decision_text("order_tests"), lab)] * 3 + [('{"diagnosis": "x", "treatment": "y"}', [])]
        result, prompts = self.run_driver(list(replies), PanelSettings(max_rounds=3, min_evidence_rounds=1))
        self.assertEqual(len(prompts), 4)
        self.assertEqual(result["orchestrator"]["stop_reason"], "max_rounds")


if __name__ == "__main__":
    unittest.main()
