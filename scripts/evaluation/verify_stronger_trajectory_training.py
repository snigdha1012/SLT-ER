"""Verify the complete stronger-updater trajectory-only training records."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.learning.state import committed_steps
from scripts.evaluation.collect_context_factorial import read, digest, require
from scripts.evaluation.verify_score_only_feedback import verify as verify_visibility


def validate_settings(manifest, repo, repetition):
    require(repetition in (1, 2), 'Unplanned learning repetition')
    require(manifest['feedback'] == 'trajectory-only', 'Wrong feedback condition')
    for prefix, filename in [('', 'learning.toml'),
                             ('reflection_', 'feedback-qwen38-trajectory-only-64k.toml')]:
        path = repo / 'configs' / filename
        config = load_config(path)
        require(manifest[prefix + 'settings'] == asdict(config.agent), f'{prefix}settings changed')
        require(manifest[prefix + 'model_revision'] == config.model_revision, f'{prefix}revision changed')
        key = 'feedback_config_sha256' if prefix else 'config_sha256'
        require(manifest[key] == digest(path), f'{prefix}config changed')
        prompt = config.prompt_template
        require(manifest[prefix + 'prompt_sha256'] == hashlib.sha256(prompt.encode()).hexdigest(),
                f'{prefix}prompt changed')
        require(manifest[prefix + 'serving']['engine_seed'] == repetition, f'{prefix}seed changed')


def verify(training, recorded_root, repo, repetition):
    manifest, audit = read(training / 'manifest.json'), read(training / 'audit.json')
    validate_settings(manifest, repo, repetition)
    require(audit['verified_training_cases'] == 250, 'Training is not complete at the declared 250 cases')
    require(audit['manifest_sha256'] == digest(training / 'manifest.json'), 'Audit manifest mismatch')
    for relative, expected in audit['artifact_sha256'].items():
        path = training / relative
        require(path.resolve().is_relative_to(training.resolve()), 'Artifact leaves training root')
        require(digest(path) == expected, f'Audited bytes changed: {relative}')
    plan_path = repo / 'results/stronger-trajectory-only-plan.json'
    plan = read(plan_path)
    for path, expected in plan['frozen_files_sha256'].items():
        require(digest(repo / path) == expected, 'Declared scientific input changed')
    frozen = subprocess.check_output(['git', 'show',
        f"{manifest['source_commit']}:results/stronger-trajectory-only-plan.json"], cwd=repo)
    require(hashlib.sha256(frozen).hexdigest() == digest(plan_path), 'Training source lacks the declared plan')
    committed_at = int(subprocess.check_output(['git', 'show', '-s', '--format=%ct',
                                               manifest['source_commit']], cwd=repo))
    require(committed_at <= manifest['started_unix'], 'Plan postdates training')
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    split = read(split_path)
    require(manifest['split_sha256'] == digest(split_path)
            and manifest['archive_sha256'] == split['archive_sha256'], 'Training data changed')
    require(manifest['cases'] == split['train'], 'Ordered patient pool changed')
    steps = committed_steps(training)
    require(len(steps) == 250 and read(training / 'steps.json') == steps, 'Committed training index mismatch')
    require(not verify_snapshot(training / 'skills/v0')['files'], 'Training did not start empty')
    isolation = verify_visibility(training, recorded_root=recorded_root, feedback_mode='trajectory-only')
    require(isolation['training_cases'] == 250, 'Feedback isolation audit incomplete')
    points = read(training / 'checkpoints.json')
    require([p['training_cases'] for p in points] == [0, 50, 100, 150, 250], 'Checkpoint schedule changed')
    require(points[0]['version'] == 0 and points[0]['tree_sha256'] ==
            verify_snapshot(training / 'skills/v0')['tree_sha256'], 'Initial checkpoint changed')
    snapshots = []
    for point in points[1:]:
        n, version = point['training_cases'], point['version']
        snapshot = verify_snapshot(training / 'skills' / f'v{version}')
        require(snapshot['tree_sha256'] == point['tree_sha256'] == steps[n - 1]['tree_sha256']
                and version == steps[n - 1]['version_after'], 'Checkpoint differs from retained library')
        snapshots.append({'training_cases': n, 'version': version, 'tree_sha256': snapshot['tree_sha256'],
            'created_after_case': next((s['training_cases'] for s in steps if s['version_after'] == version), 0)})
    return {'repetition': repetition, 'training_cases': 250, 'source_commit': manifest['source_commit'],
        'manifest_sha256': digest(training / 'manifest.json'), 'audit_sha256': digest(training / 'audit.json'),
        'plan_sha256': digest(plan_path), 'feedback_isolation': isolation,
        'updates': dict(Counter(s['update_status'] for s in steps)), 'checkpoints': snapshots}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('training', type=Path)
    parser.add_argument('--recorded-root', type=Path, required=True)
    parser.add_argument('--repetition', type=int, choices=[1, 2], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.training, args.recorded_root, Path(__file__).resolve().parents[2], args.repetition)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
