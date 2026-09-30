"""Show the observed 150-to-250-case regression; no causal attribution."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('results/checkpoint-changes.json'))
    parser.add_argument('--output-prefix', type=Path, default=Path('figures/appendix-regression'))
    args = parser.parse_args()
    data = json.loads(args.source.read_text())
    row = next(r for r in data['intervals'] if r['learning_run'] == 1
               and r['feedback'] == 'correctness-only'
               and r['before_cases'] == 150 and r['after_cases'] == 250)
    counts = [row['totals'][str(n)]['correct'] for n in (150, 250)]
    changes = row['class_correct_changes']
    appendix = changes['appendicitis']
    others = sum(v for k, v in changes.items() if k != 'appendicitis')
    net = counts[1] - counts[0]
    assert appendix + others == net
    accuracy = [n / 8 for n in counts]
    assert abs(accuracy[1] - accuracy[0] - row['change_percentage_points']) < 1e-9

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'appendix-regression',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5.5),
                                    gridspec_kw={'width_ratios': [1, 1.35]})
    fig.subplots_adjust(left=.075, right=.965, top=.74, bottom=.25, wspace=.62)
    fig.text(.075, .94, 'More training, fewer correct diagnoses', fontsize=20, weight='bold')
    fig.text(.075, .865, 'Correctness-only self-update · Learning run 1 · Same frozen evaluation patients', fontsize=11)
    left.plot([0, 1], accuracy, color='#C45A21', marker='o', linewidth=2.8, markersize=9)
    for x, value, count in zip([0, 1], accuracy, counts):
        left.text(x, value + .6, f'{value:.3f}%\n{count}/800 correct', ha='center', fontsize=11, weight='bold')
    left.text(.5, 75.8, f'{row["change_percentage_points"]:.3f} percentage points', ha='center',
              color='#9C3E12', fontsize=12, weight='bold')
    left.set(ylim=(75, 85), xlim=(-.3, 1.3), yticks=[75, 80, 85],
             xticks=[0, 1], xticklabels=['After 150 cases\nv48', 'After 250 cases\nv85'],
             ylabel='Overall accuracy (%)', title='1. Overall accuracy falls')
    left.grid(axis='y', alpha=.2)
    right.barh([2, 1, 0], [appendix, others, net],
               color=['#C45A21', '#087F8C', '#475569'], height=.52)
    right.axvline(0, color='#64748B', linewidth=1)
    for y, value in zip([2, 1, 0], [appendix, others, net]):
        right.text(value + (2 if value >= 0 else -2), y, f'{value:+d}', va='center',
                   ha='left' if value >= 0 else 'right', fontsize=14, weight='bold')
    right.set(yticks=[2, 1, 0], yticklabels=['Appendicitis', 'Other three\ndiseases combined', 'Overall change'],
              xlim=(-65, 43), xticks=[-60, -40, -20, 0, 20, 40],
              xlabel='Change in number of correct answers', title='2. Gains elsewhere do not offset the loss')
    right.spines['left'].set_visible(False)
    right.tick_params(axis='y', length=0)
    fig.text(.075, .135,
             f'Other diseases: cholecystitis {changes["cholecystitis"]:+d}, diverticulitis {changes["diverticulitis"]:+d}, '
             f'pancreatitis {changes["pancreatitis"]:+d}. Together: {appendix} + {others} = {net} correct answers.', fontsize=11)
    fig.text(.075, .075, '400 patients × 2 inference seeds = 800 attempts; unfinished answers count as incorrect.', fontsize=10)
    fig.text(.075, .025, 'These are net changes, not counts of individual reversals. The restoration experiment below tests a possible cause.', fontsize=10)
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_prefix.with_suffix('.png'), dpi=180, facecolor='white')
    svg = args.output_prefix.with_suffix('.svg')
    fig.savefig(svg, facecolor='white', metadata={'Date': None})
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    plt.close(fig)
    args.output_prefix.with_suffix('.json').write_text(json.dumps({
        'source': str(args.source), 'source_sha256': hashlib.sha256(args.source.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'patients': 400, 'inference_seeds': [0, 1], 'correct_counts': counts,
        'accuracy_percent': accuracy, 'class_correct_changes': changes,
        'net_correct_change': net, 'change_percentage_points': row['change_percentage_points']
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
