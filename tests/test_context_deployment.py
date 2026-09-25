"""A deployment amendment cannot weaken the scientific-budget checks."""
import unittest
from scripts.evaluation.collect_context_factorial import declared_layout


class ContextDeploymentTests(unittest.TestCase):
    def plan(self):
        return {'seed_layouts': {'0': {'gpu_ids': '2', 'port': '8002'},
                                '1': {'gpu_ids': '2', 'port': '8002'},
                                '2': {'gpu_ids': '0', 'port': '8000'}}}

    def test_default_and_explicit_reassignment(self):
        self.assertEqual(declared_layout(2), {'gpu_ids': '2', 'port': '8002'})
        self.assertEqual(declared_layout(2, self.plan()), {'gpu_ids': '0', 'port': '8000'})

    def test_incomplete_or_budget_changing_amendment_rejected(self):
        plan = self.plan(); del plan['seed_layouts']['1']
        with self.assertRaises(ValueError):
            declared_layout(2, plan)
        plan = self.plan(); plan['seed_layouts']['2']['context_window'] = 65536
        with self.assertRaises(ValueError):
            declared_layout(2, plan)
        plan = self.plan(); plan['seed_layouts']['2']['gpu_ids'] = '0,1'
        with self.assertRaises(ValueError):
            declared_layout(2, plan)
