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
        requests = []
        proposal = {"rationale": "Synthetic reusable lesson", "changes": [
            {"action": "upsert", "name": "synthetic-retry", "description": "Use for synthetic testing",
             "body": "Check the synthetic evidence."}]}
        actions = [
            ("read_case", {"position": 0}), ("read_library", {}),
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
                (case / "prediction.json").write_text(json.dumps({"expected_label": "synthetic", "score": {"correct": False}}))
                (case / "trajectory.json").write_text("Synthetic full trajectory")
                result = reflect(root / "reflection", f"http://127.0.0.1:{server.server_port}/v1",
                                 HarnessSettings(model="synthetic", reasoning_effort=None),
                                 "Synthetic reflection", [case], library)
                self.assertEqual(result["status"], "completed", result)
                attempts = root / "reflection/attempts"
                self.assertEqual(json.loads((attempts / "attempt-0001/validation.json").read_text())["status"], "failed")
                self.assertEqual(json.loads((attempts / "attempt-0002/validation.json").read_text())["status"], "passed")
                self.assertEqual(json.loads((root / "reflection/selected.json").read_text())["validation_id"], "attempt-0002")
                self.assertIn("Reflection must explain its decision", json.dumps(requests[3]))
                self.assertEqual(list(library.iterdir()), [])
        finally:
            server.shutdown(); thread.join(); server.server_close()


if __name__ == "__main__":
    unittest.main()
