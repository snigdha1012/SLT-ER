"""Synthetic checks for the trace-based report's observable skill-use metrics."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts/evaluation/analyze_skill_mechanisms.py"
)
SPEC = importlib.util.spec_from_file_location("skill_mechanism_metrics", SCRIPT)
METRICS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(METRICS)


class SkillMechanismMetricsTests(unittest.TestCase):
    def test_only_matched_successful_loads_count_and_terminal_usage_is_separate(self):
        events = []
        for call_id, name, returned, step in [
            ("a", "skill", True, 1),
            ("b", "skill", True, 2),
            ("c", "skill", False, 3),
            ("d", "example-rule", False, 4),
        ]:
            events.append(
                {
                    "type": "tool/call",
                    "data": {
                        "callId": call_id,
                        "name": name,
                        "arguments": json.dumps({"name": "example-rule"}),
                        "step": step,
                    },
                }
            )
            events.append(
                {
                    "type": "tool/result",
                    "data": {
                        "message": {
                            "source": {"callId": call_id},
                            "content": [
                                {
                                    "content": [
                                        {
                                            "text": (
                                                '<skill_content name="example-rule">Synthetic instruction</skill_content>'
                                                if returned
                                                else "Unable to load or execute"
                                            )
                                        }
                                    ]
                                }
                            ],
                        },
                        "error": (
                            {}
                            if returned
                            else {
                                "code": (
                                    "UNKNOWN_TOOL" if name != "skill" else "NOT_FOUND"
                                )
                            }
                        ),
                    },
                }
            )
        events.append(
            {
                "type": "assistant/message",
                "data": {
                    "usage": {"inputTokens": 12200, "outputTokens": 1},
                },
            }
        )
        prediction = {
            "position": 0,
            "expected_label": "appendicitis",
            "score": {"correct": False, "predicted_label": None, "valid_format": False},
            "status": "incomplete",
            "finish_reason": "max-tokens",
            "steps": 5,
            "elapsed_seconds": 1,
            "usage": {"inputTokens": 40000, "outputTokens": 100},
            "tool_calls": {"skill": 3},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prediction.json").write_text(json.dumps(prediction))
            (root / "events.jsonl").write_text("\n".join(map(json.dumps, events)))
            row = METRICS.case_metrics(root)
        self.assertEqual(row["loaded"], ["example-rule", "example-rule"])
        self.assertEqual(row["repeat_loads"], 1)
        self.assertEqual(row["first_step_unique_loads"], 1)
        self.assertEqual(row["unknown_tools"], ["example-rule"])
        self.assertEqual(row["last_output_tokens"], 1)
        self.assertEqual(row["input_tokens"], 40000)
        summary = METRICS.summarize([row])
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["skill_load_cases"], {"example-rule": 1})

    def test_validation_commands_refuse_optimized_execution(self):
        for name in ["analyze_skill_mechanisms.py", "collect_skill_probes.py"]:
            with self.subTest(script=name):
                result = subprocess.run(
                    [sys.executable, "-O", str(SCRIPT.with_name(name)), "--help"],
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Validation requires assertions", result.stderr)


if __name__ == "__main__":
    unittest.main()
