import json
from pathlib import Path
import tempfile
import unittest

from clinical_skill_loop.experiments.config import load_config
from scripts.experiments.prepare_library_appraisal import (
    APPRAISALS, BASE_CONFIG, expected_files, prepare, verify_prepared,
)


ROOT = Path(__file__).resolve().parents[1]


class LibraryAppraisalTests(unittest.TestCase):
    def test_only_appraisal_changes_the_reflection_prompt(self):
        base = load_config(ROOT / BASE_CONFIG)
        names = set()
        for seed in (1, 2):
            with tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary) / 'configs'
                prepare(ROOT, output, seed)
                for condition, sentence in APPRAISALS.items():
                    config = load_config(output / condition / 'feedback.toml')
                    self.assertEqual(config.agent, base.agent)
                    self.assertEqual(config.model_revision, base.model_revision)
                    self.assertEqual(config.prompt_template, base.prompt_template + '\n' + sentence + '\n')
                    record = json.loads((output / condition / 'condition.json').read_text())
                    self.assertEqual(record['feedback_mode'], 'score-gold-trajectory')
                    self.assertEqual(record['training_engine_seed'], seed)
                    names.add(record['run_name'])
        self.assertEqual(len(names), 8)

    def test_modified_preparation_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'configs'
            prepare(ROOT, output, 1)
            (output / 'far_below' / 'reflection.md').write_text('Changed intervention')
            with self.assertRaises(ValueError):
                verify_prepared(ROOT, output, 1)

    def test_undeclared_seed_or_condition_is_rejected(self):
        with self.assertRaises(ValueError):
            expected_files(ROOT, 'far_below', 0)
        with self.assertRaises(ValueError):
            expected_files(ROOT, 'neutral', 1)
