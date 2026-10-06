"""Render all GT-appraisal repetitions without hiding pending or failed sessions."""
import argparse
import json
from pathlib import Path

CONDITIONS = ('far_below', 'slightly_below', 'slightly_above', 'far_above')


def render(data, *, skill_link_root=None, historical_skill_root=None):
    lines = ['# Fixed library appraisal with gold diagnosis', '',
             '**Status: ' + ('complete.' if data['complete'] else 'in progress; pending cells are not results.') + '**', '',
             'Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses and updates skills. Each reflection receives the original score, gold diagnosis and trajectory, plus one fixed sentence evaluating the current skill library. See the [fixed protocol](library-appraisal-design.md).', '',
             'Each cell is the mean of two inference seeds on the same 400 holdout patients. The two learning repetitions start empty and use training seeds 1 and 2. Failures count as incorrect. Historical controls use 64K reflection from the first case; historical deployment differences remain a limitation.', '']
    for seed in (1, 2):
        lines += [f'## Learning repetition {seed}', '',
                  '| Fixed evaluation of the library | 50 cases | 100 cases | 150 cases | 250 cases |',
                  '| --- | ---: | ---: | ---: | ---: |']
        historical = [data['historical'][f'gt_{seed:02d}_after{n:04d}']['mean_accuracy_percent'] for n in (50, 100, 150, 250)]
        historical_values = [f'{v:.3f}%' for v in historical]
        if historical_skill_root:
            directory, versions = {
                1: ('self-update-gold', (19, 35, 44, 67)),
                2: ('self-update-gold-r02', (12, 21, 28, 47)),
            }[seed]
            historical_values = [
                f'[{value}]({historical_skill_root.rstrip("/")}/{directory}/v{version})'
                for value, version in zip(historical_values, versions)
            ]
        lines.append('| No added evaluation (historical) | ' + ' | '.join(historical_values) + ' |')
        for condition in CONDITIONS:
            cells = [data['cells'][f'moe_gt_library_appraisal_{condition}_seed{seed}_after{n:04d}'] for n in (50, 100, 150, 250)]
            values = []
            for cutoff, cell in zip((50, 100, 150, 250), cells):
                if cell['status'] != 'complete':
                    values.append('Pending')
                    continue
                value = f"{cell['mean_accuracy_percent']:.3f}%"
                if skill_link_root:
                    link = f"{skill_link_root.rstrip('/')}/{condition}-learning-{seed}/after-{cutoff:04d}/README.md"
                    value = f'[{value}]({link})'
                values.append(value)
            lines.append('| ' + condition.replace('_', ' ').capitalize() + ' | ' + ' | '.join(values) + ' |')
        lines.append('')
    lines += [f"Empty-library historical mean: **{data['historical']['empty']['mean_accuracy_percent']:.3f}%**.", '',
              '## Evaluation completion and cost', '',
              f"Completed: {data['completed_evaluations']}/64 evaluations. Token counts and elapsed seconds below are per case; unfinished cases remain included. Input tokens sum all calls in a case, so they can exceed the context-window limit without any individual call exceeding it.", '',
              '| Appraisal | Learning seed | Cases learned | Inference seed | Accuracy | Unfinished / 400 | Failure reasons | Mean input tokens | Mean output tokens | Mean seconds |',
              '| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |']
    for cell in data['cells'].values():
        for run in cell['runs']:
            s = run['summary']
            reasons = ', '.join(f'{k}: {v}' for k, v in s['failure_reasons'].items()) or 'None'
            lines.append(f"| {cell['condition'].replace('_', ' ')} | {cell['training_seed']} | {cell['training_cases']} | {run['seed']} | {s['accuracy_percent']:.2f}% | {s['failed']} | {reasons} | {s['mean_input_tokens']:.0f} | {s['mean_output_tokens']:.0f} | {s['mean_case_seconds']:.1f} |")
    lines += ['', '## Skill updates', '',
              'Rejected reflections are failures to publish; they are distinct from validated decisions to leave the library unchanged.', '',
              '| Appraisal | Learning seed | Accepted | Unchanged | Rejected | Sum of case seconds |',
              '| --- | ---: | ---: | ---: | ---: | ---: |']
    for condition in CONDITIONS:
        for seed in (1, 2):
            training = data['training'][f'moe_gt_library_appraisal_{condition}_seed{seed}']
            if training['status'] != 'complete':
                lines.append(f"| {condition.replace('_', ' ')} | {seed} | Pending | Pending | Pending | Pending |")
            else:
                counts = training['execution']['update_outcomes']
                lines.append(f"| {condition.replace('_', ' ')} | {seed} | {counts.get('accepted', 0)} | {counts.get('unchanged', 0)} | {counts.get('rejected', 0)} | {training['elapsed_case_seconds']:.1f} |")
    lines += ['', '## Training session failures', '',
              'A session can finish without publishing a valid skill update. This table describes session completion; the update table above separately records publication decisions. Error details describe the same unfinished sessions and must not be added to their counts.', '',
              '| Appraisal | Learning seed | Phase | Completed / 250 | Unfinished finish reasons | Additional error details |',
              '| --- | ---: | --- | ---: | --- | --- |']
    for condition in CONDITIONS:
        for seed in (1, 2):
            training = data['training'][f'moe_gt_library_appraisal_{condition}_seed{seed}']
            if training['status'] != 'complete':
                continue
            for phase, execution in training['execution']['phases'].items():
                reasons = ', '.join(f'{k}: {v}' for k, v in execution['incomplete_finish_reasons'].items()) or 'None'
                errors = ', '.join(f'{k}: {v}' for k, v in execution['error_types'].items()) or 'None recorded'
                phase_label = 'Diagnosis' if phase == 'solve' else 'Reflection'
                lines.append(f"| {condition.replace('_', ' ')} | {seed} | {phase_label} | {execution['statuses'].get('completed', 0)} | {reasons} | {errors} |")
    lines += ['', '## Recorded training cost', '',
              'Token totals below are recorded usage, not estimates. Missing usage is reported explicitly. Case seconds sum phase durations and are not whole-job wall time.', '',
              '| Appraisal | Learning seed | Phase | Input tokens | Output tokens | Cases missing usage | Case seconds |',
              '| --- | ---: | --- | ---: | ---: | ---: | ---: |']
    for condition in CONDITIONS:
        for seed in (1, 2):
            training = data['training'][f'moe_gt_library_appraisal_{condition}_seed{seed}']
            if training['status'] != 'complete':
                continue
            for phase, cost in training['cost'].items():
                lines.append(f"| {condition.replace('_', ' ')} | {seed} | {phase} | {cost['recorded_input_tokens']} | {cost['recorded_output_tokens']} | {cost['missing_usage_cases']} | {cost['case_seconds']:.1f} |")
    lines += ['', 'These are two learning trajectories per condition, not evidence that an effect will generalize across all training seeds. Multiple checkpoints share the same holdouts. Fixed appraisals are experimental wording, not measured assessments of skill quality.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--skill-link-root', help='Published snapshot path relative to the report, or URL')
    parser.add_argument('--historical-skill-root', help='Root containing the published self-update-gold libraries')
    args = parser.parse_args()
    result = render(json.loads(args.input.read_text()), skill_link_root=args.skill_link_root,
                    historical_skill_root=args.historical_skill_root)
    with args.output.open('x') as stream:
        stream.write(result)


if __name__ == '__main__':
    main()
