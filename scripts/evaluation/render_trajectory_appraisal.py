"""Render audited fixed-appraisal aggregates as English Markdown tables.

Usage: python -m scripts.evaluation.render_trajectory_appraisal INPUT OUTPUT
The input is produced by collect_trajectory_appraisal; this renderer does not
read clinical traces or infer missing scores.
"""
import argparse
from collections import Counter
import json
from pathlib import Path


CONDITIONS = ('far_below', 'slightly_below', 'slightly_above', 'far_above')
CUTOFFS = (50, 100, 150, 250)


def render(report):
    cells = report['cells']
    lines = [
        '## Accuracy across training checkpoints', '',
        'Each entry is the mean of inference seeds 0 and 1 on the same 400 patients. '
        'Failed sessions count as incorrect. These are 800 attempts, not 800 independent patients. '
        'Primary checkpoints are 100 and 250; 50 and 150 are supplementary.', '',
        '| Reflection appraisal | 50 cases | 100 cases | 150 cases | 250 cases |',
        '| --- | ---: | ---: | ---: | ---: |',
    ]
    groups = [(c.replace('_', ' ').capitalize(), c) for c in CONDITIONS]
    groups += [('No appraisal, learning run 1', 'neutral_learning1'),
               ('No appraisal, learning run 2', 'neutral_learning2')]
    for label, key in groups:
        values = [cells[f'{key}_after{n:04d}'] for n in CUTOFFS]
        scores = [f"{v['mean_accuracy_percent']:.3f}%" if v['status'] == 'complete'
                  else 'Pending' for v in values]
        lines.append('| ' + ' | '.join([label, *scores]) + ' |')
    lines += ['', f"Matching empty skills: **{cells['empty']['mean_accuracy_percent']:.3f}%**. "
              'Both neutral trajectories and the empty library reuse historical evaluations.', '',
              '## Exact libraries and execution failures', '',
              '| Appraisal | Training cases | Library | Seed 0 | Seed 1 | Failed, seed 0 / 1 | Failure reasons across both seeds |',
              '| --- | ---: | --- | ---: | ---: | ---: | --- |']
    for condition in CONDITIONS:
        for cutoff in CUTOFFS:
            cell = cells[f'{condition}_after{cutoff:04d}']
            runs = {r['seed']: r['summary'] for r in cell.get('runs', [])}
            scores = [f"{runs[s]['accuracy_percent']:.2f}%" if s in runs else 'Pending'
                      for s in (0, 1)]
            failed = ' / '.join(str(runs[s]['failed']) if s in runs else 'Pending'
                                for s in (0, 1))
            reasons = Counter()
            for summary in runs.values():
                reasons.update(summary['failure_reasons'])
            labels = {'StepBudgetExceeded': 'Step budget exhausted'}
            reason_text = '; '.join(f'{labels.get(k, k)}: {v}' for k, v in sorted(reasons.items()))
            if len(runs) < 2:
                reason_text = (reason_text + '; ' if reason_text else '') + 'Pending seed pair'
            version = f"v{cell['version']}" if 'version' in cell else 'Pending'
            lines.append(f"| {condition.replace('_', ' ').capitalize()} | {cutoff} | "
                         f"{version} | {' | '.join(scores)} | {failed} | {reason_text or 'None'} |")
    lines += ['', '## Primary comparisons with no appraisal, learning run 1', '',
              'Differences are percentage points. Intervals use 5,000 disease-stratified '
              'patient bootstrap samples, keeping both inference seeds together. They '
              'describe these frozen libraries and do not estimate learning-run variability '
              'or adjust for multiple comparisons.', '',
              '| Appraisal | Training cases | Difference [95% interval], pp |',
              '| --- | ---: | ---: |']
    for condition in CONDITIONS:
        for cutoff in (100, 250):
            key = f'{condition}_after{cutoff:04d}_minus_neutral_learning1_after{cutoff:04d}'
            contrast = report['contrasts'][key]
            value = 'Pending'
            if contrast['status'] == 'complete':
                lo, hi = contrast['patient_bootstrap_95_percentile_pp']
                value = f"{contrast['mean_accuracy_delta_pp']:+.3f} [{lo:+.3f}, {hi:+.3f}]"
            lines.append(f"| {condition.replace('_', ' ').capitalize()} | {cutoff} | {value} |")
    lines += ['', '## Training updates through case 250', '',
              'Rejected reflections are not deliberate decisions to keep the library unchanged.', '',
              '| Appraisal | Published changes | Validated unchanged | Rejected |',
              '| --- | ---: | ---: | ---: |']
    for condition in CONDITIONS:
        execution = cells[f'{condition}_after0250'].get('training_execution')
        values = ([str(execution['update_outcomes'].get(k, 0))
                   for k in ('accepted', 'unchanged', 'rejected')]
                  if execution else ['Pending'] * 3)
        lines.append('| ' + ' | '.join([condition.replace('_', ' ').capitalize(), *values]) + ' |')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(render(json.loads(args.input.read_text())))


if __name__ == '__main__':
    main()
