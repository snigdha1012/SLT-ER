"""Collect the audited 2x2 tool-interface probe from expanded case records."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.experiments.prepare_tool_interface_probe import CONDITIONS, SOURCE_HASH
from scripts.evaluation.collect_confirmation import paired_seeds, percentile
from scripts.evaluation.collect_publication_comparison import evaluation


def read(path):
    return json.loads(path.read_text())


def audited_bytes(root, audit, relative):
    raw = (root / relative).read_bytes()
    if hashlib.sha256(raw).hexdigest() != audit['artifact_sha256'].get(relative):
        raise ValueError(f'Artifact changed: {relative}')
    return raw


def event_metrics(events, skill_names):
    """Deduplicate transport events by call ID; count successful skill loads."""
    calls, results = {}, {}
    for event in events:
        data = event.get('data', {})
        if event['type'] == 'tool/call':
            key = data['callId']
            value = {'name': data['name'], 'arguments': data.get('arguments', {})}
            if key in calls and calls[key] != value:
                raise ValueError('Conflicting tool call IDs')
            calls[key] = value
        elif event['type'] == 'tool/result':
            key = data.get('message', {}).get('source', {}).get('callId')
            if key is not None:
                value = {'message': data.get('message'), 'error': data.get('error')}
                if key in results and results[key] != value:
                    raise ValueError('Conflicting tool result IDs')
                results[key] = value
    unknown = 0
    loaded = Counter()
    for key, result in results.items():
        if key not in calls:
            raise ValueError('Tool result without matching call')
        if (result.get('error') or {}).get('code') == 'UNKNOWN_TOOL':
            unknown += 1
        call = calls[key]
        content = result.get('message', {}).get('content', [])
        if call['name'] == 'skill' and '<skill_content ' in json.dumps(content):
            args = call['arguments']
            args = json.loads(args) if isinstance(args, str) else args
            loaded[args['name']] += 1
    return {'tool_calls': len(calls), 'unknown_tool_results': unknown,
            'calls_to_skill_names': sum(c['name'] in skill_names for c in calls.values()),
            'successful_skill_loads': sum(loaded.values()),
            'repeated_skill_loads': sum(max(0, n - 1) for n in loaded.values()),
            'candidate_loads': {name: loaded[name] for name in CONDITIONS['remove-both']}}


def interaction(groups, repetitions=5000):
    reference = [(r['position'], r['label']) for r in groups['intact'][0]]
    by_class = defaultdict(list)
    weights = {'intact': 1, 'remove-tool-protocol': -1,
               'remove-loading-rule': -1, 'remove-both': 1}
    for condition in weights:
        for seed in (0, 1):
            if [(r['position'], r['label']) for r in groups[condition][seed]] != reference:
                raise ValueError('Interaction patient alignment differs')
    for i, (_, label) in enumerate(reference):
        value = sum(weight * int(groups[name][seed][i]['correct'])
                    for name, weight in weights.items() for seed in (0, 1)) / 2
        by_class[label].append(value)
    rng = random.Random(20261002)
    samples = [100 * sum(sum(rng.choices(v, k=len(v))) for _, v in sorted(by_class.items()))
               / len(reference) for _ in range(repetitions)]
    return {'definition': 'both - remove-tool - remove-loading + intact',
            'interaction_pp': 100 * sum(map(sum, by_class.values())) / len(reference),
            'patient_bootstrap_95_percentile_pp': [percentile(samples, .025), percentile(samples, .975)],
            'bootstrap_repetitions': repetitions, 'bootstrap_seed': 20261002}


def collect(runs, libraries, repo):
    original = verify_snapshot(libraries / 'intact')
    if original['tree_sha256'] != SOURCE_HASH:
        raise ValueError('Wrong source library')
    config = load_config(repo / 'configs/learning.toml')
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    expected_cases = read(split_path)['holdout']
    expected_prompt = hashlib.sha256(render_prompt(config.prompt_template, config.agent).encode()).hexdigest()
    output = {'conditions': {}, 'contrasts': {}, 'interpretation':
              'Post-hoc frozen-library probe on reused patients; intervals do not measure learning-run variability.'}
    groups, reference = {}, None
    skill_names = {name.split('/')[0] for name in original['files']}
    for condition, removed in CONDITIONS.items():
        library = verify_snapshot(libraries / condition)
        expected = {f: h for f, h in original['files'].items() if f.split('/')[0] not in removed}
        if library['files'] != expected:
            raise ValueError('Intervention changed retained files or wrong membership')
        groups[condition], results = {}, []
        for seed in (0, 1):
            root = runs / f'tool_interface_{condition.replace("-", "_")}_seed{seed}'
            manifest, rows, result = evaluation(root, seed, library)
            if (manifest['settings'] != asdict(config.agent) or manifest['model_revision'] != config.model_revision
                    or manifest['prompt_sha256'] != expected_prompt or manifest['cases'] != expected_cases
                    or manifest['split_sha256'] != hashlib.sha256(split_path.read_bytes()).hexdigest()
                    or manifest['workers_per_endpoint'] != 4):
                raise ValueError('Declared diagnosis settings, split or concurrency changed')
            servers = manifest['serving']['servers']
            if len(servers) != 1:
                raise ValueError('Expected one serving replica')
            argv = servers[0]['argv']
            for flag, expected_value in {'--max-model-len': '32768', '--max-num-seqs': '4',
                                         '--tensor-parallel-size': '1', '--seed': str(seed)}.items():
                if flag not in argv or argv[argv.index(flag) + 1] != expected_value:
                    raise ValueError(f'Serving setting changed: {flag}')
            if json.loads(argv[argv.index('--default-chat-template-kwargs') + 1]) != {'enable_thinking': False}:
                raise ValueError('Thinking setting changed')
            stable = {k: manifest[k] for k in ['source_sha256', 'archive_sha256', 'config_sha256', 'cases']}
            if reference is not None and stable != reference:
                raise ValueError('Source, archive or patient order differs')
            reference = stable
            audit = read(root / 'audit.json')
            totals, sessions, failures, candidate_loads = Counter(), Counter(), Counter(), Counter()
            for i in range(400):
                relative = f'cases/{i:04d}'
                raw = audited_bytes(root, audit, relative + '/events.jsonl')
                metrics = event_metrics((json.loads(line) for line in raw.splitlines()), skill_names)
                candidate_loads.update(metrics.pop('candidate_loads'))
                totals.update(metrics)
                sessions.update({key: int(value > 0) for key, value in metrics.items()})
                outcome = json.loads(audited_bytes(root, audit, relative + '/result.json'))
                if outcome['status'] != 'completed':
                    failures[outcome.get('error_type') or outcome.get('finish_reason') or outcome['status']] += 1
            result.update({'event_totals': dict(totals), 'sessions_with_event': dict(sessions),
                           'candidate_loads': dict(candidate_loads), 'failure_reasons': dict(failures),
                           'gpu_ids': servers[0]['gpu_ids']})
            timing = root / 'timing.json'
            if timing.exists():
                result['timing'] = read(timing)
            groups[condition][seed] = rows
            results.append(result)
        output['conditions'][condition] = {'library': library, 'removed_skills': list(removed),
            'evaluations': results, 'mean_accuracy_percent': 50 * sum(r['summary']['accuracy'] for r in results)}
    for condition in CONDITIONS:
        if condition != 'intact':
            output['contrasts'][condition + '_minus_intact'] = paired_seeds(
                groups['intact'], groups[condition], bootstrap_seed=20261002)
    output['interaction'] = interaction(groups)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=Path, required=True)
    parser.add_argument('--libraries', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = collect(args.runs, args.libraries, Path(__file__).resolve().parents[2])
    with args.output.open('x') as stream:
        stream.write(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    main()
