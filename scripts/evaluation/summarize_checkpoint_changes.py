"""Summarize every adjacent checkpoint from published evidence; no model calls."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main():
    source = ROOT / 'results/skill-mechanisms-data.json'
    data = json.loads(source.read_text())
    checkpoints = json.loads((ROOT / 'results/skills/checkpoints.json').read_text())
    output = []
    for key, run in data['runs'].items():
        repetition, condition = key.split('-')
        number = int(repetition[1:])
        slug = 'gold' if condition == 'GT' else 'correctness-only'
        experiment = f'self-update-{slug}' + ('-r02' if number == 2 else '')
        libraries = {r['training_cases']: r for r in checkpoints if r['experiment'] == experiment}
        for before, after in [(50, 100), (100, 150), (150, 250)]:
            summaries = {
                n: [run['evaluations'][f'{n}-{seed}']['summary'] for seed in [0, 1]]
                for n in [before, after]
            }
            assert all(r['cases'] == 400 for rows in summaries.values() for r in rows)
            totals = {n: {k: sum(r[k] for r in rows) for k in ['correct', 'completed_wrong', 'failed']}
                      for n, rows in summaries.items()}
            transitions = run['transitions'][f'{before}-{after}']
            assert sum(transitions.values()) == 800
            for state, metric in [('correct', 'correct'), ('wrong', 'completed_wrong'), ('failed', 'failed')]:
                assert sum(v for k, v in transitions.items() if k.split('->')[0] == state) == totals[before][metric]
                assert sum(v for k, v in transitions.items() if k.split('->')[1] == state) == totals[after][metric]
            class_changes = {
                disease: sum(r['class_correct'][disease] for r in summaries[after])
                         - sum(r['class_correct'][disease] for r in summaries[before])
                for disease in ['appendicitis', 'cholecystitis', 'diverticulitis', 'pancreatitis']
            }
            delta = totals[after]['correct'] - totals[before]['correct']
            assert sum(class_changes.values()) == delta
            files = {}
            for n in [before, after]:
                folder = ROOT / 'results/skills' / libraries[n]['snapshot']
                manifest = json.loads((folder / 'manifest.json').read_text())
                assert manifest['tree_sha256'] == libraries[n]['tree_sha256']
                for filename, digest in manifest['files'].items():
                    assert hashlib.sha256((folder / 'skills' / filename).read_bytes()).hexdigest() == digest
                files[n] = manifest['files']
            old, new = files[before], files[after]
            output.append({
                'learning_run': number, 'feedback': slug, 'before_cases': before, 'after_cases': after,
                'before_snapshot': libraries[before]['snapshot'], 'after_snapshot': libraries[after]['snapshot'],
                'totals': totals, 'change_percentage_points': delta / 8,
                'per_seed_correct': {n: [r['correct'] for r in summaries[n]] for n in [before, after]},
                'paired_transitions': transitions, 'class_correct_changes': class_changes,
                'skills_added': sorted(new.keys() - old.keys()),
                'skills_removed': sorted(old.keys() - new.keys()),
                'skills_edited': sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
                'mean_input_tokens': {n: sum(r['mean_input_tokens'] for r in rows) / 2 for n, rows in summaries.items()},
            })
    assert len(output) == 12
    report = {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'scope': 'All 12 adjacent intervals; 800 paired sessions on 400 repeated patients per interval. No new evaluations or individual-rule causal estimates.',
              'intervals': output}
    (ROOT / 'results/checkpoint-changes.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
