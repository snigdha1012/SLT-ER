"""Plot two independent learning trajectories from published checkpoint records.

Run: python scripts/evaluation/plot_feedback_repetitions.py
Requires matplotlib; no clinical records or GPU required.
"""
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
CHECKPOINTS = [50, 100, 150, 250]

def main():
    records = json.loads((ROOT / 'results/skills/checkpoints.json').read_text())
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'feedback-repetitions'})
    fig, axes = plt.subplots(1, 2, figsize=(12, 6), sharey=True)
    fig.subplots_adjust(left=.075, right=.98, bottom=.24, top=.78, wspace=.12)
    all_values = []
    for ax, (slug, title) in zip(axes, [('gold', 'Gold diagnosis feedback'),
                                     ('correctness-only', 'Correctness-only feedback')]):
        for replicate, suffix, color, style in [(1, '', '#087F8C', '-'),
                                                 (2, '-r02', '#B44B2A', '--')]:
            rows = {r['training_cases']: r for r in records
                    if r['experiment'] == f'self-update-{slug}{suffix}'}
            assert set(rows) == set(CHECKPOINTS)
            means = []
            for n in CHECKPOINTS:
                evaluations = rows[n]['evaluations']
                assert len(evaluations) == 2 and {x['seed'] for x in evaluations} == {0, 1}
                assert all(x['cases'] == 400 for x in evaluations)
                mean = sum(x['correct'] / 400 * 100 for x in evaluations) / 2
                means.append(mean)
            all_values.extend(means)
            ax.plot(CHECKPOINTS, means, marker='o' if replicate == 1 else 's',
                    linestyle=style, color=color, linewidth=2, markersize=6,
                    label=f'R0{replicate} (training seed {replicate})')
        ax.set_title(title, fontsize=12, weight='bold', pad=15)
        ax.set(xticks=CHECKPOINTS, xlim=(35, 265), xlabel='Training cases')
        ax.grid(axis='y', color='#E4E9ED');ax.set_axisbelow(True)
        ax.spines[['top', 'right']].set_visible(False)
        ax.spines[['left', 'bottom']].set_color('#CBD3DA')
    lower = math.floor((min(all_values) - 2) / 5) * 5
    upper = min(100, math.ceil((max(all_values) + 2) / 5) * 5)
    axes[0].set(ylim=(lower, upper), ylabel='Holdout diagnosis accuracy (%)')
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper left', bbox_to_anchor=(.067, .91), ncol=2, frameon=False)
    fig.suptitle('Feedback learning across two independent trajectories', x=.075,
                 y=.985, ha='left', fontsize=17, weight='bold', color='#182B3A')
    fig.text(.075, .13, 'Each point: mean of inference seeds 0 and 1 on the same 400 holdout patients.',
             fontsize=10, color='#52616D')
    fig.text(.075, .085, 'Both repetitions start from empty skills; training order is fixed. Lines are not confidence intervals.',
             fontsize=10, color='#52616D')
    fig.text(.075, .04, 'R02 changes evaluation batching after its first run; see the recorded deployment amendment.',
             fontsize=10, color='#52616D')
    for extension in ['png', 'svg']:
        options = {'dpi': 180} if extension == 'png' else {'metadata': {'Date': None}}
        path = ROOT / 'figures' / f'feedback-repetitions.{extension}'
        fig.savefig(path, facecolor='white', **options)
        if extension == 'svg':
            path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
    plt.close(fig)

if __name__ == '__main__':
    main()
