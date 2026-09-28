import copy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.evaluation.collect_trajectory_stop_probe import validate_plan, answer_counts
from scripts.evaluation.collect_context_factorial import digest


class TrajectoryStopCollectorTests(unittest.TestCase):
    def test_committed_plan_and_reordered_task_rejection(self):
        repo = Path(__file__).resolve().parents[1]
        plan = json.loads((repo / 'results/trajectory-stop-rule-plan.json').read_text())
        variants = validate_plan(repo, plan)
        self.assertEqual(len(variants['intact']['files']) - len(variants['delete_tool_stop']['files']), 1)
        changed = copy.deepcopy(plan)
        changed['tasks'].reverse()
        with self.assertRaisesRegex(ValueError, 'Task order'):
            validate_plan(repo, changed)

    def test_final_response_only_and_audited_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audit = {'artifact_sha256': {}}
            rows = []
            template = 'Tool missing is not available. Diagnostic path cannot proceed without it.'
            responses = [template, 'Final diagnosis: pancreatitis', None]
            for i, answer in enumerate(responses):
                relative = f'cases/{i:04d}/prediction.json'
                path = root / relative
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps({'final_response': answer, 'unused_trajectory': template,
                    'tool_calls': {'mcp__clinical__imaging': 2, 'skill': 1}}))
                audit['artifact_sha256'][relative] = digest(path)
                rows.append({'position': i, 'unknown_tools': ['missing'],
                             'loaded': ['imaging-confirmation-with-tool-validation']})
            pattern = r'Tool .+ is not available\. Diagnostic path cannot proceed without it\.'
            counts = answer_counts(root, audit, rows, pattern)
            self.assertEqual(counts['stop_template'], 1)
            self.assertEqual(counts['stop_template_with_unknown_tool'], 1)
            self.assertEqual(counts['stop_template_with_document_load'], 1)
            self.assertEqual(counts['clinical_tool_calls'], {'mcp__clinical__imaging': 6})
            path.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Expanded prediction changed'):
                answer_counts(root, audit, rows, pattern)


if __name__ == '__main__':
    unittest.main()
