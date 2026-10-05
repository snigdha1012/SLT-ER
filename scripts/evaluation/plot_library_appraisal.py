"""Plot separate GT-appraisal learning repetitions from audited two-seed means."""
import argparse
import hashlib
import json
from pathlib import Path

CUTOFFS = (50, 100, 150, 250)
STYLES = {
    'far_below': ('#A84312', 'v', 'Far below target'),
    'slightly_below': ('#E18B45', 's', 'Slightly below target'),
    'slightly_above': ('#48A9A0', 'D', 'Slightly above target'),
    'far_above': ('#006D77', 'o', 'Far above target'),
}


def mean(cell):
    if cell.get('status', 'complete') != 'complete':
        return float('nan')
    runs = cell['runs']
    if len(runs) != 2 or {r['seed'] for r in runs} != {0, 1}:
        raise ValueError('Every plotted point requires both inference seeds')
    if any(r['summary']['cases'] != 400 for r in runs):
        raise ValueError('Every seed must retain all 400 cases')
    value = sum(r['summary']['correct'] for r in runs) / 8
    if abs(value - cell['mean_accuracy_percent']) > 1e-9:
        raise ValueError('Mean differs from raw correct counts')
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output_prefix', type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    if not any(c['status'] == 'complete' for c in data['cells'].values()):
        raise ValueError('No completed appraisal checkpoint to plot')
    paths = [args.output_prefix.with_suffix('.' + s) for s in ('png', 'svg', 'json')]
    if any(p.exists() for p in paths):
        raise FileExistsError('Use a new figure prefix to preserve existing artifacts')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'gt-library-appraisal',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), sharex=True, sharey=True)
    fig.subplots_adjust(left=.08, right=.98, top=.72, bottom=.20, wspace=.12)
    baseline = mean(data['historical']['empty'])
    curves = {}
    for seed, ax in enumerate(axes, 1):
        neutral = [mean(data['historical'][f'gt_{seed:02d}_after{n:04d}']) for n in CUTOFFS]
        curves[f'neutral_seed{seed}'] = neutral
        ax.plot(CUTOFFS, neutral, color='#666666', linestyle='--', marker='x', linewidth=1.7,
                label='No appraisal (historical)')
        ax.axhline(baseline, color='#999999', linestyle=':', label='Empty skills (historical)')
        for condition, (color, marker, label) in STYLES.items():
            values = [mean(data['cells'][f'moe_gt_library_appraisal_{condition}_seed{seed}_after{n:04d}']) for n in CUTOFFS]
            curves[f'{condition}_seed{seed}'] = values
            ax.plot(CUTOFFS, values, color=color, marker=marker, linewidth=2, label=label)
        ax.set(title=f'Learning repetition {seed}', xticks=CUTOFFS, xlim=(35, 265),
               xlabel='Training cases')
        ax.grid(axis='y', alpha=.18)
    axes[0].set_ylabel('Diagnosis accuracy (%)')
    fig.suptitle('Fixed appraisal with gold-diagnosis feedback', fontsize=16, y=.98)
    fig.legend(*axes[0].get_legend_handles_labels(), loc='upper center',
               bbox_to_anchor=(.53, .91), ncol=3, frameon=False)
    fig.text(.08, .10, 'Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses and updates skills; only the appraisal sentence changes.')
    fig.text(.08, .055, 'Each point: two inference seeds on the same 400 patients. Failed sessions count as incorrect.')
    if not data['complete']:
        fig.text(.98, .015, 'Incomplete: missing checkpoints are not connected.', ha='right', fontsize=9)
    fig.savefig(paths[0], dpi=180, facecolor='white')
    fig.savefig(paths[1], facecolor='white', metadata={'Date': None})
    plt.close(fig)
    paths[2].write_text(json.dumps(dict(input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        complete=data['complete'], baseline_percent=baseline, training_cases=CUTOFFS,
        curves={k: [v if v == v else None for v in values] for k, values in curves.items()}), indent=2)+'\n')


if __name__ == '__main__':
    main()
