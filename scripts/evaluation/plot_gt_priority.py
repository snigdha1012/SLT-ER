"""Plot the three fresh GT priority-rule conditions from the audited report."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--output-prefix', type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.report.read_text())
    conditions = ['intact', 'delete-priority', 'delete-document']
    cohorts = ['original400', 'separate400']
    for cohort in cohorts:
        for condition in conditions:
            rows = data['conditions'][cohort + '_' + condition]
            if [r['seed'] for r in rows] != [0, 1] or any(r['summary']['cases'] != 400 for r in rows):
                raise ValueError('Plot requires complete audited 400-case seed pairs')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.3))
    colors = ['#929FA8', '#775AA6', '#48667C']
    labels = ['Intact', 'Remove explicit\npriority passages', 'Remove whole\ndocument']
    for row, cohort in enumerate(cohorts):
        summaries = [data['conditions'][cohort + '_' + c] for c in conditions]
        values = [[sum(r['summary']['correct'] for r in runs) / 8 for runs in summaries]]
        for disease in ['cholecystitis', 'pancreatitis']:
            values.append([sum(r['summary']['classes'][disease]['correct'] for r in runs) for runs in summaries])
        for col, (title, numbers, limit) in enumerate(zip(
            ['Overall accuracy (%)', 'Correct cholecystitis / 162', 'Correct pancreatitis / 190'],
            values, [100, 175, 205])):
            ax = axes[row, col]
            ax.bar(range(3), numbers, color=colors, width=.65, zorder=3)
            for x, value in enumerate(numbers):
                ax.text(x, value + limit * .018, f'{value:.3f}' if col == 0 else str(value),
                        ha='center', va='bottom', weight='bold', fontsize=12)
            ax.set_ylim(0, limit)
            ax.set_xticks(range(3), labels)
            ax.tick_params(axis='x', length=0)
            ax.grid(axis='y', alpha=.2, zorder=0)
            ax.set_title(title, pad=10)
            if col == 0:
                ax.set_ylabel('Original 400 patients\n16K diagnosis context' if row == 0
                              else 'Separate 400 patients\n32K diagnosis context', labelpad=12)
    fig.suptitle('GT skill: explicit priority versus the whole document', fontsize=17, y=.98)
    fig.text(.5, .015, 'Fresh controls · two inference seeds per condition · failures included · cohorts previously used\n'
             'Bars are observed means/counts; paired intervals and limitations are in the report.',
             ha='center', fontsize=10)
    fig.tight_layout(rect=(0, .07, 1, .95), h_pad=3)
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ['png', 'svg']:
        output = Path(str(args.output_prefix) + '.' + suffix)
        fig.savefig(output, dpi=180, bbox_inches='tight')
        if suffix == 'svg':
            output.write_text('\n'.join(line.rstrip() for line in output.read_text().splitlines()) + '\n')
    plt.close(fig)


if __name__ == '__main__':
    main()
