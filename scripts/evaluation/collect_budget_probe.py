"""Summarize the frozen GT run-2 v29 diagnosis-context probe after all four audits."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import statistics

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, paired_contrast, require


def validate_manifest(manifest, config, config_hash, snapshot, cases, split_hash, seed, *, expected_gpu=0):
    require(manifest['cases'] == cases and manifest['split_sha256'] == split_hash, 'Holdout patients changed')
    require(manifest['partition'] == 'holdout' and manifest['feedback'] == 'none', 'Probe must not provide feedback')
    require(manifest['settings'] == asdict(config.agent) and manifest['model_revision'] == config.model_revision,
            'Diagnosis settings changed beyond the declared context')
    require(manifest['config_sha256'] == config_hash, 'Configuration bytes changed')
    require(manifest['skill_manifest'] == snapshot, 'Frozen skill library changed')
    require(manifest['prompt_sha256'] == hashlib.sha256(render_prompt(config.prompt_template, config.agent).encode()).hexdigest(),
            'Diagnosis prompt changed')
    require(manifest['workers_per_endpoint'] == 4, 'Concurrency changed')
    serving = manifest['serving']
    require(serving['engine_seed'] == seed and len(serving['servers']) == 1, 'Inference seed or replica count changed')
    server = serving['servers'][0]
    require(type(expected_gpu) is int and expected_gpu in (0, 1, 2), 'Invalid declared GPU')
    require(server['gpu_ids'] == str(expected_gpu), 'Single-GPU reassignment changed')
    argv = server['argv']
    expected = {'--max-model-len': '32768', '--max-num-seqs': '4', '--tensor-parallel-size': '1',
                '--seed': str(seed), '--port': str(8000 + expected_gpu), '--gpu-memory-utilization': '0.92',
                '--tool-call-parser': 'hermes', '--served-model-name': config.agent.model, '--revision': config.model_revision}
    require(all(flag in argv and argv[argv.index(flag) + 1] == value for flag, value in expected.items()),
            'Serving arguments changed')
    require(serving['generation_defaults'] == {'temperature': 1.0, 'top_p': .95, 'top_k': 20,
            'enable_thinking': False, 'reasoning_effort': None}, 'Generation defaults changed')
    require(json.loads(argv[argv.index('--default-chat-template-kwargs') + 1]) == {'enable_thinking': False},
            'Diagnosis thinking changed')
    normalized = list(argv)
    normalized[normalized.index('--seed') + 1] = '<seed>'
    normalized[normalized.index('--port') + 1] = '<declared-port>'
    return {'source_sha256': manifest['source_sha256'], 'packages': manifest['packages'],
            'archive_sha256': manifest['archive_sha256'], 'server_argv_except_seed': normalized,
            'serving_packages': serving['packages'], 'driver': serving['driver']}


def collect(durable, repo):
    snapshot = read(repo / 'results/skills/qwen38-editor-gold-run2/v29/manifest.json')
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    split = read(split_path)
    output = {'schema_version': 1, 'scope': 'Post-hoc diagnosis-context probe on the fixed GT learning-run-2 case-100 v29 library; no skill changes.',
              'library_sha256': snapshot['tree_sha256'], 'conditions': [], 'contrasts': [],
              'notes': ['Each condition contains the same 400 patients; failed sessions count as incorrect.',
                        'Two inference seeds are not independent learning trajectories.',
                        'Fresh 16K controls are reported; historical 77.750% is not substituted for them.',
                        'Only agent context changes from 16K to 32K; the per-call output cap remains 4,096.']}
    reference = None
    for seed in (0, 1):
        runs = {}
        for context, filename in [(16384, 'learning.toml'), (32768, 'diagnosis-32k-probe.toml')]:
            name = f'qwen38-gold-run2-case100-budget-context{context}-seed{seed}'
            run = read_audited_run(durable / name)
            config_path = repo / 'configs' / filename
            stable = validate_manifest(run['manifest'], load_config(config_path), digest(config_path), snapshot,
                                       split['holdout'], digest(split_path), seed)
            if reference is None:
                reference = stable
            require(stable == reference, 'A probe changed more than the declared context or inference seed')
            runs[context] = run
            failures = [r for r in run['rows'] if r['status'] != 'completed' and r['finish_reason'] == 'max-tokens']
            tokens = [r['last_output_tokens'] for r in failures if r['last_output_tokens'] is not None]
            output['conditions'].append({'seed': seed, 'context_window': context, 'summary': run['summary'],
                'max_tokens_endings': len(failures), 'one_token_endings': sum(t == 1 for t in tokens),
                'truncated_last_output_median': statistics.median(tokens) if tokens else None,
                'timing': run['timing'], 'manifest_sha256': run['manifest_sha256'],
                'audit_sha256': run['audit_sha256'], 'archive_index_sha256': run['archive_index_sha256']})
        output['contrasts'].append({'seed': seed, **paired_contrast(runs[16384]['rows'], runs[32768]['rows'])})
    output['mean_accuracy_percent'] = {str(context): statistics.mean(r['summary']['accuracy_percent']
        for r in output['conditions'] if r['context_window'] == context) for context in (16384, 32768)}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--durable-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = collect(args.durable_root, Path(__file__).resolve().parents[2])
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
