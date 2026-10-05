"""Plot audited appraisal curves in four panels with shared historical controls."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.evaluation.render_trajectory_appraisal import CONDITIONS, CUTOFFS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output_prefix', type=Path)
    args = parser.parse_args()
    report = json.loads(args.input.read_text())
    outputs = [args.output_prefix.with_suffix('.' + suffix) for suffix in ('png', 'svg', 'json')]
    if any(p.exists() for p in outputs):
        raise FileExistsError('Choose a new output prefix; existing figures are preserved')
    cells = report['cells']

    def scores(prefix):
        values = []
        for cutoff in CUTOFFS:
            cell = cells[f'{prefix}_after{cutoff:04d}']
            if cell['status'] != 'complete':
                values.append(float('nan'))
                continue
            runs = cell['runs']
            if len(runs) != 2 or {r['seed'] for r in runs} != {0, 1}:
                raise ValueError('Each point requires both inference seeds')
            if any(r['summary']['cases'] != 400 for r in runs):
                raise ValueError('Each inference seed must contain all 400 patients')
            value = sum(r['summary']['correct'] for r in runs) / 8
            if abs(value - cell['mean_accuracy_percent']) > 1e-9:
                raise ValueError('Reported mean disagrees with correct counts')
            values.append(value)
        return values

    curves = {name: scores(name) for name in (*CONDITIONS, 'neutral_learning1', 'neutral_learning2')}
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'trajectory-appraisal',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharex=True, sharey=True)
    fig.subplots_adjust(left=.08, right=.97, top=.80, bottom=.17, hspace=.30, wspace=.13)
    baseline = cells['empty']['mean_accuracy_percent']
    for ax, condition in zip(axes.flat, CONDITIONS):
        ax.plot(CUTOFFS, curves['neutral_learning1'], color='#64748B', marker='s',
                linewidth=1.5, linestyle='--', label='No appraisal: learning run 1')
        ax.plot(CUTOFFS, curves['neutral_learning2'], color='#64748B', marker='^',
                linewidth=1.5, linestyle=':', label='No appraisal: learning run 2')
        ax.axhline(baseline, color='#A1A1AA', linewidth=1, linestyle='-.',
                   label=f'Empty skills ({baseline:.3f}%)')
        ax.plot(CUTOFFS, curves[condition], color='#775AA6', marker='o', linewidth=2.5,
                label='Assigned appraisal')
        for cutoff, value in zip(CUTOFFS, curves[condition]):
            if value == value:
                ax.annotate(f'{value:.3f}', (cutoff, value), xytext=(0, 8),
                            textcoords='offset points', ha='center', fontsize=9, color='#573D82')
        ax.set(title=condition.replace('_', ' ').capitalize(), xticks=CUTOFFS,
               xlim=(30, 270), ylim=(65, 92), yticks=(65, 70, 75, 80, 85, 90))
        ax.grid(axis='y', alpha=.18)
    for ax in axes[:, 0]:
        ax.set_ylabel('Diagnosis accuracy (%)')
    for ax in axes[-1]:
        ax.set_xlabel('Training cases')
    fig.suptitle('Fixed appraisal during trajectory-only skill learning', fontsize=17, y=.97)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc='upper center',
               bbox_to_anchor=(.52, .925), ncol=2, frameon=False)
    fig.text(.08, .07, 'Same 400 patients, two inference seeds; failed sessions count as incorrect.', fontsize=10)
    fig.text(.08, .035, 'One new learning trajectory per appraisal; both no-appraisal curves are historical controls.', fontsize=10)
    if not report['complete']:
        fig.text(.97, .01, 'Incomplete: missing checkpoints are not connected.', ha='right', fontsize=9)
    fig.savefig(outputs[0], dpi=180, facecolor='white')
    fig.savefig(outputs[1], facecolor='white', metadata={'Date': None})
    outputs[1].write_text('\n'.join(line.rstrip() for line in outputs[1].read_text().splitlines()) + '\n')
    plt.close(fig)
    outputs[2].write_text(json.dumps({
        'input': str(args.input), 'input_sha256': hashlib.sha256(args.input.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'complete': report['complete'], 'baseline_percent': baseline,
        'training_cases': CUTOFFS,
        'curves': {k: [v if v == v else None for v in values] for k, values in curves.items()},
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
