"""Report blocked proposals distinctly and reject modified source artifacts."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.evaluation.report_publication_policy import report


class PublicationReportTests(unittest.TestCase):
    def test_categories_and_audited_prefix(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            hashes = {}

            def save(relative, value):
                p = root / relative
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(value))
                hashes[relative] = hashlib.sha256(p.read_bytes()).hexdigest()

            save("manifest.json", {"publication_policy": {"mode": "correct-cases"},
                                   "source_commit": "synthetic", "feedback": "score-only-trajectory"})
            for i, status in enumerate(("blocked", "unchanged", "rejected", "accepted")):
                step = {"position": i, "version_after": int(i == 3), "correct": i == 3,
                        "update_status": status}
                if status != "rejected":
                    step["publication_policy"] = {"eligible": i == 3}
                save(f"steps/{i:04d}/step.json", step)
                for phase in ("solve", "reflection"):
                    save(f"steps/{i:04d}/{phase}/result.json", {
                        "elapsed_seconds": 2, "usage": {"inputTokens": 5, "outputTokens": 1, "totalTokens": 6}})
            save("audit.json", {"verified_training_cases": 4,
                                "manifest_sha256": hashes["manifest.json"], "artifact_sha256": dict(hashes)})
            result = report(root)
            self.assertEqual(result["update_statuses"], {"blocked": 1, "unchanged": 1, "rejected": 1, "accepted": 1})
            self.assertEqual(result["policy_ineligible_valid_candidates"], 2)
            self.assertEqual(result["by_training_outcome"]["incorrect_or_unfinished"]["cases"], 3)
            self.assertEqual(result["tokens"]["totalTokens"], 48)
            (root / "steps/0000/step.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "changed"):
                report(root)
