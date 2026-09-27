"""A recovered trajectory must not acquire a false complete two-seed table."""
from copy import deepcopy
import unittest
from scripts.evaluation.collect_recovered_learning import validate_index, validate_deployment


class RecoveredLearningReportTests(unittest.TestCase):
    def fixture(self):
        points = [{'training_cases': n, 'version': n // 5, 'tree_sha256': str(n)}
                  for n in (0, 50, 100, 150, 210)]
        index = [{'cutoff': n, 'seed': seed, 'version': n // 5,
                  'tree_sha256': str(n), 'name': f'case{n}-seed{seed}'}
                 for n in (100, 50, 150) for seed in (0, 1)]
        return index, points

    def test_partial_training_reports_only_achieved_preset_checkpoints(self):
        index, points = self.fixture()
        result = validate_index(index, points, 210)
        self.assertNotIn(250, result)

    def test_complete_priority_pair_can_be_reported_before_secondary_pairs(self):
        index, points = self.fixture()
        validate_index(index[:2], points, 210)

    def test_rejects_missing_or_repeated_seed_and_reordered_queue(self):
        index, points = self.fixture()
        for bad in [index[:-1], index + [index[-1]], list(reversed(index)),
                    [index[0], index[0], *index[2:]]]:
            with self.subTest(index=bad), self.assertRaises(ValueError):
                validate_index(bad, points, 210)

    def test_rejects_wrong_version_hash_path_or_reused_run(self):
        index, points = self.fixture()
        for field, value in [('version', 999), ('tree_sha256', 'edited'),
                             ('name', '../outside'), ('name', index[1]['name'])]:
            bad = deepcopy(index); bad[0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                validate_index(bad, points, 210)

    def test_missing_retained_checkpoint_is_not_silently_skipped(self):
        index, points = self.fixture()
        with self.assertRaisesRegex(ValueError, 'checkpoint is missing'):
            validate_index(index, [p for p in points if p['training_cases'] != 100], 210)

    def test_round_robin_deployment_requires_exact_cells_and_assignments(self):
        index, _ = self.fixture()
        plan = {'assignment': 'round-robin-3', 'tasks': [
            dict(row, gpu=i % 3, port=8000 + i % 3) for i, row in enumerate(index)]}
        self.assertEqual(validate_deployment(plan, index)[index[2]['name']], 2)
        for field, value in [('gpu', 1), ('port', 8001), ('tree_sha256', 'changed')]:
            bad = deepcopy(plan); bad['tasks'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_deployment(bad, index)
