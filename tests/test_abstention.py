"""DIAGNOSIS INCOMPLETE answers: valid format, never correct, reported separately."""

import json
import unittest

from clinical_skill_loop.evaluation.diagnosis import score_response, summarize


class AbstentionTests(unittest.TestCase):
    def test_abstention_is_valid_but_not_correct_and_reported_separately(self):
        json_answer = json.dumps({"diagnosis": "DIAGNOSIS INCOMPLETE because no abdominal imaging was recorded",
                                  "treatment": "Obtain CT abdomen and pelvis"})
        plain = "DIAGNOSIS INCOMPLETE because lipase and imaging were not recorded"
        for response in (json_answer, plain):
            score = score_response(response, "pancreatitis")
            self.assertEqual((score["valid_format"], score["correct"], score["abstained"]), (True, False, True))
        answer = score_response(json.dumps({"diagnosis": "acute pancreatitis", "treatment": "fluids"}), "pancreatitis")
        self.assertNotIn("abstained", answer)
        rows = [{"score": s, "expected_label": "pancreatitis", "status": "completed", "steps": 1,
                 "elapsed_seconds": 1, "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
                 "skill_hash_before": "a", "skill_hash_after": "a"}
                for s in (score_response(json_answer, "pancreatitis"), answer)]
        summary = summarize(rows)
        self.assertEqual((summary["abstentions"], summary["answered_accuracy"], summary["accuracy"]), (1, 1.0, 0.5))
        self.assertNotIn("abstentions", summarize(rows[1:]))


if __name__ == "__main__":
    unittest.main()
