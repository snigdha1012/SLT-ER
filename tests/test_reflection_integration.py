"""A real reflection session repairs a rejected candidate and submits its retry."""

import importlib.util
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from clinical_skill_loop.agent.settings import HarnessSettings
from clinical_skill_loop.learning.reflection import reflect


@unittest.skipUnless(importlib.util.find_spec("deepseek_harness"), "Install the baseline extra")
class ReflectionIntegrationTests(unittest.TestCase):
    def test_agent_receives_failure_repairs_and_submits_validated_skill(self):
        self.run_reflection("score-gold-trajectory")

    def test_score_only_hides_gold_from_initial_message_and_both_feedback_tools(self):
        self.run_reflection("score-only-trajectory")

    def test_trajectory_only_hides_score_and_gold_from_real_model_requests(self):
        self.run_reflection("trajectory-only")

    def run_reflection(self, feedback_mode):
        requests = []
        proposal = {"rationale": "Synthetic reusable lesson", "changes": [
            {"action": "upsert", "name": "synthetic-retry", "description": "Use for synthetic testing",
             "body": "Check the synthetic evidence."}]}
        actions = [
            ("read_case", {"position": 0}), ("list_history", {}), ("read_library", {}),
            ("validate_skills", {"proposal": {"rationale": "", "changes": []}}),
            ("validate_skills", {"proposal": proposal}),
            ("submit_skills", {"validation_id": "attempt-0002"}),
        ]

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                step = len(requests)
                requests.append(payload)
                if step < len(actions):
                    name, arguments = actions[step]
                    delta = {"role": "assistant", "tool_calls": [{"index": 0, "id": f"call_{step}",
                             "type": "function", "function": {"name": "mcp__feedback__" + name,
                             "arguments": json.dumps(arguments)}}]}
                    finish = "tool_calls"
                else:
                    delta, finish = {"role": "assistant", "content": "Repaired and submitted the skill."}, "stop"
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for content, reason in [(delta, None), ({}, finish)]:
                    chunk = {"id": "reflection-test", "object": "chat.completion.chunk", "created": 1,
                             "model": "synthetic", "choices": [{"index": 0, "delta": content, "finish_reason": reason}]}
                    self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n")

            def log_message(self, *_args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                case, library = root / "case", root / "library"
                case.mkdir(); library.mkdir()
                original = {"expected_label": "SECRET_GOLD_SENTINEL", "score": {"correct": False},
                            "future_gold_field": "SECRET_GOLD_SENTINEL", "final_response": "My own diagnosis"}
                (case / "prediction.json").write_text(json.dumps(original))
                (case / "trajectory.json").write_text("Synthetic full trajectory")
                result = reflect(root / "reflection", f"http://127.0.0.1:{server.server_port}/v1",
                                 HarnessSettings(model="synthetic", reasoning_effort=None),
                                 "Synthetic reflection", [case], library, feedback_mode=feedback_mode)
                self.assertEqual(result["status"], "completed", result)
                attempts = root / "reflection/attempts"
                self.assertEqual(json.loads((attempts / "attempt-0001/validation.json").read_text())["status"], "failed")
                self.assertEqual(json.loads((attempts / "attempt-0002/validation.json").read_text())["status"], "passed")
                self.assertEqual(json.loads((root / "reflection/selected.json").read_text())["validation_id"], "attempt-0002")
                self.assertIn("Reflection must explain its decision", json.dumps(requests))
                if feedback_mode != "score-gold-trajectory":
                    self.assertNotIn("SECRET_GOLD_SENTINEL", json.dumps(requests))
                    self.assertNotIn("expected_label", json.dumps(requests))
                    self.assertIn("My own diagnosis", json.dumps(requests))
                    if feedback_mode == "trajectory-only":
                        # Check field names in every actual HTTP request, including escaped tool JSON.
                        wire = json.dumps(requests).replace(chr(92), "")
                        self.assertNotIn('"correct"', wire)
                        self.assertNotIn('"score"', wire)
                else:
                    self.assertIn("SECRET_GOLD_SENTINEL", json.dumps(requests))
                self.assertEqual(json.loads((case / "prediction.json").read_text()), original)
                self.assertEqual(list(library.iterdir()), [])
        finally:
            server.shutdown(); thread.join(); server.server_close()


if __name__ == "__main__":
    unittest.main()
