"""Read audited compressed cases and summarize the predeclared context factorial.

Run as: python -m scripts.evaluation.collect_context_factorial --help
No extraction, case text, patient IDs, or changes to recorded runs are required.
"""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import io
import json
from pathlib import Path
import statistics
import tarfile

from scripts.evaluation.analyze_skill_mechanisms import case_metrics, summarize
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.agent.settings import render_prompt


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class TextMember:
    def __init__(self, data):
        self.data = data

    def read_text(self):
        return self.data.decode('utf-8')

    def open(self):
        return io.StringIO(self.read_text())


class ArchivedCase:
    def __init__(self, members):
        self.members = members

    def __truediv__(self, name):
        return TextMember(self.members[name])


def archived_metrics(path, expected):
    members = {}
    with tarfile.open(path, 'r:gz') as archive:
        for name in ('prediction.json', 'events.jsonl'):
            member = archive.getmember('./' + name)
            require(member.isfile(), 'Metrics require regular archived files')
            with archive.extractfile(member) as stream:
                data = stream.read()
            require(hashlib.sha256(data).hexdigest() == expected[name], f'Audited bytes changed: {name}')
            members[name] = data
    return case_metrics(ArchivedCase(members))


def outcome(row):
    require(not row['correct'] or row['status'] == 'completed', 'Failed sessions cannot be correct')
    return 'correct' if row['correct'] else ('wrong' if row['status'] == 'completed' else 'failed')


def condition_summary(rows):
    result = summarize(rows)
    result.update(
        accuracy_percent=100 * result['correct'] / len(rows),
        completed_wrong=sum(outcome(row) == 'wrong' for row in rows),
        mean_output_tokens=statistics.mean(row['output_tokens'] for row in rows),
        mean_case_seconds=statistics.mean(row['elapsed_seconds'] for row in rows),
        failure_reasons=dict(Counter(str(row['error_type'] or row['finish_reason'] or 'unknown')
                                     for row in rows if outcome(row) == 'failed')),
        classes={}, confusion={},
    )
    for label in sorted({row['label'] for row in rows}):
        subset = [row for row in rows if row['label'] == label]
        hits = sum(row['correct'] for row in subset)
        result['classes'][label] = {'cases': len(subset), 'correct': hits,
                                    'accuracy_percent': 100 * hits / len(subset)}
        result['confusion'][label] = dict(Counter(
            'failed' if outcome(row) == 'failed' else (row['prediction'] or 'unmatched')
            for row in subset))
    return result


def paired_contrast(before, after):
    require(len(before) == len(after) and len(before) > 0, 'Paired runs need the same nonempty denominator')
    require([(r['position'], r['label']) for r in before] == [(r['position'], r['label']) for r in after],
            'Paired case order or labels differ')
    transitions = Counter(f'{outcome(a)}->{outcome(b)}' for a, b in zip(before, after))
    by_class = {}
    for label in sorted({r['label'] for r in before}):
        pairs = [(a, b) for a, b in zip(before, after) if a['label'] == label]
        net = sum(int(b['correct']) - int(a['correct']) for a, b in pairs)
        by_class[label] = {'cases': len(pairs), 'net_correct': net, 'accuracy_delta_pp': 100 * net / len(pairs)}
    return {'cases': len(before),
            'accuracy_delta_pp': 100 * (sum(r['correct'] for r in after) - sum(r['correct'] for r in before)) / len(before),
            'failed_count_delta': sum(outcome(r) == 'failed' for r in after) - sum(outcome(r) == 'failed' for r in before),
            'outcome_transitions': dict(sorted(transitions.items())), 'classes': by_class}


def read_audited_run(root):
    manifest, raw, audit = (read(root / name) for name in ('manifest.json', 'summary.json', 'audit.json'))
    verification = read(root / 'archive-verification.json')
    require(len(manifest['cases']) == raw['cases'] == audit['verified_cases'] == audit['unique_sessions'] == 400,
            'Each run must contain 400 audited sessions')
    require(audit['patient_overlap'] == audit['skill_changes'] == raw['skill_changes'] == 0, 'Patient or frozen-library audit failed')
    require(raw['manifest_sha256'] == audit['manifest_sha256'] == digest(root / 'manifest.json'), 'Manifest mismatch')
    require(verification['audit_sha256'] == digest(root / 'audit.json') and verification['verified_cases'] == 400,
            'Durable verification belongs to a different or incomplete audit')
    index = read(root / 'archive-index.json')
    require(set(index) == {f'cases/{i:04d}' for i in range(400)}, 'Archive coverage is not exactly the 400 cases')
    rows = []
    for position in range(400):
        relative = f'cases/{position:04d}'
        record = index[relative]
        path = root / record['archive']
        require(path.resolve().is_relative_to(root.resolve()), 'Archive leaves the run root')
        require(digest(path) == record['sha256'], f'Archive changed: {relative}')
        expected = {name: audit['artifact_sha256'][relative + '/' + name]
                    for name in ('prediction.json', 'events.jsonl')}
        row = archived_metrics(path, expected)
        require(row['position'] == position and row['label'] == manifest['cases'][position]['pathology'], 'Case index mismatch')
        rows.append(row)
    summary = condition_summary(rows)
    require(summary['correct'] == raw['correct'], 'Summary score mismatch')
    timing = read(root / 'timing.json')
    require(timing['status'] == 'completed' and timing['summary_sha256'] == digest(root / 'summary.json'), 'Timing mismatch')
    return {'manifest': manifest, 'rows': rows, 'summary': summary, 'timing': timing,
            'manifest_sha256': digest(root / 'manifest.json'), 'audit_sha256': digest(root / 'audit.json'),
            'archive_index_sha256': digest(root / 'archive-index.json')}


def declared_layout(seed, amendment=None):
    """Allow only explicitly recorded GPU/port reassignment, never budget edits."""
    if amendment is None:
        return {'gpu_ids': '2', 'port': '8002'}
    layouts = amendment.get('seed_layouts', {})
    require(set(layouts) == {'0', '1', '2'}, 'Deployment amendment must cover all three seeds')
    for layout in layouts.values():
        require(set(layout) == {'gpu_ids', 'port'}, 'Only GPU and port may vary by deployment amendment')
        require(isinstance(layout['gpu_ids'], str) and layout['gpu_ids'].isdigit(), 'Expected one physical GPU')
        require(isinstance(layout['port'], str) and layout['port'].isdigit()
                and 1 <= int(layout['port']) <= 65535, 'Invalid recorded port')
    return layouts[str(seed)]


def collect(root, snapshots, deployment_amendment=None):
    output = {'schema_version': 1, 'scope': 'Predeclared four-condition mechanism follow-up on reused holdout patients; not independent generalization.',
              'conditions': [], 'contrasts': [], 'notes': [
                  'All failed and incomplete sessions stay in the 400-case denominator.',
                  'The same 400 patients recur across conditions and inference seeds.',
                  'Reported tokens are summed over calls, not maximum context length.',
                  'No confidence interval over independent learning trajectories is implied.']}
    repo = Path(__file__).resolve().parents[2]
    configurations = {context: (repo / 'configs' / filename) for context, filename in
                      [(16384, 'learning.toml'), (32768, 'diagnosis-32k-probe.toml')]}
    reference = None
    for seed, order in enumerate(('ABCD', 'BCDA', 'CDAB')):
        cells = {}
        for offset, condition in enumerate(order):
            alias = f'u{4 * seed + offset:02d}'
            run = read_audited_run(root / alias)
            manifest = run['manifest']
            require(manifest['partition'] == 'holdout' and manifest['feedback'] == 'none', 'Wrong run type')
            require(manifest['serving']['engine_seed'] == seed, 'Engine seed mismatch')
            context = 16384 if condition in 'AC' else 32768
            config_path = configurations[context]
            config = load_config(config_path)
            require(manifest['settings'] == asdict(config.agent), 'Declared agent settings changed')
            require(manifest['config_sha256'] == digest(config_path), 'Configuration bytes changed')
            require(manifest['model_revision'] == config.model_revision, 'Pinned model revision changed')
            prompt = render_prompt(config.prompt_template, config.agent)
            require(manifest['prompt_sha256'] == hashlib.sha256(prompt.encode()).hexdigest(), 'Declared prompt changed')
            require(manifest['workers_per_endpoint'] == 4, 'Declared concurrency changed')
            require(manifest['skill_manifest'] == snapshots['intact' if condition in 'AB' else 'deleted'], 'Wrong frozen library')
            server = manifest['serving']['servers'][0]
            argv = server['argv']
            layout = declared_layout(seed, deployment_amendment)
            require(len(manifest['serving']['servers']) == 1 and server['gpu_ids'] == layout['gpu_ids'],
                    'Unexpected server layout')
            require('--port' in argv and argv[argv.index('--port') + 1] == layout['port'],
                    'Server port differs from the recorded deployment')
            expected_args = {'--max-model-len': '32768', '--max-num-seqs': '4', '--tensor-parallel-size': '1',
                             '--seed': str(seed), '--revision': config.model_revision, '--served-model-name': config.agent.model,
                             '--gpu-memory-utilization': '0.92', '--tool-call-parser': 'hermes'}
            require(all(flag in argv and argv[argv.index(flag) + 1] == value for flag, value in expected_args.items()),
                    'Declared serving settings changed')
            require(json.loads(argv[argv.index('--default-chat-template-kwargs') + 1]) == {'enable_thinking': False},
                    'Diagnosis thinking setting changed')
            settings = {k: v for k, v in manifest['settings'].items() if k != 'context_window'}
            stable = {k: manifest[k] for k in ('cases', 'split_sha256', 'archive_sha256', 'source_sha256', 'packages', 'model_revision', 'prompt_sha256', 'workers_per_endpoint')}
            stable['settings_except_context'] = settings
            normalized_argv = list(argv)
            normalized_argv[normalized_argv.index('--seed') + 1] = '<seed>'
            normalized_argv[normalized_argv.index('--port') + 1] = '<declared-port>'
            stable['server_argv_except_seed_port'] = normalized_argv
            stable['serving_packages'] = manifest['serving']['packages']
            require(manifest['serving']['generation_defaults'] == {
                'temperature': 1.0, 'top_p': 0.95, 'top_k': 20, 'enable_thinking': False, 'reasoning_effort': None},
                'Recorded generation defaults changed')
            if reference is None:
                reference = stable
            require(stable == reference, 'A condition changed more than the declared intervention')
            cells[condition] = run
            output['conditions'].append({'seed': seed, 'condition': condition, 'alias': alias,
                'agent_context': context, 'summary': run['summary'], 'timing': run['timing'],
                'library_sha256': manifest['skill_manifest']['tree_sha256'],
                'manifest_sha256': run['manifest_sha256'], 'audit_sha256': run['audit_sha256'],
                'archive_index_sha256': run['archive_index_sha256'], 'source_commit': manifest['source_commit'],
                'workers_per_endpoint': manifest['workers_per_endpoint'],
                'gpu_ids': server['gpu_ids'], 'port': layout['port'],
                'driver': manifest['serving']['driver'],
                'serving_packages': manifest['serving']['packages']})
        # Server argv (including engine seed) must match within each seed.
        require(all(cells[c]['manifest']['serving']['servers'][0]['argv'] == cells['A']['manifest']['serving']['servers'][0]['argv']
                    for c in 'BCD'), 'Within-seed server settings differ')
        contrasts = {}
        for name, before, after in [('context_intact', 'A', 'B'), ('context_deleted', 'C', 'D'),
                                     ('deletion_16k', 'A', 'C'), ('deletion_32k', 'B', 'D')]:
            contrasts[name] = paired_contrast(cells[before]['rows'], cells[after]['rows'])
        output['contrasts'].append({'seed': seed, **contrasts,
            'interaction_delta_pp': contrasts['context_deleted']['accuracy_delta_pp'] - contrasts['context_intact']['accuracy_delta_pp']})
    output['deployment_amendment'] = deployment_amendment
    output['condition_mean_accuracy_percent'] = {condition: statistics.mean(
        row['summary']['accuracy_percent'] for row in output['conditions'] if row['condition'] == condition) for condition in 'ABCD'}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--durable-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--deployment-amendment', type=Path, help='Recorded per-seed GPU/port reassignment')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    snapshots = {'intact': read(repo / 'results/skills/self-update-correctness-only-r02/v91/manifest.json'),
                 'deleted': read(repo / 'results/skills/mechanism-probes/without-procedural-trio/manifest.json')}
    amendment = read(args.deployment_amendment) if args.deployment_amendment else None
    result = collect(args.durable_root, snapshots, amendment)
    if args.deployment_amendment:
        result['deployment_amendment_sha256'] = digest(args.deployment_amendment)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
