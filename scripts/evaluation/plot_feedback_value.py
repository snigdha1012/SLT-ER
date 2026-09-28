"""Plot complete original400 feedback comparisons, preserving the existing figures.

Run with python -m scripts.evaluation.plot_feedback_value. Requires matplotlib.
"""
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from scripts.evaluation.render_feedback_value import render

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('primary', type=Path)
    parser.add_argument('--supplementary', type=Path)
    parser.add_argument('--output-prefix', required=True, type=Path)
    args = parser.parse_args()
    data = json.loads(args.primary.read_text())
    render(data, 'original', args.primary.name)  # Reject incomplete or inconsistent tables.
    conditions = dict(data['conditions'])
    cutoffs = [100, 250]
    inputs = [args.primary]
    if args.supplementary:
        extra = json.loads(args.supplementary.read_text())
        render(extra, 'supplementary', args.supplementary.name)
        if extra['plan_sha256'] != data['plan_sha256']:
            raise ValueError('Primary and supplementary reports refer to different plans')
        conditions.update(extra['conditions'])
        cutoffs = [50, 100, 150, 250]
        inputs.append(args.supplementary)
    baseline_path = ROOT / 'results/skill-mechanisms-data.json'
    baseline = json.loads(baseline_path.read_text())['baseline']
    if len(baseline) != 2 or {r['seed'] for r in baseline} != {0, 1} or any(r['cases'] != 400 for r in baseline):
        raise ValueError('Original400 baseline requires both full inference seeds')
    baseline_mean = sum(r['correct'] / r['cases'] * 100 for r in baseline) / 2
    inputs.append(baseline_path)
    paths = [args.output_prefix.with_suffix('.' + ext) for ext in ['png', 'svg', 'json']]
    if any(p.exists() for p in paths):
        raise FileExistsError('Choose a new output prefix; existing figures are preserved')
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'feedback-value'})
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.5), sharey=True)
    fig.subplots_adjust(left=.075, right=.98, bottom=.23, top=.78, wspace=.13)
    series = [('gt', 'Gold diagnosis feedback (GT)', '#087F8C'),
              ('correct_only', 'Correctness-only feedback', '#C45A21'),
              ('no_feedback', 'Trajectory only (no score or GT)', '#64748B')]
    for repetition, ax in enumerate(axes, 1):
        for i, (method, title, color) in enumerate(series):
            values = [conditions[f'{method}_0{repetition}_after{n:04d}']['mean_accuracy_percent'] for n in cutoffs]
            positions = [x + (i - 1) * .26 for x in range(len(cutoffs))]
            bars = ax.bar(positions, values, width=.24, color=color, label=title, zorder=3)
            ax.bar_label(bars, labels=[f'{v:.3f}' for v in values], padding=3 + i * 8, fontsize=8,
                         bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .5}, zorder=5)
        ax.axhline(baseline_mean, color='#334155', linestyle=(0, (5, 4)), linewidth=1.2,
                   label=f'Empty skills: {baseline_mean:.3f}%')
        ax.set(title=f'Learning run {repetition}', xticks=list(range(len(cutoffs))),
               xticklabels=cutoffs, xlabel='Training cases', ylim=(0, 105), yticks=range(0, 101, 20))
        ax.grid(axis='y', color='#E4E9ED'); ax.set_axisbelow(True)
        ax.spines[['top', 'right']].set_visible(False)
        ax.spines[['left', 'bottom']].set_color('#CBD3DA')
    axes[0].set_ylabel('Holdout diagnosis accuracy (%)')
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper left', bbox_to_anchor=(.068, .885), ncol=4, frameon=False, fontsize=9)
    fig.text(.075, .96, 'Does correctness feedback improve self-update?', fontsize=18, weight='bold', color='#182B3A')
    fig.text(.075, .915, 'Diagnosis and skill updates: Qwen3-30B-A3B-Instruct-2507-FP8', fontsize=11, color='#52616D')
    fig.text(.075, .13, 'Each bar averages inference seeds 0 and 1 on the original 400 patients; unfinished sessions count as incorrect.', fontsize=10)
    fig.text(.075, .085, '16K diagnosis / 64K reflection. GT and correctness-only are historical comparators with matched training seeds.', fontsize=10)
    fig.text(.075, .04, 'GT includes richer evaluator metadata. See the report for paired intervals.' +
             (' 50/150-case checkpoints are supplementary.' if args.supplementary else ''), fontsize=10)
    fig.savefig(paths[0], dpi=180, facecolor='white')
    fig.savefig(paths[1], facecolor='white', metadata={'Date': None})
    plt.close(fig)
    paths[2].write_text(json.dumps({'inputs': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
                                  'matplotlib_version': matplotlib.__version__, 'checkpoints': cutoffs,
                                  'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, indent=2) + '\n')


if __name__ == '__main__':
    main()
