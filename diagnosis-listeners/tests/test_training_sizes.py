import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.run_training_sizes_miata import CONFIGS, validate_splits


class TrainingSizesTests(unittest.TestCase):
    def test_dry_run_has_twelve_independent_mixed_conditions_without_side_effects(self):
        script = Path(__file__).resolve().parents[1] / 'scripts/run_training_sizes_miata.py'
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'batch'
            result = subprocess.run([sys.executable, str(script), '--dry-run', '--output', str(output)],
                                    check=True, capture_output=True, text=True)
            plan = json.loads(result.stdout)
            self.assertFalse(output.exists())
            self.assertEqual(plan['total'], 12)
            self.assertEqual([x['training_size'] for x in plan['experiments']], [50, 150, 250])
            outputs = []
            for group in plan['experiments']:
                configs = group['matrix']['configurations']
                self.assertEqual([x['configuration'] for x in configs], list(CONFIGS))
                for config in configs:
                    cmd = config['command']
                    value = lambda flag: cmd[cmd.index(flag) + 1]
                    self.assertNotIn('--listener-prefix', cmd)
                    self.assertNotIn('--limit', cmd)
                    self.assertNotIn('--frozen-from', cmd)
                    self.assertNotIn('--training-only', cmd)
                    self.assertIn('--no-thinking', cmd)
                    self.assertIn('--no-skill-snapshots', cmd)
                    self.assertEqual(value('--evaluation-listeners'), 'none')
                    self.assertEqual(value('--max-skills'), '40')
                    self.assertEqual(value('--seed'), '42')
                    self.assertEqual(value('--feedback-mode'), 'gold-supervised')
                    self.assertEqual(Path(value('--split')).name,
                                     f'train{group["training_size"]}-holdout400-seed42.json')
                    for role in ('', 'listener-', 'teacher-'):
                        model = value('--' + role + 'model')
                        self.assertEqual(value('--' + role + 'endpoint'),
                            'http://127.0.0.1:8104/v1' if model.endswith('4B') else 'http://127.0.0.1:20977/v1')
                    outputs.append(value('--output'))
            self.assertEqual(len(set(outputs)), 12)

    def test_rejects_changed_holdout_before_any_launch(self):
        source = Path(__file__).resolve().parents[2] / 'splits'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ['train1000-holdout400-seed42.json',
                         'train50-holdout400-seed42.json',
                         'train150-holdout400-seed42.json',
                         'train250-holdout400-seed42.json']:
                (root / name).write_bytes((source / name).read_bytes())
            path = root / 'train50-holdout400-seed42.json'
            split = json.loads(path.read_text())
            split['holdout'].reverse()
            path.write_text(json.dumps(split))
            with self.assertRaisesRegex(ValueError, 'unchanged 400 holdouts'):
                validate_splits(root)
