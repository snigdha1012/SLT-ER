"""Plot the original-cohort feedback comparison for both skill updaters.

Consumes audited aggregate reports; does not read or modify experiment records.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def paired_mean(records):
    if len(records) != 2 or {r['seed'] for r in records} != {0, 1}:
        raise ValueError('A plotted point requires both inference seeds')
    if any(r['cases'] != 400 or not 0 <= r['correct'] <= 400 for r in records):
        raise ValueError('A plotted point requires 400 patients per seed')
    return sum(r['correct'] for r in records) / 8


def build_series(primary, supplementary=None):
    inputs = []

    def read(path):
        inputs.append(path)
        return json.loads(path.read_text())

    new = read(primary)
    if new['section'] != 'primary':
        raise ValueError('Expected the primary stronger-updater report')
    plan = ROOT / 'results/stronger-trajectory-only-plan.json'
    inputs.append(plan)
    if new['plan_sha256'] != hashlib.sha256(plan.read_bytes()).hexdigest():
        raise ValueError('Stronger-updater report uses another plan')
    points = dict(new['checkpoints'])
    if supplementary:
        extra = read(supplementary)
        if extra['section'] != 'supplementary' or extra['plan_sha256'] != new['plan_sha256']:
            raise ValueError('Supplementary report uses another section or plan')
        if points.keys() & extra['checkpoints'].keys():
            raise ValueError('Reports contain duplicate checkpoints')
        points.update(extra['checkpoints'])
    old = read(ROOT / 'results/trajectory-only-original400-results.json')['conditions']
    old.update(read(ROOT / 'results/trajectory-only-supplementary-results.json')['conditions'])
    qwen = read(ROOT / 'results/qwen38-feedback.json')
    qwen2 = read(ROOT / 'results/qwen38-correctness-only-run2.json')
    reference = read(ROOT / 'results/stronger-editor-original100-reference.json')
    baseline = paired_mean(read(ROOT / 'results/skill-mechanisms-data.json')['baseline'])
    series = []

    def append(updater, repetition, feedback, values):
        series.append(dict(updater=updater, repetition=repetition, feedback=feedback,
                           points=[dict(training_cases=n, accuracy_percent=paired_mean(r))
                                   for n, r in sorted(values)]))

    for repetition in (1, 2):
        for feedback, prefix in [('gt', 'gt'), ('correctness', 'correct_only'), ('trajectory', 'no_feedback')]:
            values = []
            for n in (50, 100, 150, 250):
                cell = old[f'{prefix}_0{repetition}_after{n:04d}']
                values.append((n, [dict(seed=r['seed'], cases=r['summary']['cases'], correct=r['summary']['correct'])
                                   for r in cell['runs']]))
            append('self', repetition, feedback, values)
        selected = [p for p in points.values() if p['repetition'] == repetition and p['cohort'] == 'original400']
        expected = [50, 100, 150, 250] if supplementary else [100, 250]
        if sorted(p['training_cases'] for p in selected) != expected:
            raise ValueError('Missing or duplicate original-cohort checkpoint')
        append('qwen', repetition, 'trajectory', [
            (p['training_cases'], [dict(seed=r['seed'], cases=r['summary']['cases'], correct=r['summary']['correct'])
                                   for r in p['runs']]) for p in selected])
    append('qwen', 1, 'gt', [(100, [dict(seed=r['seed'], cases=400, correct=r['correct'])
                                   for r in reference['runs']]),
                             (250, [dict(seed=0, cases=400, correct=354),
                                    dict(seed=1, cases=400, correct=qwen['gold_250_seed1']['correct'])])])
    # The historical GT seed-0 count is published in stronger-editor.md; its
    # raw record is unavailable locally and cannot supply a paired interval.
    inputs.append(ROOT / 'results/stronger-editor.md')
    append('qwen', 2, 'gt', [(p['training_cases'], p['evaluations'])
                            for p in qwen['gold_learning_run2']['checkpoints']])
    append('qwen', 1, 'correctness', [(p['training_cases'], p['evaluations']) for p in qwen['checkpoints']])
    append('qwen', 2, 'correctness', [(p['training_cases'], [dict(seed=r['seed'], cases=r['summary']['cases'],
        correct=r['summary']['correct']) for r in p['runs']]) for p in qwen2['checkpoints']])
    return series, baseline, inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('primary', type=Path)
    parser.add_argument('--supplementary', type=Path)
    parser.add_argument('--output-prefix', type=Path, required=True)
    parser.add_argument('--focused', action='store_true',
                        help='Show GT and correctness-only on a shared 70–95 percent axis')
    args = parser.parse_args()
    series, baseline, inputs = build_series(args.primary, args.supplementary)
    if args.focused:
        series = [s for s in series if s['feedback'] != 'trajectory']
    outputs = [args.output_prefix.with_suffix('.' + suffix) for suffix in ['png', 'svg', 'json']]
    if any(p.exists() for p in outputs):
        raise FileExistsError('Choose a new output prefix; existing figures are preserved')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'feedback-updaters'})
    fig, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True, sharey=True)
    fig.subplots_adjust(left=.085, right=.97, bottom=.20, top=.78, hspace=.42, wspace=.12)
    colors = {'gt': '#087F8C', 'correctness': '#C45A21', 'trajectory': '#64748B'}
    if args.focused:
        colors.pop('trajectory')
    labels = {'gt': 'Gold diagnosis feedback (GT)', 'correctness': 'Correctness-only',
              'trajectory': 'Trajectory only (no score or GT)'}
    for row, updater in enumerate(['self', 'qwen']):
        for col, repetition in enumerate([1, 2]):
            ax = axes[row, col]
            for feedback in colors:
                cell = next(s for s in series if (s['updater'], s['repetition'], s['feedback']) ==
                            (updater, repetition, feedback))
                ax.plot([p['training_cases'] for p in cell['points']],
                        [p['accuracy_percent'] for p in cell['points']],
                        color=colors[feedback], marker='o', linewidth=2, label=labels[feedback])
            ax.axhline(baseline, color='#334155', linestyle='--', linewidth=1,
                       label=f'Empty skills: {baseline:.3f}%')
            ax.set(title=f'{"Self-update" if updater == "self" else "Qwen3.8-27B-FP8 update"} · Learning run {repetition}',
                   ylim=(70, 95) if args.focused else (0, 100), xlim=(35, 265),
                   xticks=[50, 100, 150, 250],
                   yticks=range(70, 96, 5) if args.focused else range(0, 101, 20))
            ax.grid(axis='y', color='#E4E9ED'); ax.set_axisbelow(True)
            ax.spines[['top', 'right']].set_visible(False)
            if col == 0: ax.set_ylabel('Diagnosis accuracy (%)')
            if row == 1: ax.set_xlabel('Training cases')
    fig.text(.085, .955, 'GT versus correctness-only across skill updaters' if args.focused else
             'Feedback and the skill-update model', fontsize=19, weight='bold')
    fig.text(.085, .914, 'Diagnosis in every panel: Qwen3-30B-A3B-Instruct-2507-FP8', fontsize=11)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc='upper left',
               bbox_to_anchor=(.078, .89), ncol=2, frameon=False, fontsize=10)
    fig.text(.085, .125, 'Same original 400 patients; each point averages inference seeds 0 and 1. Failures count as incorrect.', fontsize=10)
    fig.text(.085, .09, '16K diagnosis / 64K reflection; fixed training order. Lines connect measured checkpoints, not confidence intervals.', fontsize=10)
    fig.text(.085, .055, 'GT includes additional evaluator metadata. Qwen3.8 GT Learning run 1 has no 50/150 measurements.', fontsize=10)
    fig.text(.085, .02,
             'Shared vertical scale: 70–95%. The full-range, three-feedback overview is retained in the report.'
             if args.focused else
             'Qwen3.8 trajectory-only Learning run 2 retains identical skills at 100 and 150; fresh evaluations can vary.', fontsize=10)
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(outputs[0], dpi=180, facecolor='white')
    fig.savefig(outputs[1], facecolor='white', metadata={'Date': None})
    outputs[1].write_text('\n'.join(line.rstrip() for line in outputs[1].read_text().splitlines()) + '\n')
    plt.close(fig)
    outputs[2].write_text(json.dumps({'inputs': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'matplotlib_version': matplotlib.__version__, 'focused': args.focused,
        'y_limits': [70, 95] if args.focused else [0, 100], 'baseline_percent': baseline, 'series': series}, indent=2) + '\n')


if __name__ == '__main__':
    main()
