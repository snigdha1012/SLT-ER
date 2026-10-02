"""Guard against omitted arms, selected contrasts and mismatched seed pairs."""
import copy
import unittest

from scripts.evaluation.collect_trajectory_appraisal import validate_plan
from scripts.experiments.prepare_trajectory_appraisal import APPRAISALS


def full_plan():
    groups = {'empty': {'kind': 'historical', 'runs': [
        {'seed': s, 'library_sha256': None} for s in (0, 1)]}}
    contrasts = []
    for cutoff in (50, 100, 150, 250):
        for repetition in (1, 2):
            groups[f'neutral_learning{repetition}_after{cutoff:04d}'] = {
                'kind': 'historical', 'runs': [{'seed': s, 'library_sha256': 'same'} for s in (0, 1)]}
        for condition in APPRAISALS:
            name = f'{condition}_after{cutoff:04d}'
            groups[name] = {'kind': 'new', 'condition': condition, 'training_cases': cutoff,
                           'training_name': f'qwen38_trajectory_appraisal_{condition}_seed1',
                           'runs': [{'seed': s} for s in (0, 1)]}
            for ref in ('empty', f'neutral_learning1_after{cutoff:04d}',
                        f'neutral_learning2_after{cutoff:04d}'):
                contrasts.append({'name': f'{name}_minus_{ref}', 'candidate': name, 'reference': ref})
    return {'schema_version': 1, 'bootstrap': {'resamples': 5000, 'seed': 20261002},
            'groups': groups, 'contrasts': contrasts}


class AppraisalComparisonPlanTests(unittest.TestCase):
    def test_all_declared_comparisons_are_required(self):
        plan = full_plan()
        validate_plan(plan)
        del plan['groups']['far_above_after0250']
        with self.assertRaisesRegex(ValueError, 'Missing or extra'):
            validate_plan(plan)

    def test_duplicate_contrast_cannot_replace_another(self):
        plan = full_plan()
        plan['contrasts'][-1] = copy.deepcopy(plan['contrasts'][0])
        with self.assertRaisesRegex(ValueError, 'contrast'):
            validate_plan(plan)

    def test_two_runs_with_same_seed_are_not_a_pair(self):
        plan = full_plan()
        plan['groups']['slightly_below_after0100']['runs'][1]['seed'] = 0
        with self.assertRaisesRegex(ValueError, 'distinct inference seeds'):
            validate_plan(plan)

    def test_historical_pair_must_use_same_library(self):
        plan = full_plan()
        plan['groups']['neutral_learning1_after0050']['runs'][1]['library_sha256'] = 'different'
        with self.assertRaisesRegex(ValueError, 'different libraries'):
            validate_plan(plan)

    def test_cannot_relabel_a_checkpoint(self):
        plan = full_plan()
        plan['groups']['far_below_after0050']['training_cases'] = 100
        with self.assertRaisesRegex(ValueError, 'checkpoint assignment'):
            validate_plan(plan)

    def test_original_paths_cannot_merge_conditions(self):
        plan = full_plan()
        for group in plan['groups'].values():
            if group['kind'] == 'new':
                group['recorded_training_root'] = '/original/' + group['condition']
        validate_plan(plan)
        for group in plan['groups'].values():
            if group.get('condition') == 'far_above':
                group['recorded_training_root'] = '/original/far_below'
        with self.assertRaisesRegex(ValueError, 'four distinct'):
            validate_plan(plan)


if __name__ == '__main__':
    unittest.main()
