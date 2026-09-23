"""Render aggregate results only for complete, audited experience checkpoints."""
import argparse
import json
from pathlib import Path

from clinical_skill_loop.data.archive import sha256_file


def read(path):
    return json.loads(path.read_text())


def verified_run(root):
    audit = read(root / 'audit.json')
    if audit['status'] != 'passed' or audit['mode'] != 'evaluate' or audit['cases'] != 400:
        raise ValueError(f'Not an audited 400-case evaluation: {root}')
    for name in ('manifest.json', 'summary.json', 'timing.json', 'experience-library.json'):
        if sha256_file(root / name) != audit['artifact_sha256'][name]:
            raise ValueError(f'Artifact changed since audit: {root / name}')
    return read(root / 'manifest.json'), read(root / 'summary.json'), read(root / 'timing.json')


def report(root):
    lines = ['# Case-experience search results', '',
             'Diagnosis and experience summaries use the same pinned Qwen3-30B-A3B-Instruct-2507-FP8. '
             'DeepSeek Harness retains the clinical tools and adds read-only experience search. '
             'Each frozen checkpoint is evaluated twice on the same 400 patients; these are '
             'inference seeds, not independent training trajectories.', '',
             '| Training cases | Experiences | Seed 0 | Seed 1 | Mean accuracy |',
             '| ---: | ---: | ---: | ---: | ---: |']
    details = []
    for checkpoint in (100, 200, 400, 800):
        outputs = [root / 'evaluations' / f'after-{checkpoint:04d}-seed{seed}' for seed in (0,1)]
        if not all((p / 'audit.json').exists() for p in outputs):
            continue
        runs = [verified_run(p) for p in outputs]
        manifests, summaries, timings = zip(*runs)
        for key in ('split_sha256', 'archive_sha256', 'snapshot_sha256', 'settings', 'prompt_sha256'):
            if manifests[0][key] != manifests[1][key]:
                raise ValueError(f'Seed configurations disagree: {key}')
        if [m['serving']['engine_seed'] for m in manifests] != [0,1]:
            raise ValueError('Incorrect inference seeds')
        library = read(outputs[0] / 'experience-library.json')
        if library['through_case'] != checkpoint:
            raise ValueError('Incorrect checkpoint library')
        scores = [s['accuracy']*100 for s in summaries]
        lines.append(f'| {checkpoint} | {len(library["entries"])} | {scores[0]:.2f}% | '
                     f'{scores[1]:.2f}% | {sum(scores)/2:.3f}% |')
        steps = [read(root / 'steps' / f'{i:04d}' / 'step.json') for i in range(checkpoint)]
        details.extend(['', f'## After {checkpoint} training cases', '',
                        f'Cumulative training-case processing: {sum(s["elapsed_seconds"] for s in steps)/60:.1f} minutes. '
                        f'Published experiences: {sum(s["published"] for s in steps)}; '
                        f'rejected summaries: {sum(not s["published"] for s in steps)}.', '',
                        '| Seed | Correct / all cases | Failed or incomplete | Wall minutes | GPUs | Replicas | TP per replica |',
                        '| ---: | ---: | ---: | ---: | ---: | ---: | --- |'])
        for seed,(manifest,summary,timing) in enumerate(runs):
            serving=manifest['serving']
            failed=sum(n for status,n in summary['statuses'].items() if status!='completed')
            details.append(f'| {seed} | {summary["correct"]}/400 | {failed} | '
                           f'{timing["wall_seconds"]/60:.1f} | {serving["gpu_count"]} | '
                           f'{serving["replicas"]} | {serving["tensor_parallel_sizes"]} |')
        details.extend(['', 'Each replica processes one case at a time. Holdout timing excludes model startup. '
                        'Failed and incomplete sessions remain in the 400-case denominator.', '',
                        f'Frozen library hash: `{library["sha256"]}`.', '',
                        *[f'- [Seed {seed} summary]({p.resolve()}/summary.json); '
                          f'[audit]({p.resolve()}/audit.json); [timing]({p.resolve()}/timing.json).' for seed,p in enumerate(outputs)]])
    lines += details
    lines += ['', 'These are results from one sequential learning trajectory. Additional training need not '
              'improve accuracy. Comparisons with earlier skill-learning runs must retain their hardware, '
              'prompt, retrieval, reflection-procedure, and concurrency differences. Passing an artifact '
              'audit does not establish the clinical correctness of the stored advice.', '']
    return '\n'.join(lines)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report(args.run), encoding='utf-8')
