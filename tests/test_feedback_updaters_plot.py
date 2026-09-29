import unittest

from scripts.evaluation.plot_feedback_updaters import paired_mean


class FeedbackUpdaterPlotTests(unittest.TestCase):
    def test_keeps_failed_attempts_in_full_denominator(self):
        self.assertEqual(paired_mean([
            {'seed': 0, 'cases': 400, 'correct': 316, 'completed': 384},
            {'seed': 1, 'cases': 400, 'correct': 312, 'completed': 381},
        ]), 78.5)

    def test_rejects_unpaired_or_duplicate_seeds(self):
        row = {'seed': 0, 'cases': 400, 'correct': 316}
        for records in [[], [row], [row, row]]:
            with self.subTest(records=records), self.assertRaises(ValueError):
                paired_mean(records)

    def test_rejects_partial_cohort(self):
        with self.assertRaises(ValueError):
            paired_mean([{'seed': 0, 'cases': 400, 'correct': 316},
                         {'seed': 1, 'cases': 399, 'correct': 312}])


if __name__ == '__main__':
    unittest.main()
