"""Expanded evaluations must preserve audited patients, scores, seeds and skills."""

import json
from pathlib import Path
import tempfile
import unittest

from clinical_skill_loop.evaluation.diagnosis import summarize
from scripts.evaluation.collect_publication_comparison import digest, evaluation


class PublicationComparisonTests(unittest.TestCase):
    def test_audited_expanded_reader_and_mismatches(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            predictions, hashes = [], {}
            library = {"tree_sha256": "synthetic", "files": {}}
            manifest = {"cases": [{"admission_id": i, "pathology": "appendicitis"} for i in range(400)],
                        "partition": "holdout", "feedback": "none", "serving": {"engine_seed": 1},
                        "skill_manifest": library}
            (root / "manifest.json").write_text(json.dumps(manifest))
            for i in range(400):
                p = {"position": i, "admission_id": i, "expected_label": "appendicitis",
                     "score": {"correct": i != 0, "valid_format": True},
                     "status": "completed" if i else "incomplete", "steps": 1, "elapsed_seconds": 1,
                     "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
                     "skill_hash_before": "synthetic", "skill_hash_after": "synthetic"}
                path = root / f"cases/{i:04d}/prediction.json"
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps(p))
                hashes[str(path.relative_to(root))] = digest(path)
                predictions.append(p)
            summary = summarize(predictions) | {"manifest_sha256": digest(root / "manifest.json")}
            (root / "summary.json").write_text(json.dumps(summary))
            audit = {"manifest_sha256": summary["manifest_sha256"], "verified_cases": 400,
                     "unique_sessions": 400, "patient_overlap": 0, "skill_changes": 0,
                     "unexpected_tool_catalogs": 0, "artifact_sha256": hashes}
            (root / "audit.json").write_text(json.dumps(audit))
            _, rows, result = evaluation(root, 1, library)
            self.assertEqual(len(rows), 400)
            self.assertEqual(result["summary"]["correct"], 399)
            for seed, skills in ((0, library), (1, {"tree_sha256": "different"})):
                with self.assertRaisesRegex(ValueError, "seed or library"):
                    evaluation(root, seed, skills)
            summary["correct"] = 400
            (root / "summary.json").write_text(json.dumps(summary))
            with self.assertRaisesRegex(ValueError, "summary differs"):
                evaluation(root, 1, library)
            (root / "cases/0001/prediction.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "Artifact changed"):
                evaluation(root, 1, library)
