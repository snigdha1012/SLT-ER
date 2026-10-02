"""Hidden history: opening message, verbatim Gatekeeper answers, and the v3 checklist gate."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from clinical_skill_loop.agent.gatekeeper import NOT_DOCUMENTED, Gatekeeper, case_message, opening_count, sentences
from clinical_skill_loop.orchestrator import PanelSettings
from clinical_skill_loop.orchestrator.panel import Ledger, PanelState, next_prompt, parse_decision
from clinical_skill_loop.orchestrator.settings import load_panel

HISTORY = ("Ms. ___ is a 45 year old woman with obesity presenting with abdominal pain. "
           "The pain began two days ago around the umbilicus. It later moved to the right lower quadrant. "
           "She reports nausea and anorexia. She denies alcohol use.")


class FakeGatekeeperServer:
    def __init__(self, reply):
        outer = self
        self.requests = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                outer.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                body = json.dumps({"choices": [{"message": {"content": reply}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.endpoint = f"http://127.0.0.1:{self.server.server_port}/v1"

    def close(self):
        self.server.shutdown()


class GatekeeperTests(unittest.TestCase):
    def test_opening_shows_only_the_first_sentences(self):
        parts = sentences(HISTORY)
        self.assertEqual(len(parts), 5)
        self.assertEqual(opening_count(parts), 1)          # 13 words already
        message = case_message(HISTORY)
        self.assertIn("presenting with abdominal pain", message)
        self.assertNotIn("right lower quadrant", message)
        self.assertIn("ask_question", message)
        self.assertEqual(opening_count(["Pain.", "Vomiting since yesterday.", "Fever."]), 2)

    def test_model_picks_sentences_and_answers_are_verbatim(self):
        fake = FakeGatekeeperServer('{"sentences": [3, 99]}')
        try:
            gate = Gatekeeper(HISTORY, fake.endpoint, "m")
            answer = gate.ask("Did the pain move?")
        finally:
            fake.close()
        self.assertEqual(answer["answer"], ["It later moved to the right lower quadrant."])
        self.assertIn("3. It later moved", fake.requests[0]["messages"][1]["content"])
        self.assertEqual(gate.calls[0]["method"], "gatekeeper")

    def test_empty_selection_is_not_documented(self):
        fake = FakeGatekeeperServer('{"sentences": []}')
        try:
            answer = Gatekeeper(HISTORY, fake.endpoint, "m").ask("Any recent travel?")
        finally:
            fake.close()
        self.assertEqual(answer["answer"], NOT_DOCUMENTED)

    def test_unusable_reply_or_no_model_falls_back_to_keywords(self):
        fake = FakeGatekeeperServer("I think the pain moved.")
        try:
            gate = Gatekeeper(HISTORY, fake.endpoint, "m")
            answer = gate.ask("Does she drink alcohol?")
        finally:
            fake.close()
        self.assertEqual(answer["answer"], ["She denies alcohol use."])
        self.assertEqual(gate.calls[0]["method"], "keywords")
        self.assertEqual(Gatekeeper(HISTORY).ask("Any rashes?")["answer"], NOT_DOCUMENTED)


class V3GateTests(unittest.TestCase):
    def test_actions_and_aliases_parse(self):
        line = 'DECISION: {"action": "%s", "leading_diagnosis": "x", "confidence": 0.5}'
        self.assertEqual(parse_decision(line % "ask_questions").action, "ask_questions")
        self.assertEqual(parse_decision(line % "request_tests").action, "order_tests")

    def test_gate_requires_questions_imaging_list_and_listed_studies(self):
        panel = PanelSettings(min_evidence_rounds=1, challenger_review=False, workup_check=True,
                              history_check=True, imaging_list_check=True, max_workup_nudges=5)
        state = PanelState(round=1, evidence_rounds=1)
        ledger = state.ledger
        ledger.add("mcp__clinical__physical_examination", {}, "exam")
        ledger.add("mcp__clinical__laboratory_tests", {"tests": ["CBC", "CMP", "Lipase"]}, json.dumps({"tests": []}))
        diagnose = parse_decision('DECISION: {"action": "diagnose", "leading_diagnosis": "x", "confidence": 0.95}')
        first = next_prompt(diagnose, 0, panel, state)
        self.assertIn("history questions", first)
        self.assertIn("call list_imaging", first)
        ledger.add("mcp__clinical__ask_question", {"question": "q"}, "{}")
        ledger.add("mcp__clinical__list_imaging", {}, json.dumps({"studies": [
            {"region": "Abdomen", "modality": "CT", "count": 1}, {"region": "Abdomen", "modality": "Ultrasound", "count": 1},
            {"region": "Abdomen", "modality": "Radiograph", "count": 2}, {"region": "Chest", "modality": "Radiograph", "count": 1}]}))
        self.assertEqual(ledger.missing_workup(True, True),
                         ["listed abdominal imaging not yet read: CT, Ultrasound (request each with imaging, region Abdomen)"])
        ledger.add("mcp__clinical__imaging", {"region": "Abdomen", "modality": "CT"}, '{"text": "r"}')
        ledger.add("mcp__clinical__imaging", {"region": "Abdomen", "modality": "US"}, '{"text": "r"}')
        self.assertEqual(ledger.missing_workup(True, True), [])
        self.assertIsNone(next_prompt(diagnose, 0, panel, state))

    def test_empty_question_round_is_flagged(self):
        state = PanelState(round=1)
        prompt = next_prompt(parse_decision('DECISION: {"action": "ask_questions", "leading_diagnosis": "x", '
                                            '"confidence": 0.3}'), 0, PanelSettings(), state)
        self.assertIn("asked nothing", prompt)

    def test_v3_checks_need_the_workup_gate(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "p.toml"
            path.write_text("[panel]\nhistory_check = true\n")
            with self.assertRaises(ValueError):
                load_panel(path)
            path.write_text("[panel]\nworkup_check = true\nhistory_check = true\nimaging_list_check = true\n")
            self.assertTrue(load_panel(path).imaging_list_check)
            self.assertTrue(load_panel(Path("configs/orchestrator/panel-v3.toml")).history_check)


if __name__ == "__main__":
    unittest.main()
