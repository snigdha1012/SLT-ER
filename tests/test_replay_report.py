"""Gate summaries distinguish skipped decisions, sampling noise and cost."""

import unittest
import hashlib
import json
import tempfile
from pathlib import Path

from scripts.evaluation.report_replay_gate import report, summarize_decisions


class ReplayReportTests(unittest.TestCase):
    def test_report_refuses_modified_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            artifacts = {}
            def save(relative, value):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
                artifacts[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
            save("manifest.json", {"update_gate": {}, "source_commit": "synthetic", "feedback": "score-only-trajectory"})
            save("steps/0000/step.json", {"version_after": 0, "update_status": "rejected"})
            for phase in ("solve", "reflection"):
                save(f"steps/0000/{phase}/result.json", {"elapsed_seconds": 2, "usage": {"inputTokens": 5, "outputTokens": 1, "totalTokens": 6}})
            save("audit.json", {"verified_training_cases": 1, "manifest_sha256": artifacts["manifest.json"], "artifact_sha256": dict(artifacts)})
            result = report(root, root / "audit.json")
            self.assertEqual(result["audited_training_cases"], 1)
            self.assertEqual(result["learning_cumulative_session_seconds"], 4)
            (root / "steps/0000/step.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "changed"):
                report(root, root / "audit.json")

    def test_disagreement_is_not_reported_as_a_benefit(self):
        def decision(parent, candidate, skipped=None):
            sessions = [{"condition": condition, "position": 0, "repetition": i, "correct": bool(score)}
                        for condition, scores in (("parent", parent), ("candidate", candidate))
                        for i, score in enumerate(scores)]
            return {"skipped": skipped, "correct": {"parent": sum(parent), "candidate": sum(candidate)},
                    "sessions": sessions, "cumulative_session_seconds": len(sessions),
                    "usage": {"inputTokens": len(sessions)*5, "outputTokens": len(sessions), "totalTokens": len(sessions)*6}}
        report = summarize_decisions([decision([1, 0], [0, 1]), decision([1, 1], [0, 0]),
                                      decision([], [], "unchanged-library")])
        self.assertEqual(report["submitted_candidates"], 3)
        self.assertEqual(report["tested_candidates"], 2)
        self.assertEqual(report["outcomes"], {"rejected": 1, "accepted_tie": 1, "accepted_improvement": 0})
        self.assertEqual(report["candidates_with_different_single_sample_decisions"], 1)
        self.assertEqual(report["repeat_correctness_disagreement"]["parent"], {"patients": 2, "disagreeing": 1})
        self.assertEqual(report["replay_sessions"], 8)
        self.assertEqual(report["replay_tokens"]["totalTokens"], 48)


if __name__ == "__main__":
    unittest.main()
