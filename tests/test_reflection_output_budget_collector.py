import copy
import json
from pathlib import Path
import unittest

from scripts.evaluation.collect_reflection_output_budget import specifications


class ReflectionOutputBudgetPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((Path(__file__).resolve().parents[1] /
            'results/reflection-output-budget-plan.json').read_text())

    def test_primary_includes_fresh_old_library_controls_only_on_separate_cohort(self):
        tasks = specifications(self.plan, 'primary')
        self.assertEqual(len(tasks), 12)
        self.assertEqual(len({t['name'] for t in tasks}), 12)
        old = [t for t in tasks if t['budget'] == 'output4k']
        self.assertEqual(len(old), 4)
        self.assertTrue(all(t['cohort'] == 'separate400' and t['cutoff'] == 100 for t in old))
        for repetition in (1, 2):
            for cohort in ('original400', 'separate400'):
                pair = [t for t in tasks if t['repetition'] == repetition and
                        t['budget'] == 'output16k' and t['cohort'] == cohort]
                self.assertEqual([t['seed'] for t in pair], [0, 1])

    def test_optional_queue_is_only_new_fifty_case_libraries(self):
        tasks = specifications(self.plan, 'supplementary')
        self.assertEqual(len(tasks), 4)
        self.assertTrue(all(t['cutoff'] == 50 and t['budget'] == 'output16k'
                            and t['cohort'] == 'original400' for t in tasks))
        self.assertEqual([t['gpu'] for t in tasks], [0, 1, 2, 0])

    def test_incomplete_seed_plan_cannot_satisfy_primary_count(self):
        plan = copy.deepcopy(self.plan)
        plan['evaluation']['engine_seeds'] = [0]
        with self.assertRaisesRegex(ValueError, 'task count'):
            specifications(plan, 'primary')


if __name__ == '__main__':
    unittest.main()
