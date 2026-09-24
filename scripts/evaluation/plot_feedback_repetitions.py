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
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.8), sharey=True)
    fig.subplots_adjust(left=.075, right=.98, bottom=.27, top=.78, wspace=.12)
    all_values = []
    for ax, (replicate, suffix) in zip(axes, [(1, ''), (2, '-r02')]):
        for slug, label, color, marker in [
                ('gold', 'Gold diagnosis feedback (GT)', '#087F8C', 'o'),
                ('correctness-only', 'Correctness-only feedback', '#C45A21', 's')]:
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
            for n, mean in zip(CHECKPOINTS, means):
                offset = 13 if (replicate == 2 and slug == 'gold') or (replicate == 1 and n >= 150 and slug == 'gold') or (replicate == 1 and n <= 100 and slug == 'correctness-only') else -22
                ax.annotate(f'{mean:.3f}%', (n, mean), xytext=(0, offset),
                            textcoords='offset points', ha='center',
                            color=color, fontsize=9, weight='bold')
            all_values.extend(means)
            ax.plot(CHECKPOINTS, means, marker=marker,
                    linestyle='-', color=color, linewidth=2.4, markersize=6,
                    label=label)
        ax.axhline(80.75, color='#667580', linestyle=(0, (5, 4)), linewidth=1.2)
        ax.text(260, 81.0, 'Empty skills: 80.75%', ha='right', fontsize=9, color='#52616D')
        ax.set_title(f'Learning run {replicate} (training seed {replicate})',
                     fontsize=12, weight='bold', pad=15)
        ax.set(xticks=CHECKPOINTS, xlim=(25, 275), xlabel='Training cases')
        ax.grid(axis='y', color='#E4E9ED');ax.set_axisbelow(True)
        ax.spines[['top', 'right']].set_visible(False)
        ax.spines[['left', 'bottom']].set_color('#CBD3DA')
    lower = math.floor((min(all_values) - 2) / 5) * 5
    upper = min(100, math.ceil((max(all_values) + 2) / 5) * 5)
    axes[0].set(ylim=(lower, upper), ylabel='Holdout diagnosis accuracy (%)')
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper left', bbox_to_anchor=(.067, .91), ncol=2, frameon=False)
    fig.suptitle('Gold diagnosis vs correctness-only feedback', x=.075,
                 y=.985, ha='left', fontsize=17, weight='bold', color='#182B3A')
    fig.text(.075, .13, 'Each point: mean of inference seeds 0 and 1 on the same 400 holdout patients.',
             fontsize=10, color='#52616D')
    fig.text(.075, .085, 'Each condition starts from empty skills in each learning run; patient order is fixed. Lines connect measured means.',
             fontsize=10, color='#52616D')
    fig.text(.075, .04, 'Learning run 2 changed evaluation batching; see the recorded deployment amendment.',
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
