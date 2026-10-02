"""Plot audited accuracy and unfinished sessions for the fixed deletion probe."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.experiments.prepare_tool_interface_probe import CONDITIONS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output-prefix', type=Path,
                        default=Path('figures/tool-interface-probe'))
    args = parser.parse_args()
    data = json.loads(args.source.read_text())
    accuracy, unfinished, seeds = [], [], []
    for name in CONDITIONS:
        evaluations = data['conditions'][name]['evaluations']
        if len(evaluations) != 2 or any(r['summary']['cases'] != 400 for r in evaluations):
            raise ValueError('Expected two complete 400-patient evaluations per condition')
        values = [100 * r['summary']['accuracy'] for r in evaluations]
        seeds.append(values)
        accuracy.append(sum(values) / 2)
        unfinished.append(sum(sum(n for status, n in r['summary']['statuses'].items()
                                  if status != 'completed') for r in evaluations))

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'tool-interface-probe',
                         'axes.spines.top': False, 'axes.spines.right': False})
    labels = ['Intact\nlibrary', 'Remove\ntool protocol',
              'Remove\nloading rule', 'Remove\nboth']
    colors = ['#64748B', '#8297AC', '#8297AC', '#087F8C']
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    fig.subplots_adjust(left=.075, right=.975, bottom=.25, top=.77, wspace=.3)
    fig.text(.075, .94, 'Do two tool-use rules disrupt diagnosis?', size=20, weight='bold')
    fig.text(.075, .865, 'Same frozen library and diagnosis budget; delete only the named documents.', size=11)
    for ax, values, title, ylabel, upper in [
            (axes[0], accuracy, 'Diagnosis accuracy', 'Correct answers (%)', 100),
            (axes[1], unfinished, 'Unfinished sessions', 'Count across 800 attempts',
             (max(unfinished) // 50 + 1) * 50 + 25)]:
        ax.bar(range(4), values, color=colors, width=.63)
        for x, value in enumerate(values):
            label = f'{value:.3f}%' if ax is axes[0] else str(value)
            top = max(seeds[x]) if ax is axes[0] else value
            ax.text(x, top + upper * .025, label, ha='center', weight='bold', size=11)
        ax.set(xticks=range(4), xticklabels=labels, ylabel=ylabel,
               ylim=(0, upper), title=title)
        ax.set_axisbelow(True)
        ax.grid(axis='y', alpha=.2)
    for x, values in enumerate(seeds):
        axes[0].scatter([x - .09, x + .09], values, color='white', edgecolors='#334155',
                        s=23, zorder=3)
    fig.text(.075, .12, 'Bars: two-seed mean accuracy. Dots: individual inference seeds. Failures count as incorrect.', size=10)
    fig.text(.075, .065, 'Each condition uses the same 400 patients twice; these are not 800 independent patients.', size=10)
    fig.text(.075, .015, 'Post-hoc document deletion also reduces available text and skill count; other learned rules remain unchanged.', size=10)
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_prefix.with_suffix('.png'), dpi=180, facecolor='white')
    svg = args.output_prefix.with_suffix('.svg')
    fig.savefig(svg, facecolor='white', metadata={'Date': None})
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    plt.close(fig)
    args.output_prefix.with_suffix('.json').write_text(json.dumps({
        'source': str(args.source),
        'source_sha256': hashlib.sha256(args.source.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'conditions': list(CONDITIONS), 'mean_accuracy_percent': accuracy,
        'seed_accuracy_percent': seeds, 'unfinished_across_two_seeds': unfinished,
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
