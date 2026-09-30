"""Render the complete audited appendix-capacity comparison without selecting winners."""
import argparse
import hashlib
import json
from pathlib import Path

CONDITIONS = ('intact', 'restore-13', 'swap-12')
COHORTS = ('original400', 'separate400')
LABELS = {'intact': 'Original\n12 skills', 'restore-13': 'Add appendix\n13 skills',
          'swap-12': 'Swap guides\n12 skills'}
PAIRS = (('intact', 'restore-13'), ('intact', 'swap-12'), ('restore-13', 'swap-12'))


def validate_report(data, plan_path):
    if data['plan_sha256'] != hashlib.sha256(plan_path.read_bytes()).hexdigest():
        raise ValueError('Report does not match the frozen plan')
    expected = {c + '_' + k for c in COHORTS for k in CONDITIONS}
    if set(data['conditions']) != expected:
        raise ValueError('Require all six condition/cohort groups')
    for key, records in data['conditions'].items():
        if len(records) != 2 or {r['seed'] for r in records} != {0, 1}:
            raise ValueError('Require both inference seeds')
        for record in records:
            s = record['summary']
            if s['cases'] != 400 or not 0 <= s['correct'] <= 400:
                raise ValueError('Require 400 cases in every evaluation')
            if sum(x['correct'] for x in s['classes'].values()) != s['correct']:
                raise ValueError('Disease counts do not sum to overall correct count')
        mean = sum(r['summary']['correct'] for r in records) / 8
        if abs(mean - data['mean_accuracy_percent'][key]) > 1e-8:
            raise ValueError('Mean accuracy differs from underlying counts')
    for c in COHORTS:
        for reference, candidate in PAIRS:
            value = data['contrasts'][f'{c}_{candidate}_minus_{reference}']
            delta = data['mean_accuracy_percent'][f'{c}_{candidate}'] - data['mean_accuracy_percent'][f'{c}_{reference}']
            if abs(delta - value['mean_accuracy_delta_pp']) > 1e-8:
                raise ValueError('Contrast differs from group means')
            if value['patients'] != 400 or value['sessions_per_condition'] != 800:
                raise ValueError('Incorrect paired comparison denominator')


def render(data, prefix):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'svg.fonttype': 'none', 'svg.hashsalt': 'appendix-capacity',
                         'axes.spines.top': False, 'axes.spines.right': False})
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.5), gridspec_kw={'width_ratios': [1, 1.2]})
    fig.subplots_adjust(left=.08, right=.95, bottom=.19, top=.83, wspace=.75, hspace=.65)
    colors = ['#929FA8', '#775AA6', '#48667C']
    for row, cohort in enumerate(COHORTS):
        a, b = axes[row]
        values = [data['mean_accuracy_percent'][cohort + '_' + k] for k in CONDITIONS]
        a.bar(range(3), values, color=colors)
        for i, value in enumerate(values):
            a.text(i, value + 1.5, f'{value:.3f}%', ha='center', weight='bold')
        a.set(xticks=range(3), xticklabels=[LABELS[k] for k in CONDITIONS], ylim=(0, 105),
              ylabel='Diagnosis accuracy (%)', title=('Original 400 patients' if row == 0 else 'Separate 400 patients'))
        for i, (reference, candidate) in enumerate(PAIRS):
            contrast = data['contrasts'][f'{cohort}_{candidate}_minus_{reference}']
            value = contrast['mean_accuracy_delta_pp']
            lo, hi = contrast['patient_bootstrap_95_percentile_pp']
            b.hlines(2-i, lo, hi, color='#48667C', linewidth=2)
            b.plot(value, 2-i, 'o', color='#48667C')
            b.annotate(f'{value:+.3f} [{lo:+.3f}, {hi:+.3f}]', (value, 2-i),
                       xytext=(0, 10), textcoords='offset points', ha='center', fontsize=9)
        b.axvline(0, linestyle='--', color='#929FA8')
        b.set(yticks=[2,1,0], yticklabels=['Add − original', 'Swap − original', 'Swap − add'],
              ylim=(-.5, 2.6), xlabel='Accuracy change (percentage points)', title='Paired differences and 95% intervals')
        b.margins(x=.3)
    fig.text(.08,.955,'Does restoring appendix guidance require a 13th skill?',fontsize=18,weight='bold')
    fig.text(.08,.895,'Same final library; only the declared addition or replacement changes. Fresh controls in every condition.',fontsize=10)
    fig.text(.08,.115,'Add: restore the appendix guide. Swap: restore it and remove the perforation/abscess guide.',fontsize=10)
    fig.text(.08,.065,'Both cohorts use 16K diagnosis context. Two inference seeds per condition; unfinished answers count as incorrect.',fontsize=10)
    fig.text(.08,.025,'Intervals resample patients with both seeds together. An interval spanning zero does not establish equivalence.',fontsize=10)
    fig.savefig(prefix.with_suffix('.png'),dpi=180,facecolor='white')
    svg=prefix.with_suffix('.svg');fig.savefig(svg,facecolor='white',metadata={'Date':None})
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    plt.close(fig)


def tables(data):
    lines=['# Appendix restoration within the original skill capacity','',
           'All 12 evaluations are included below. These fresh controls do not replace historical learning curves.','',
           '| Cohort / 16K diagnosis | Condition | Seed 0 | Seed 1 | Mean | Unfinished / 800 |',
           '| --- | --- | ---: | ---: | ---: | ---: |']
    for c in COHORTS:
        for k in CONDITIONS:
            rows=sorted(data['conditions'][f'{c}_{k}'],key=lambda x:x['seed'])
            s=[r['summary'] for r in rows]
            lines.append(f'| {c} | {k} | {s[0]["accuracy_percent"]:.3f}% | {s[1]["accuracy_percent"]:.3f}% | '
                         f'{data["mean_accuracy_percent"][f"{c}_{k}"]:.3f}% | {sum(r["failed"] for r in s)} |')
    lines+=['','| Cohort | Contrast | Change (pp) | Paired 95% interval (pp) |','| --- | --- | ---: | --- |']
    for c in COHORTS:
        for ref,candidate in PAIRS:
            v=data['contrasts'][f'{c}_{candidate}_minus_{ref}'];lo,hi=v['patient_bootstrap_95_percentile_pp']
            lines.append(f'| {c} | {candidate} − {ref} | {v["mean_accuracy_delta_pp"]:+.3f} | {lo:+.3f} to {hi:+.3f} |')
    lines+=['','| Cohort / condition | Appendicitis / 356 | Cholecystitis / 162 | Diverticulitis / 92 | Pancreatitis / 190 |',
            '| --- | ---: | ---: | ---: | ---: |']
    for c in COHORTS:
        for k in CONDITIONS:
            rows=data['conditions'][f'{c}_{k}']
            values=[sum(r['summary']['classes'][d]['correct'] for r in rows) for d in ('appendicitis','cholecystitis','diverticulitis','pancreatitis')]
            lines.append(f'| {c} / {k} | '+' | '.join(map(str,values))+' |')
    return '\n'.join(lines)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report',type=Path)
    parser.add_argument('--plan',type=Path,default=Path('results/appendix-capacity-plan.json'))
    parser.add_argument('--output-prefix',type=Path,required=True)
    args=parser.parse_args();data=json.loads(args.report.read_text())
    validate_report(data,args.plan)
    args.output_prefix.parent.mkdir(parents=True,exist_ok=True)
    render(data,args.output_prefix)
    args.output_prefix.with_suffix('.md').write_text(tables(data))


if __name__=='__main__':
    main()
