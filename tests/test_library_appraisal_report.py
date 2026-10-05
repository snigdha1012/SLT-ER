import unittest
from scripts.evaluation.render_library_appraisal import render
from scripts.experiments.run_library_appraisal import training_tasks


class AppraisalReportTests(unittest.TestCase):
    def test_unfinished_cells_are_not_zero_accuracy(self):
        history = {'empty': {'mean_accuracy_percent': 80.75}}
        for seed in (1, 2):
            for cutoff in (50, 100, 150, 250):
                history[f'gt_{seed:02d}_after{cutoff:04d}'] = {'mean_accuracy_percent': 85.0}
        cells, training = {}, {}
        for task in training_tasks():
            training[task['name']] = {'status': 'pending'}
            for cutoff in (50, 100, 150, 250):
                cells[f"{task['name']}_after{cutoff:04d}"] = {'status': 'pending', 'runs': []}
        report = render(dict(complete=False, historical=history, cells=cells,
                             training=training, completed_evaluations=0))
        self.assertIn('0/64 evaluations', report)
        self.assertIn('in progress', report)
        self.assertEqual(report.count('| Pending | Pending | Pending | Pending |'), 16)
        self.assertNotIn('0.000%', report)
        self.assertIn('80.750%', report)
