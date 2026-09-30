"""Compare skill updaters without evaluator feedback using published curve data."""
import hashlib
import json
from pathlib import Path


def main():
    source = Path('figures/feedback-updaters-original400.json')
    data = json.loads(source.read_text())
    rows = [r for r in data['series'] if r['feedback'] == 'trajectory']
    assert len(rows) == 4
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'updater-without-feedback',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.7), sharey=True)
    fig.subplots_adjust(left=.075, right=.96, top=.65, bottom=.23, wspace=.15)
    styles = [('self', '#64748B', 'Qwen3-30B-A3B-Instruct-2507-FP8 (self-update)'),
              ('qwen', '#775AA6', 'Qwen3.8-27B-FP8 (stronger updater)')]
    for repetition, ax in enumerate(axes, 1):
        for updater, color, label in styles:
            row = next(r for r in rows if r['repetition'] == repetition and r['updater'] == updater)
            x = [p['training_cases'] for p in row['points']]
            y = [p['accuracy_percent'] for p in row['points']]
            ax.plot(x, y, color=color, label=label, marker='o', linewidth=2.4)
            ax.annotate(f'{y[-1]:.3f}%', (x[-1], y[-1]), xytext=(-2, -20 if updater == 'self' and repetition == 2 else 10),
                        textcoords='offset points', ha='right', color=color, weight='bold')
        ax.axhline(data['baseline_percent'], color='#94A3B8', linestyle='--', linewidth=1,
                   label=f'Empty skills: {data["baseline_percent"]:.3f}%')
        ax.set(title=f'Learning run {repetition}', ylim=(0, 100), xlim=(35, 270),
               xticks=[50, 100, 150, 250], yticks=range(0, 101, 20), xlabel='Training cases')
        ax.grid(axis='y', alpha=.2)
    axes[0].set_ylabel('Diagnosis accuracy (%)')
    fig.text(.075, .94, 'Without feedback, the updater makes a large difference', fontsize=18, weight='bold')
    fig.text(.075, .875, 'Neither updater receives correctness or gold diagnoses. Both still reflect and revise skills.', fontsize=11)
    fig.legend(*axes[0].get_legend_handles_labels(), loc='upper left', bbox_to_anchor=(.068, .85),
               frameon=False, fontsize=10, ncol=1)
    fig.text(.075, .125, 'Diagnosis always uses Qwen3-30B-A3B-Instruct-2507-FP8: only the skill-update model changes.', fontsize=10)
    fig.text(.075, .077, 'Same original 400 patients × two inference seeds; 16K diagnosis / 64K reflection. Failures count as incorrect.', fontsize=10)
    fig.text(.075, .029, 'Qwen3.8 run 2 retains identical skills at 100 and 150 cases; their scores come from fresh evaluations.', fontsize=10)
    prefix = Path('figures/updater-without-feedback')
    fig.savefig(prefix.with_suffix('.png'), dpi=180, facecolor='white')
    svg = prefix.with_suffix('.svg')
    fig.savefig(svg, facecolor='white', metadata={'Date': None})
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    plt.close(fig)
    prefix.with_suffix('.json').write_text(json.dumps({
        'source': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'series': rows, 'baseline_percent': data['baseline_percent']
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
