"""Relocation preserves original paths; incorrect source mappings still fail."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.learning.feedback import visible_prediction
from scripts.evaluation.verify_trajectory_appraisal import verify
from scripts.experiments.prepare_trajectory_appraisal import BASE_CONFIG, expected_files


class RelocatedAppraisalAuditTests(unittest.TestCase):
    def test_original_path_is_required_and_wrong_mapping_is_rejected(self):
        repo = Path(__file__).resolve().parents[1]
        solve, reflection = load_config(repo / 'configs/learning.toml'), load_config(repo / BASE_CONFIG)
        expected = expected_files(repo, 'far_below')
        split_path = repo / 'splits/train1000-holdout400-seed42.json'
        recorded = Path('/original/appraisal-run')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def write(relative, value):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(value))
            manifest = {'feedback': 'trajectory-only',
                        'cases': json.loads(split_path.read_text())['train'],
                        'split_sha256': hashlib.sha256(split_path.read_bytes()).hexdigest(),
                        'prompt_sha256': hashlib.sha256(solve.prompt_template.encode()).hexdigest(),
                        'reflection_prompt_sha256': hashlib.sha256(expected['reflection.md']).hexdigest()}
            for prefix, config in (('', solve), ('reflection_', reflection)):
                manifest.update({prefix + 'settings': asdict(config.agent),
                                 prefix + 'model_revision': config.model_revision,
                                 prefix + 'serving': {'engine_seed': 1}})
            write('manifest.json', manifest)
            write('steps.json', [{'position': 0, 'version_before': 0, 'version_after': 0}])
            write('skills/v0/manifest.json', {'files': {}})
            write('steps/0000/reflection/context.json', {
                'feedback_mode': 'trajectory-only', 'cases': [str(recorded / 'steps/0000/solve')]})
            private = {'position': 0, 'status': 'completed', 'final_response': 'synthetic answer',
                       'expected_label': 'appendicitis', 'score': {'correct': False}}
            write('steps/0000/solve/prediction.json', private)
            write('steps/0000/reflection/events.jsonl', {
                'type': 'user/message', 'data': {'content': [{'type': 'text', 'text':
                    'Reflect on completed training case at position 0.\n'
                    + json.dumps(visible_prediction(private, 'trajectory-only'))}]}})
            (root / 'feedback.toml').write_bytes(expected['feedback.toml'])
            (root / 'reflection-prompt.md').write_bytes(expected['reflection.md'])
            (root / 'solve-prompt.md').write_text(solve.prompt_template)
            (root / 'steps/0000/solve/prompt.md').write_text(render_prompt(solve.prompt_template, solve.agent))
            (root / 'steps/0000/reflection/prompt.md').write_text(
                render_prompt(expected['reflection.md'].decode(), reflection.agent))
            with self.assertRaises(AssertionError):
                verify(root, 'far_below', repo)
            with self.assertRaises(AssertionError):
                verify(root, 'far_below', repo, recorded_root=Path('/wrong/experiment'))
            result = verify(root, 'far_below', repo, recorded_root=recorded)
            self.assertEqual(result['feedback_isolation']['initial_messages'], 1)
            self.assertEqual(result['training_cases'], 1)


if __name__ == '__main__':
    unittest.main()
