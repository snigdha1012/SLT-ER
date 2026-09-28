import copy
from dataclasses import asdict
import hashlib
from pathlib import Path
import unittest

from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_context_factorial import digest
from scripts.evaluation.verify_stronger_trajectory_training import validate_settings


class StrongerTrajectoryTrainingTests(unittest.TestCase):
    def setUp(self):
        self.repo = Path(__file__).resolve().parents[1]
        self.manifest = {'feedback': 'trajectory-only'}
        for prefix, filename in [('', 'learning.toml'), ('reflection_', 'feedback-qwen38-trajectory-only-64k.toml')]:
            path = self.repo / 'configs' / filename
            config = load_config(path)
            self.manifest.update({prefix + 'settings': asdict(config.agent),
                prefix + 'model_revision': config.model_revision,
                prefix + 'serving': {'engine_seed': 1},
                prefix + 'prompt_sha256': hashlib.sha256(config.prompt_template.encode()).hexdigest(),
                ('feedback_config_sha256' if prefix else 'config_sha256'): digest(path)})

    def test_declared_dual_model_settings(self):
        validate_settings(self.manifest, self.repo, 1)
        self.assertNotEqual(self.manifest['settings']['model'], self.manifest['reflection_settings']['model'])

    def test_feedback_model_budget_and_seed_drift_rejected(self):
        mutations = [('feedback', 'score-only-trajectory'), ('reflection_model_revision', 'different'),
                     ('reflection_prompt_sha256', 'different'), ('feedback_config_sha256', 'different')]
        for key, value in mutations:
            with self.subTest(key=key):
                changed = copy.deepcopy(self.manifest)
                changed[key] = value
                with self.assertRaises(ValueError):
                    validate_settings(changed, self.repo, 1)
        for key in ['context_window', 'max_tokens']:
            changed = copy.deepcopy(self.manifest)
            changed['reflection_settings'][key] *= 2
            with self.assertRaises(ValueError):
                validate_settings(changed, self.repo, 1)
        with self.assertRaises(ValueError):
            validate_settings(self.manifest, self.repo, 2)


if __name__ == '__main__':
    unittest.main()
