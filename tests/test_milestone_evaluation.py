"""Requested evaluation positions use the library after that case finishes."""

import unittest

from scripts.experiments.evaluate_milestones import checkpoint_plan


class MilestoneSelectionTests(unittest.TestCase):
    def test_unchanged_and_rejected_cases_retain_their_library(self):
        steps = [dict(training_cases=i, version_after=v, tree_sha256=h)
                 for i, v, h in [(1, 1, 'a'), (2, 1, 'a'), (3, 2, 'b'), (4, 2, 'b')]]
        self.assertEqual(checkpoint_plan(steps, [2, 4]), [
            {'training_cases': 2, 'version': 1, 'tree_sha256': 'a'},
            {'training_cases': 4, 'version': 2, 'tree_sha256': 'b'}])

    def test_rejects_unfinished_or_ambiguous_positions(self):
        steps = [dict(training_cases=1, version_after=1, tree_sha256='a')]
        for milestones in ([], [0], [2], [1, 1], [2, 1]):
            with self.subTest(milestones=milestones), self.assertRaises(ValueError):
                checkpoint_plan(steps, milestones)


if __name__ == '__main__':
    unittest.main()
