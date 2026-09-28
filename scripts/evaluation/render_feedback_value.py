"""Render complete audited feedback-value aggregates without selecting results.

This is a presentation layer for collect_feedback_value, not an artifact audit.
"""
import argparse
import json
from pathlib import Path
import re


def label(name):
    if name == 'empty':
        return 'Empty skills'
    match = re.fullmatch(r'(self_gt|self_correct_only|qwen_gt|qwen_correct_only|no_feedback|gt|correct_only)_0([12])(?:_after(\d{4}))?', name)
    if not match:
        raise ValueError(f'Unknown condition: {name}')
    method, repetition, cutoff = match.groups()
    methods = {'self_gt': 'Self-update + GT', 'gt': 'Self-update + GT',
               'self_correct_only': 'Self-update + correctness-only',
               'correct_only': 'Self-update + correctness-only',
               'qwen_gt': 'Qwen3.8-27B-FP8 update + GT',
               'qwen_correct_only': 'Qwen3.8-27B-FP8 update + correctness-only',
               'no_feedback': 'Self-update + trajectory-only'}
    return f'{methods[method]}, learning run {repetition}' + (f', {int(cutoff)} cases' if cutoff else '')


def expected(section):
    if section == 'uniform':
        names = ['empty'] + [f'{method}_0{r}' for method in
            ['self_gt', 'self_correct_only', 'qwen_gt', 'qwen_correct_only', 'no_feedback'] for r in [1, 2]]
        return names
    cutoffs = [100, 250] if section == 'original' else [50, 150]
    return [f'{method}_0{r}_after{n:04d}' for r in [1, 2] for n in cutoffs
            for method in ['gt', 'correct_only', 'no_feedback']]


def comparisons(section):
    result = {}
    if section == 'uniform':
        for name in expected(section):
            if name != 'empty':
                result[name + '_minus_empty'] = (name, 'empty')
        for r in [1, 2]:
            for updater in ['self', 'qwen']:
                result[f'{updater}_{r}_gt_minus_correctness_only'] = (
                    f'{updater}_gt_0{r}', f'{updater}_correct_only_0{r}')
            for feedback in ['gt', 'correct_only']:
                result[f'{feedback}_{r}_qwen_minus_self'] = (f'qwen_{feedback}_0{r}', f'self_{feedback}_0{r}')
                result[f'{feedback}_{r}_minus_no_feedback'] = (f'self_{feedback}_0{r}', f'no_feedback_0{r}')
    else:
        for r in [1, 2]:
            for n in ([100, 250] if section == 'original' else [50, 150]):
                for feedback in ['gt', 'correct_only']:
                    result[f'{feedback}_{r}_minus_no_feedback_after{n:04d}'] = (
                        f'{feedback}_0{r}_after{n:04d}', f'no_feedback_0{r}_after{n:04d}')
    return result


def render(data, section, source_name):
    names = expected(section)
    if set(data['conditions']) != set(names):
        raise ValueError('Report requires every declared condition; partial tables are not accepted')
    titles = {'uniform': 'Final skill libraries with a uniform 32K diagnosis budget',
              'original': 'Does correctness feedback improve self-update?',
              'supplementary': 'Supplementary trajectory-only checkpoints at 50 and 150 cases'}
    lines = [f'# {titles[section]}', '', data['scope'], '',
             'The diagnosis model is **Qwen3-30B-A3B-Instruct-2507-FP8** in every condition. '
             'Self-update uses this same model; the stronger updater is Qwen3.8-27B-FP8.', '',
             f'[Audited aggregate data]({source_name}) · [Protocol](feedback-value-protocol.md)', '']
    if section == 'uniform':
        lines += ['All nonempty libraries are frozen after 250 training cases. This is the separate '
                  '400-patient cohort, already used in earlier evaluations. It is not a never-used test set. '
                  'These 32K results do not replace the original 16K learning curves.', '']
    else:
        lines += ['Original 400 holdout patients; 16K diagnosis context. GT and correctness-only '
                  'comparators are historical evaluations of the matching training seed and checkpoint. '
                  'Trajectory-only withholds evaluator correctness and GT, including in reflection history.', '']
    lines += ['| Condition | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seeds 0 / 1 |',
              '| --- | ---: | ---: | ---: | ---: |']
    summaries = {}
    for name in names:
        condition = data['conditions'][name]
        runs = condition['runs']
        if len(runs) != 2 or {r['seed'] for r in runs} != {0, 1}:
            raise ValueError(f'Missing or duplicate inference seed: {name}')
        pair = [next(r['summary'] for r in runs if r['seed'] == seed) for seed in [0, 1]]
        if any(s['cases'] != 400 for s in pair):
            raise ValueError(f'Incomplete case denominator: {name}')
        for summary in pair:
            if abs(summary['accuracy_percent'] - summary['correct'] / 4) > 1e-8:
                raise ValueError(f'Inconsistent accuracy: {name}')
        mean = sum(s['accuracy_percent'] for s in pair) / 2
        if abs(mean - condition['mean_accuracy_percent']) > 1e-8:
            raise ValueError(f'Inconsistent mean: {name}')
        summaries[name] = pair
        lines.append(f'| {label(name)} | {pair[0]["accuracy_percent"]:.3f}% | '
                     f'{pair[1]["accuracy_percent"]:.3f}% | **{mean:.3f}%** | '
                     f'{pair[0]["failed"]} / {pair[1]["failed"]} |')
    lines += ['', 'Each mean covers two inference seeds on the same 400 patients, not 800 independent '
              'patients. Unfinished sessions count as incorrect. A completed wrong answer also counts '
              'as incorrect; zero unfinished sessions does not imply zero diagnostic errors.', '']
    if all('response_outcomes' in summary for pair in summaries.values() for summary in pair):
        lines += ['<details>', '<summary>Why sessions receive an incorrect score</summary>', '',
                  'Counts sum both inference seeds (800 sessions per condition). These are disjoint '
                  'score categories. A valid-format unmatched answer can name another disease, give '
                  'a differential or negation, or withhold a diagnosis; this column does **not** '
                  'classify all such answers as abstentions.', '',
                  '| Condition | Wrong target disease | Valid format, unmatched diagnosis | Invalid format | Unfinished |',
                  '| --- | ---: | ---: | ---: | ---: |']
        keys = ['completed_wrong_label', 'completed_valid_unmatched', 'completed_invalid_format', 'unfinished']
        for name, pair in summaries.items():
            for summary in pair:
                outcomes = summary['response_outcomes']
                if sum(outcomes.values()) != 400 or outcomes['correct'] != summary['correct'] or outcomes['unfinished'] != summary['failed']:
                    raise ValueError(f'Inconsistent response partition: {name}')
            values = [str(sum(s['response_outcomes'][key] for s in pair)) for key in keys]
            lines.append('| ' + label(name) + ' | ' + ' | '.join(values) + ' |')
        lines += ['', '</details>', '']
    lines += [
              '## Where the answers change', '',
              'Correct answers by disease, shown as seed 0 / seed 1. Denominators are patients per seed.', '',
              '| Condition | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis |',
              '| --- | ---: | ---: | ---: | ---: |']
    for name, pair in summaries.items():
        cells = []
        for disease in ['appendicitis', 'cholecystitis', 'diverticulitis', 'pancreatitis']:
            a, b = [s['classes'][disease] for s in pair]
            if a['cases'] != b['cases']:
                raise ValueError('Disease denominators differ between seeds')
            cells.append(f'{a["correct"]}/{a["cases"]} · {b["correct"]}/{b["cases"]}')
        lines.append('| ' + label(name) + ' | ' + ' | '.join(cells) + ' |')
    pairs = comparisons(section)
    if set(data['contrasts']) != set(pairs):
        raise ValueError('Missing or unexpected declared comparisons')
    lines += ['', '<details>', '<summary>All declared paired comparisons</summary>', '',
              'Positive differences favor the first condition. Units are percentage points. '
              'Intervals resample patients within disease, keeping both seeds together.', '',
              '| First condition | Reference condition | Difference | Paired 95% interval |',
              '| --- | --- | ---: | ---: |']
    for key, (first, reference) in pairs.items():
        contrast = data['contrasts'][key]
        delta = contrast['mean_accuracy_delta_pp']
        calculated = data['conditions'][first]['mean_accuracy_percent'] - data['conditions'][reference]['mean_accuracy_percent']
        if abs(delta - calculated) > 1e-8 or contrast['patients'] != 400:
            raise ValueError(f'Comparison direction or denominator mismatch: {key}')
        low, high = contrast['patient_bootstrap_95_percentile_pp']
        lines.append(f'| {label(first)} | {label(reference)} | {delta:+.3f} | {low:+.3f} to {high:+.3f} |')
    lines += ['', '</details>', '', '## Interpretation limits', '']
    lines += ['- ' + note for note in data['notes']]
    lines += ['- GT is a richer historical feedback payload, including formatting and runtime metadata; '
              'the GT contrast does not isolate the diagnosis name alone.',
              '- All predeclared paired contrasts and patient-bootstrap intervals are in the linked '
              'aggregate data. They condition on these frozen libraries and do not establish stability '
              'across independent learning runs.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--section', required=True, choices=['uniform', 'original', 'supplementary'])
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    content = render(json.loads(args.input.read_text()), args.section, args.input.name)
    with args.output.open('x') as stream:
        stream.write(content)


if __name__ == '__main__':
    main()
