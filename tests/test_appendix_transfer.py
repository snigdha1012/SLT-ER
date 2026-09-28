import unittest
from scripts.evaluation.collect_appendix_transfer import validate_tasks


class AppendixTransferTests(unittest.TestCase):
    def test_fixed_two_gpu_fresh_pairs(self):
        conditions=['case250-intact','case250-restore-appendix']
        tasks=[dict(condition=c,seed=seed,gpu=1+i%2,port=8001+i%2,name=f'run-{i}')
               for i,(seed,c) in enumerate((seed,c) for seed in (0,1) for c in conditions)]
        validate_tasks(tasks)
        with self.assertRaises(ValueError):validate_tasks(tasks[:3])
        tasks[0]['gpu']=0
        with self.assertRaises(ValueError):validate_tasks(tasks)
