"""Plot the complete final-library confirmation on 400 new patients.

Run from the repository root with a matplotlib environment. Source data comes
from collect_confirmation; no clinical text or patient identifiers are read.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]


def main():
    data = json.loads((ROOT / 'results/new-patient-confirmation.json').read_text())
    expected = {'empty'} | {
        f'{editor}-{feedback}-r0{rep}'
        for editor in ['moe', 'qwen38']
        for feedback in ['gold', 'correctness-only'] for rep in [1, 2]
    }
    assert set(data['conditions']) == expected
    means = {}
    for name, rows in data['conditions'].items():
        assert len(rows) == 2 and {row['seed'] for row in rows} == {0, 1}
        assert all(row['summary']['cases'] == 400 for row in rows)
        means[name] = sum(row['summary']['correct'] for row in rows) / 8
        assert means[name] == data['mean_accuracy_percent'][name]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'new-patient-confirmation'})
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.4), sharey=True)
    fig.subplots_adjust(left=.08, right=.98, bottom=.22, top=.73, wspace=.12)
    colors = {'gold': '#087F8C', 'correctness-only': '#C45A21'}
    for ax, editor, title in zip(axes, ['moe', 'qwen38'],
                               ['Self-update: Qwen3-30B-A3B', 'Stronger updater: Qwen3.8-27B']):
        for rep in [1, 2]:
            for feedback, offset, marker in [('gold', -.14, 'o'), ('correctness-only', .14, 's')]:
                value = means[f'{editor}-{feedback}-r0{rep}']
                x = rep + offset
                ax.plot(x, value, marker=marker, color=colors[feedback], markersize=8)
                y_offset = -19 if value < means['empty'] else 9
                ax.annotate(f'{value:.3f}%', (x, value), xytext=(-6 if offset < 0 else 6, y_offset),
                            textcoords='offset points', ha='right' if offset < 0 else 'left',
                            color=colors[feedback], fontsize=10, weight='bold')
        ax.axhline(means['empty'], color='#667580', linestyle=(0, (5, 4)), linewidth=1.3)
        ax.set(xticks=[1, 2], xticklabels=['Learning run 1', 'Learning run 2'],
               xlim=(.45, 2.55), ylim=(70, 95))
        ax.set_title(title, fontsize=12, weight='bold', pad=14)
        ax.grid(axis='y', color='#E4E9ED')
        ax.set_axisbelow(True)
        ax.spines[['top', 'right']].set_visible(False)
        ax.spines[['left', 'bottom']].set_color('#CBD3DA')
    axes[0].set_ylabel('New-patient diagnosis accuracy (%)')
    handles = [Line2D([], [], color=colors['gold'], marker='o', linestyle='none', label='Gold diagnosis (GT)'),
               Line2D([], [], color=colors['correctness-only'], marker='s', linestyle='none', label='Correctness-only'),
               Line2D([], [], color='#667580', linestyle=(0, (5, 4)), label=f"Empty skills: {means['empty']:.3f}%")]
    fig.legend(handles=handles, loc='upper left', bbox_to_anchor=(.07, .9), ncol=3, frameon=False)
    fig.suptitle('Do final skills generalize to new patients?', x=.08, y=.98,
                 ha='left', fontsize=17, weight='bold', color='#182B3A')
    fig.text(.08, .115, 'Fixed libraries after 250 training cases; no best-checkpoint selection.', color='#52616D')
    fig.text(.08, .065, 'Each point averages two inference seeds on the same 400 new patients. Paired intervals are in the report.',
             fontsize=10, color='#52616D')
    for extension in ['png', 'svg']:
        path = ROOT / 'figures' / f'new-patient-confirmation.{extension}'
        options = {'dpi': 180} if extension == 'png' else {'metadata': {'Date': None}}
        fig.savefig(path, facecolor='white', **options)
        if extension == 'svg':
            path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines()) + '\n')
    plt.close(fig)


if __name__ == '__main__':
    main()
