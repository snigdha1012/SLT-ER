import copy
import json
from pathlib import Path
import unittest
from scripts.evaluation.collect_stronger_trajectory import specifications, validate_queue


class StrongerTrajectoryCollectorTests(unittest.TestCase):
    def test_full_declared_pairs_and_cohorts(self):
        plan = json.loads((Path(__file__).resolve().parents[1] / 'results/stronger-trajectory-only-plan.json').read_text())
        primary = specifications(plan, 'primary')
        self.assertEqual(len(primary), 12)
        self.assertEqual(sum(t['cohort'] == 'separate400' for t in primary), 4)
        self.assertEqual(len(specifications(plan, 'supplementary')), 8)
        queue = {'tasks': copy.deepcopy(primary)}
        validate_queue(queue, primary)
        for key, value in [('seed', 7), ('gpu', 7), ('config', 'different.toml')]:
            bad = copy.deepcopy(queue)
            bad['tasks'][0][key] = value
            with self.assertRaises(ValueError):
                validate_queue(bad, primary)
        bad = copy.deepcopy(queue)
        bad['tasks'][1] = bad['tasks'][0]
        with self.assertRaises(ValueError):
            validate_queue(bad, primary)
        with self.assertRaises(ValueError):
            validate_queue({'tasks': queue['tasks'][:-1]}, primary)


if __name__ == '__main__':
    unittest.main()
