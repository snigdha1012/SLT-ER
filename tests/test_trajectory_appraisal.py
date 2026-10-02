from pathlib import Path
import tempfile
import unittest

from clinical_skill_loop.experiments.config import load_config
from scripts.experiments.prepare_trajectory_appraisal import (
    APPRAISALS, BASE_CONFIG, prepare, verify_prepared,
)


class TrajectoryAppraisalTests(unittest.TestCase):
    def test_only_one_sentence_changes_and_corrupted_resume_is_rejected(self):
        repo = Path(__file__).resolve().parents[1]
        base = load_config(repo / BASE_CONFIG)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'prepared'
            prepare(repo, output)
            self.assertEqual(len(list(output.iterdir())), 4)
            for name, sentence in APPRAISALS.items():
                config = load_config(output / name / 'feedback.toml')
                self.assertEqual(config.agent, base.agent)
                self.assertEqual(config.model_revision, base.model_revision)
                self.assertEqual(config.prompt_template, base.prompt_template + '\n' + sentence + '\n')
            with self.assertRaises(FileExistsError):
                prepare(repo, output)
            prompt = output / 'far_below/reflection.md'
            prompt.write_text(prompt.read_text() + 'Additional advice.\n')
            with self.assertRaisesRegex(ValueError, 'Prepared condition changed'):
                verify_prepared(repo, output)


if __name__ == '__main__':
    unittest.main()
