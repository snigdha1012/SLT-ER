import json
import unittest
from unittest import mock

from clinical_skill_loop.outcome_guided import expert, skill_store, student
from clinical_skill_loop.agent.tools import Observations


def observations():
    return Observations("SYNTH_HISTORY", "SYNTH_EXAM", [], [], [])


class OutcomeGuidedTests(unittest.TestCase):
    def test_student_never_sees_reference_and_records_tools(self):
        sent = []
        replies = [
            {"content": "", "reasoning": "need exam", "finish_reason": "tool_calls", "usage": {"total_tokens": 5},
             "tool_calls": [{"id": "1", "function": {"name": "physical_examination", "arguments": "{}"}}]},
            {"content": '{"diagnosis": "appendicitis", "treatment": "surgery"}', "reasoning": "done",
             "tool_calls": [], "finish_reason": "stop", "usage": {"total_tokens": 5}}]

        def fake(endpoint, model, messages, **kwargs):
            sent.append(json.dumps(messages))
            return replies[len(sent) - 1]
        with mock.patch.object(student, "chat", fake):
            attempt = student.run_student(observations(), "http://127.0.0.1:1/v1", "m", "1. Check labs.")
        self.assertNotIn("REFERENCE_SECRET", "".join(sent))
        self.assertIn("SYNTH_EXAM", sent[1])
        self.assertIn("Check labs", attempt["system_prompt"])
        self.assertEqual(attempt["tool_calls"], [{"tool": "physical_examination", "arguments": {}}])
        self.assertEqual(attempt["steps"][0]["reasoning"], "need exam")
        self.assertIn("appendicitis", attempt["final_response"])

    def test_expert_receives_reference_and_cot(self):
        attempt = {"information_received": "H", "final_response": "F",
                   "steps": [{"step": 0, "reasoning": "COT_TEXT", "content": "", "tool_calls": []}]}
        good = json.dumps({"verdict": "incorrect", "errors": ["e"], "omissions": [], "suggested_improvement": "s",
                           "reusable_instruction": "Order lipase for epigastric pain."})
        seen = []
        with mock.patch.object(expert, "chat", lambda *a, **k: seen.append(a[2]) or
                               {"content": "text " + good, "reasoning": "r"}):
            feedback = expert.run_expert(attempt, "pancreatitis", False, "http://127.0.0.1:1/v1", "m")
        self.assertIn("COT_TEXT", seen[0][1]["content"])
        self.assertIn("pancreatitis", seen[0][1]["content"])
        self.assertEqual(feedback["reusable_instruction"], "Order lipase for epigastric pain.")

    def test_invalid_feedback_rejected(self):
        with self.assertRaises(ValueError):
            expert.parse_feedback('{"verdict": "correct"}')

    def test_skill_store_dedup_cap_and_file(self):
        rules = skill_store.add_rule([], "Check lipase.")
        self.assertEqual(skill_store.add_rule(rules, "check   LIPASE."), rules)
        for i in range(20):
            rules = skill_store.add_rule(rules, f"rule {i}")
        self.assertEqual(len(rules), skill_store.MAX_RULES)
        self.assertIn("name: outcome-guided-diagnosis", skill_store.render_skill(rules))


if __name__ == "__main__":
    unittest.main()
