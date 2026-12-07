"""Exact-size admission splits must keep each patient's admissions together."""
import importlib.util
from pathlib import Path
import unittest

from clinical_skill_loop.data.archive import CaseIndex

spec = importlib.util.spec_from_file_location('grouped_split',
    Path(__file__).resolve().parents[1] / 'scripts/evaluation/prepare_grouped_split.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class GroupedSplitTests(unittest.TestCase):
    def test_exact_counts_coverage_patient_isolation_and_reproducibility(self):
        cases = [CaseIndex(str(i), str(i // 2), 'appendicitis') for i in range(8)]
        cases += [CaseIndex(str(i), str(i), 'pancreatitis') for i in range(8, 20)]
        split = module.make_grouped_split(cases, 9, 11, 42)
        module.validate_grouped_split(cases, split)
        self.assertEqual(len(split['train']), 9)
        self.assertEqual(len(split['holdout']), 11)
        self.assertEqual(split, module.make_grouped_split(list(reversed(cases)), 9, 11, 42))
        self.assertNotEqual(split['train'], module.make_grouped_split(cases, 9, 11, 43)['train'])
        self.assertEqual(split['excluded_repeat_admissions'], 0)

    def test_impossible_group_size_is_rejected(self):
        cases = [CaseIndex(str(i), str(i // 2), 'appendicitis') for i in range(8)]
        with self.assertRaisesRegex(ValueError, 'impossible'):
            module.make_grouped_split(cases, 3, 5, 42)

    def test_duplicate_admissions_and_partial_coverage_are_rejected(self):
        c = CaseIndex('1', '1', 'appendicitis')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            module.make_grouped_split([c, c], 1, 1, 42)
        with self.assertRaisesRegex(ValueError, 'every archive admission'):
            module.make_grouped_split([c], 1, 1, 42)


if __name__ == '__main__':
    unittest.main()
