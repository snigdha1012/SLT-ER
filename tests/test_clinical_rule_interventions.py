import unittest
from scripts.evaluation.collect_clinical_rule_interventions import CONDITIONS, expected_files, validate_tasks


class ClinicalRuleInterventionTests(unittest.TestCase):
    def test_exact_edit_composition_keeps_unrelated_files(self):
        sources = {'old': {'files': {'a/SKILL.md': 'old', 'b/SKILL.md': 'b'}},
                   'new': {'files': {'a/SKILL.md': 'new', 'b/SKILL.md': 'b', 'c/SKILL.md': 'c'}}}
        result = expected_files(sources, 'new', ['c'], {'a': 'old'})
        self.assertEqual(result, {'a/SKILL.md': 'old', 'b/SKILL.md': 'b'})
        self.assertIn('c/SKILL.md', sources['new']['files'])
        with self.assertRaises(ValueError):
            expected_files(sources, 'new', ['missing'], {})
        with self.assertRaises(ValueError):
            expected_files(sources, 'new', [], {'missing': 'old'})

    def test_shared_control_and_seed_order_are_fixed(self):
        tasks = [dict(condition=c, seed=seed, gpu=i % 3, port=8000+i % 3, name=f'run-{i}')
                 for i, (seed, c) in enumerate((seed, c) for seed in (0, 1) for c in CONDITIONS)]
        validate_tasks(tasks)
        with self.assertRaises(ValueError):
            validate_tasks(tasks + [tasks[0]])
        tasks[0]['seed'] = 1
        with self.assertRaises(ValueError):
            validate_tasks(tasks)
