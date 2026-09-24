"""Summarize audited new-patient confirmation runs with paired patient uncertainty.

Invoke with python -m scripts.evaluation.collect_confirmation. Both inference
seeds stay together in a stratified patient bootstrap; no training-trajectory
uncertainty is estimated by these intervals.
"""
import argparse
from collections import defaultdict
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import random
import statistics

from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.agent.settings import render_prompt
from scripts.evaluation.collect_context_factorial import read, require, digest, read_audited_run, paired_contrast
from scripts.evaluation.prepare_confirmation_split import validate_confirmation


def percentile(values, fraction):
    ordered = sorted(values)
    index = (len(ordered) - 1) * fraction
    lower, upper = math.floor(index), math.ceil(index)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def paired_seeds(before, after, repetitions=5000, bootstrap_seed=20260924):
    require(set(before) == set(after) == {0, 1}, 'Both inference seeds are required')
    require(repetitions >= 100, 'Use at least 100 bootstrap resamples')
    reference = [(r['position'], r['label']) for r in before[0]]
    require(bool(reference), 'Empty patient comparison')
    for group in (before, after):
        for rows in group.values():
            require([(r['position'], r['label']) for r in rows] == reference, 'Patient alignment differs across seeds')
    by_class = defaultdict(list)
    for position, (_, label) in enumerate(reference):
        delta = statistics.mean(int(after[seed][position]['correct']) - int(before[seed][position]['correct']) for seed in [0, 1])
        by_class[label].append(delta)
    rng = random.Random(bootstrap_seed)
    bootstrapped = []
    n = len(reference)
    for _ in range(repetitions):
        total = sum(sum(rng.choices(values, k=len(values))) for _, values in sorted(by_class.items()))
        bootstrapped.append(100 * total / n)
    return {
        'patients': n, 'sessions_per_condition': 2 * n,
        'mean_accuracy_delta_pp': 100 * sum(sum(values) for values in by_class.values()) / n,
        'patient_bootstrap_95_percentile_pp': [percentile(bootstrapped, .025), percentile(bootstrapped, .975)],
        'bootstrap_repetitions': repetitions, 'bootstrap_seed': bootstrap_seed,
        'bootstrap_unit': 'Patient within pathology stratum, with both inference seeds kept together; fixed class mixture and frozen libraries.',
        'inference_seed_contrasts': {str(seed): paired_contrast(before[seed], after[seed]) for seed in [0, 1]},
    }


def run_name(condition, seed):
    return f'confirmation-empty-seed{seed}' if condition == 'empty' else f'confirmation-{condition}-after0250-seed{seed}'


def collect(plan, durable_root, repo, repetitions):
    split_path = repo / 'splits/confirmation400-matchedmix-seed20260924.json'
    split = read(split_path)
    validate_confirmation(split, read(repo / 'splits/train1000-holdout400-seed42.json'))
    require(digest(split_path) == '48ad15c9971ef607bd2d80a8716fa280141b3911d11043dc370bf1e05b87a24c', 'Frozen confirmation split changed')
    config = load_config(repo / 'configs/learning.toml')
    groups, condition_results = {}, {}
    reference = None
    empty_hash = hashlib.sha256(json.dumps({}, sort_keys=True).encode()).hexdigest()
    for task in plan['tasks']:
        name, seed = task['condition'], task['seed']
        run = read_audited_run(durable_root / run_name(name, seed))
        m = run['manifest']
        require(m['cases'] == split['holdout'] and m['split_sha256'] == digest(split_path), 'Wrong confirmation patients')
        require(m['feedback'] == 'none' and m['partition'] == 'holdout', 'Confirmation must not reveal feedback')
        require(m['settings'] == asdict(config.agent) and m['model_revision'] == config.model_revision, 'Diagnosis settings changed')
        require(m['prompt_sha256'] == hashlib.sha256(render_prompt(config.prompt_template, config.agent).encode()).hexdigest(),
                'Declared diagnosis prompt changed')
        require(m['serving']['engine_seed'] == seed and seed in [0, 1], 'Inference seed changed')
        require(m['workers_per_endpoint'] == 4, 'Declared concurrency changed')
        servers = m['serving']['servers']
        require(len(servers) == 1 and servers[0]['gpu_ids'] == str(task['gpu']), 'GPU assignment changed')
        argv = servers[0]['argv']
        expected = {'--max-model-len': '32768', '--max-num-seqs': '4', '--tensor-parallel-size': '1',
                    '--seed': str(seed), '--served-model-name': config.agent.model, '--revision': config.model_revision}
        require(all(flag in argv and argv[argv.index(flag) + 1] == value for flag, value in expected.items()),
                'Declared serving settings changed')
        require(json.loads(argv[argv.index('--default-chat-template-kwargs') + 1]) == {'enable_thinking': False},
                'Diagnosis thinking changed')
        tree = m.get('skill_manifest', {}).get('tree_sha256', empty_hash)
        require(tree == task['tree_sha256'], 'Selected library changed')
        require(name != 'empty' or m['skills'] == 'empty-frozen', 'A new empty baseline is required')
        stable = {key: m[key] for key in ('settings', 'model_revision', 'source_sha256', 'packages', 'prompt_sha256', 'config_sha256')}
        stable['serving_packages'] = m['serving']['packages']
        stable['generation_defaults'] = m['serving']['generation_defaults']
        require(stable['generation_defaults'] == {'temperature': 1.0, 'top_p': .95, 'top_k': 20, 'enable_thinking': False, 'reasoning_effort': None},
                'Generation defaults changed')
        normalized_argv = list(argv)
        for flag in ['--seed', '--port']:
            normalized_argv[normalized_argv.index(flag) + 1] = '<varies-by-plan>'
        stable['server_argv_except_seed_port'] = normalized_argv
        if reference is None:
            reference = stable
        require(stable == reference, 'Confirmation cells use different model/runtime settings')
        group = groups.setdefault(name, {})
        require(seed not in group, 'Duplicate condition/seed')
        group[seed] = run['rows']
        condition_results.setdefault(name, []).append({'seed': seed, 'summary': run['summary'],
            'timing': run['timing'], 'library_sha256': tree, 'manifest_sha256': run['manifest_sha256'],
            'audit_sha256': run['audit_sha256'], 'archive_index_sha256': run['archive_index_sha256'],
            'source_commit': m['source_commit'], 'gpu': task['gpu']})
    for cell in plan['cells']:
        if 'reuse' in cell:
            representative = cell['reuse']
            require(representative in groups, 'Missing reuse representative')
            groups[cell['condition']] = groups[representative]
            condition_results[cell['condition']] = condition_results[representative]
    require('empty' in groups, 'New-patient empty baseline missing')
    require(all(set(group) == {0, 1} for group in groups.values()), 'Incomplete inference seed pair')
    require(set(groups) == {cell['condition'] for cell in plan['cells']}, 'Selected comparison cell missing')
    contrasts = {}
    for name in groups:
        if name != 'empty':
            contrasts[name + '_minus_empty'] = paired_seeds(groups['empty'], groups[name], repetitions)
    for editor in ['moe', 'qwen38']:
        for repetition in ['r01', 'r02']:
            gold, binary = f'{editor}-gold-{repetition}', f'{editor}-correctness-only-{repetition}'
            if gold in groups and binary in groups:
                contrasts[f'{editor}_{repetition}_gold_minus_correctness_only'] = paired_seeds(groups[binary], groups[gold], repetitions)
    return {'schema_version': 1, 'scope': 'Fixed final-250 libraries on new patients, disjoint from all parent training and original holdout patients.',
        'split_sha256': digest(split_path), 'conditions': condition_results,
        'mean_accuracy_percent': {name: statistics.mean(row['summary']['accuracy_percent'] for row in rows) for name, rows in condition_results.items()},
        'contrasts': contrasts, 'unavailable': plan['unavailable'],
        'notes': ['400 patients per condition, not 800 independent patients.',
                  'Failed and incomplete sessions remain in the denominator.',
                  'Intervals are conditional on these frozen libraries and fixed class mixture; they do not estimate learning-trajectory variability.',
                  'Pairwise percentile intervals are not adjusted for multiple comparisons; report all predeclared contrasts.',
                  'Do not replace the original-holdout results with these separate confirmation results.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--durable-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--bootstrap-repetitions', type=int, default=5000)
    args = parser.parse_args()
    result = collect(read(args.plan), args.durable_root, Path(__file__).resolve().parents[2], args.bootstrap_repetitions)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
