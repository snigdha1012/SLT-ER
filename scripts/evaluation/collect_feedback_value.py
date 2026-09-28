"""Collect audited trajectory-only and uniform-32K comparisons.

Run with python -m scripts.evaluation.collect_feedback_value. Output contains
aggregate results and provenance, never patient identifiers or clinical text.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_budget_probe import validate_manifest
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, require
from scripts.evaluation.prepare_confirmation_split import validate_confirmation
from scripts.evaluation.verify_score_only_feedback import verify as verify_visibility


def validate_condition(manifest, config, config_hash, snapshot, cases, split_hash, seed, gpu):
    """Use the budget validator, explicitly distinguishing empty from frozen skills."""
    if snapshot is None:
        require(manifest['skills'] == 'empty-frozen' and 'skill_manifest' not in manifest,
                'Empty control contains a skill snapshot')
    else:
        require(manifest.get('skill_manifest') == snapshot, 'Selected frozen library changed')
    stable = validate_manifest(dict(manifest, skill_manifest=manifest.get('skill_manifest')),
                               config, config_hash, snapshot, cases, split_hash, seed, expected_gpu=gpu)
    argv = manifest['serving']['servers'][0]['argv']
    require('--kv-cache-dtype' in argv and argv[argv.index('--kv-cache-dtype') + 1] == 'auto',
            'KV cache precision changed')
    return stable


def published_reference(published, run, repetition, cutoff, seed, feedback):
    matches = [row for row in published if row['replicate'] == repetition
               and row['training_cases'] == cutoff and row['inference_seed'] == seed
               and row['feedback'] == feedback and row['manifest_sha256'] == run['manifest_sha256']]
    require(len(matches) == 1, 'Historical comparator is not the specified published evaluation')
    require(matches[0]['correct'] == run['summary']['correct'] and matches[0]['audit_sha256'] == run['audit_sha256'],
            'Published comparator score or audit differs')
    return matches[0]


def response_outcomes(rows):
    """Partition recorded scores without treating unmatched answers as abstentions."""
    counts = Counter({key: 0 for key in ['correct', 'unfinished',
        'completed_invalid_format', 'completed_valid_unmatched', 'completed_wrong_label']})
    for row in rows:
        if row['status'] != 'completed':
            require(not row['correct'], 'Unfinished answers cannot be correct')
            key = 'unfinished'
        elif row['correct']:
            require(row['valid_format'] and row['prediction'] == row['label'], 'Inconsistent correct answer')
            key = 'correct'
        elif not row['valid_format']:
            require(row['prediction'] is None, 'Invalid-format answer has a matched diagnosis')
            key = 'completed_invalid_format'
        elif row['prediction'] is None:
            key = 'completed_valid_unmatched'
        else:
            require(row['prediction'] != row['label'], 'Matched correct label was marked wrong')
            key = 'completed_wrong_label'
        counts[key] += 1
    return dict(counts)


@dataclass
class Collector:
    repo: Path
    control: Path
    durable: Path
    historical_runs: Path

    def __post_init__(self):
        self.plan_path = self.repo / 'results/feedback-value-plan.json'
        self.plan = read(self.plan_path)
        self.split_path = self.repo / self.plan['training']['split']
        self.confirmation = self.repo / self.plan['evaluation']['split']
        require(digest(self.confirmation) == self.plan['evaluation']['split_sha256'], 'Separate cohort changed')
        validate_confirmation(read(self.confirmation), read(self.split_path))
        self.stable = None
        self.training = {}

    def training_root(self, repetition):
        if repetition not in self.training:
            mapping = read(self.control / 'training' / f'no_feedback_0{repetition}' / 'mapping.json')
            root = Path(mapping['expanded'])
            manifest, audit = read(root / 'manifest.json'), read(root / 'audit.json')
            require(manifest['feedback'] == 'trajectory-only', 'Wrong learning feedback')
            require(manifest['serving']['engine_seed'] == repetition, 'Wrong training seed')
            require(manifest['cases'] == read(self.split_path)['train'], 'Ordered training pool changed')
            require(audit['verified_training_cases'] == len(read(root / 'steps.json')) == 250,
                    'Final trajectory is incomplete')
            require(audit['manifest_sha256'] == digest(root / 'manifest.json'), 'Training audit mismatch')
            proof = verify_visibility(root, recorded_root=Path(mapping['runtime']), feedback_mode='trajectory-only')
            require(proof['training_cases'] == 250, 'Feedback isolation audit incomplete')
            self.training[repetition] = root
        return self.training[repetition]

    def snapshot(self, repetition, cutoff):
        root = self.training_root(repetition)
        checkpoints = read(root / 'checkpoints.json')
        matches = [point for point in checkpoints if point['training_cases'] == cutoff]
        require(len(matches) == 1, 'Required checkpoint is missing or ambiguous')
        return root / 'skills' / f"v{matches[0]['version']}"

    def group(self, name, split, config_name, snapshot, gpu):
        rows, records = {}, []
        config_path = self.repo / 'configs' / config_name
        config = load_config(config_path)
        frozen = verify_snapshot(snapshot) if snapshot is not None else None
        for seed in [0, 1]:
            run_name = f'{name}_seed{seed}'
            stage = self.control / 'evaluations' / run_name
            require((stage / 'completed.json').exists(), f'Unverified evaluation: {run_name}')
            delivery = read(stage / 'completed.json')
            source_name = delivery.get('reuse_of', run_name)
            require(Path(source_name).name == source_name, 'Invalid reuse reference')
            source_stage = self.control / 'evaluations' / source_name
            require((source_stage / 'completed.json').exists(), 'Reuse source was not audited')
            run = read_audited_run(self.durable / 'evaluations' / source_name)
            manifest = run['manifest']
            require(read(source_stage / 'mapping.json')['gpu'] == gpu, 'GPU assignment differs from protocol')
            stable = validate_condition(manifest, config, digest(config_path), frozen,
                                        read(split)['holdout'], digest(split), seed, gpu)
            if self.stable is None:
                self.stable = stable
            require(stable == self.stable, 'Source, serving or runtime drift between new evaluations')
            committed_plan = subprocess.check_output(['git', 'show',
                f"{manifest['source_commit']}:results/feedback-value-plan.json"], cwd=self.repo)
            require(hashlib.sha256(committed_plan).hexdigest() == digest(self.plan_path),
                    'Run source did not contain the frozen plan')
            commit_time = int(subprocess.check_output(['git', 'show', '-s', '--format=%ct',
                                                       manifest['source_commit']], cwd=self.repo))
            require(commit_time <= run['timing']['started_at_unix'] + 1, 'Source commit postdates the run')
            rows[seed] = run['rows']
            run['summary']['response_outcomes'] = response_outcomes(run['rows'])
            records.append({'seed': seed, 'summary': run['summary'], 'timing': run['timing'],
                'manifest_sha256': run['manifest_sha256'], 'audit_sha256': run['audit_sha256'],
                'archive_index_sha256': run['archive_index_sha256'], 'source_commit': manifest['source_commit'],
                'library_sha256': frozen['tree_sha256'] if frozen else hashlib.sha256(b'{}').hexdigest(),
                'gpu': gpu, 'evaluation_name': source_name, 'reused': source_name != run_name})
        return rows, {'runs': records, 'mean_accuracy_percent': sum(r['summary']['accuracy_percent'] for r in records) / 2}

    def uniform(self):
        groups, conditions, contrasts = {}, {}, {}
        for cell in self.plan['evaluation']['cells']:
            snapshot = self.repo / cell['snapshot'] if cell['snapshot'] else None
            if snapshot:
                require(verify_snapshot(snapshot)['tree_sha256'] == cell['tree_sha256'], 'Predeclared library changed')
            groups[cell['name']], conditions[cell['name']] = self.group(
                cell['name'] + '_32k_separate400', self.confirmation, 'diagnosis-32k-probe.toml', snapshot, 2)
        for repetition in [1, 2]:
            name = f'no_feedback_0{repetition}'
            groups[name], conditions[name] = self.group(name + '_after0250_32k_separate400',
                self.confirmation, 'diagnosis-32k-probe.toml', self.snapshot(repetition, 250), repetition - 1)
        for name in groups:
            if name != 'empty':
                contrasts[name + '_minus_empty'] = paired_seeds(groups['empty'], groups[name], 5000)
        for repetition in [1, 2]:
            for updater in ['self', 'qwen']:
                gt, co = f'{updater}_gt_0{repetition}', f'{updater}_correct_only_0{repetition}'
                contrasts[f'{updater}_{repetition}_gt_minus_correctness_only'] = paired_seeds(groups[co], groups[gt], 5000)
            for feedback in ['gt', 'correct_only']:
                own, stronger = f'self_{feedback}_0{repetition}', f'qwen_{feedback}_0{repetition}'
                contrasts[f'{feedback}_{repetition}_qwen_minus_self'] = paired_seeds(groups[own], groups[stronger], 5000)
                contrasts[f'{feedback}_{repetition}_minus_no_feedback'] = paired_seeds(
                    groups[f'no_feedback_0{repetition}'], groups[own], 5000)
        return {'schema_version': 1, 'scope': 'Uniform 32K diagnosis on the previously used separate 400-patient cohort; frozen final libraries.',
            'plan_sha256': digest(self.plan_path), 'conditions': conditions, 'contrasts': contrasts,
            'notes': ['Two inference seeds share 400 patients; failures count as incorrect.',
                      'Patient-bootstrap intervals condition on these libraries, not independent learning trajectories.',
                      'All declared pairwise intervals are reported without multiplicity adjustment.',
                      'Historical 16K results are not fresh controls for a causal context-effect claim.']}

    def original(self, cutoffs=(100, 250)):
        published = read(self.repo / 'results/feedback-replications-data.json')['evaluations']
        conditions, contrasts = {}, {}
        for repetition in [1, 2]:
            name = f'no_feedback_0{repetition}'
            for cutoff in cutoffs:
                fresh, result = self.group(f'{name}_after{cutoff:04d}_16k', self.split_path,
                    'learning.toml', self.snapshot(repetition, cutoff), repetition - 1)
                conditions[f'{name}_after{cutoff:04d}'] = result
                for feedback, directory, label in [('gt', f'gt_0{repetition}', 'gold'),
                        ('correct_only', f'correct_only_0{repetition}', 'correctness-only')]:
                    history, records = {}, []
                    for seed in [0, 1]:
                        old = read_audited_run(self.historical_runs / directory / 'evaluations' / f'after-{cutoff:04d}-seed{seed}')
                        manifest = old['manifest']
                        require(manifest['cases'] == read(self.split_path)['holdout'], 'Historical patients changed')
                        require(manifest['feedback'] == 'none' and manifest['settings']['context_window'] == 16384,
                                'Wrong historical evaluation type or context')
                        require(manifest['serving']['engine_seed'] == seed, 'Wrong historical inference seed')
                        published_reference(published, old, repetition, cutoff, seed, label)
                        history[seed] = old['rows']
                        old['summary']['response_outcomes'] = response_outcomes(old['rows'])
                        records.append({'seed': seed, 'summary': old['summary'],
                            'manifest_sha256': old['manifest_sha256'], 'audit_sha256': old['audit_sha256']})
                    conditions[f'{directory}_after{cutoff:04d}'] = {'runs': records, 'historical': True,
                        'mean_accuracy_percent': sum(r['summary']['accuracy_percent'] for r in records) / 2}
                    contrasts[f'{feedback}_{repetition}_minus_no_feedback_after{cutoff:04d}'] = paired_seeds(fresh, history, 5000)
        return {'schema_version': 1, 'scope': 'Trajectory-only versus published historical self-update GT/correctness-only, at the original 16K diagnosis budget.',
            'plan_sha256': digest(self.plan_path), 'training_checkpoints': list(cutoffs),
            'conditions': conditions, 'contrasts': contrasts,
            'notes': ['Training engine seeds and patient order match; historical comparators were not simultaneously rerun.',
                      '400 patients recur across seeds and checkpoints; unfinished sessions remain incorrect.',
                      'Intervals condition on the learned libraries and do not measure training-trajectory variability.',
                      'All declared pairwise intervals are reported without multiplicity adjustment.']}

    def supplementary(self):
        amendment_path = self.repo / 'results/feedback-value-supplementary-plan.json'
        amendment = read(amendment_path)
        require(amendment['primary_plan_sha256'] == digest(self.plan_path), 'Supplement refers to a different primary plan')
        declaration_times = {}
        for repetition in amendment['training_repetitions']:
            saved = read(self.control / 'supplementary' / f'no_feedback_0{repetition}' / 'plan.json')
            require(saved['plan'] == amendment and saved['plan_sha256'] == digest(amendment_path),
                    'Supplementary execution plan differs from publication')
            committed = subprocess.check_output(['git', 'show',
                f"{saved['declaration_commit']}:results/feedback-value-supplementary-plan.json"], cwd=self.repo)
            require(hashlib.sha256(committed).hexdigest() == digest(amendment_path), 'Supplementary plan was not committed')
            declaration_times[repetition] = int(subprocess.check_output(
                ['git', 'show', '-s', '--format=%ct', saved['declaration_commit']], cwd=self.repo))
        result = self.original(tuple(amendment['checkpoints']))
        for name, condition in result['conditions'].items():
            if name.startswith('no_feedback_'):
                for run in condition['runs']:
                    # Reused primary predictions may predate this amendment; no new prediction is claimed.
                    if not run['reused']:
                        repetition = int(name.split('_after')[0].split('_')[-1])
                        require(run['timing']['started_at_unix'] >= max(amendment['declared_unix'], declaration_times[repetition]) - 1,
                                'Supplementary prediction predates its plan')
        result['scope'] = 'Supplementary original-400 checkpoints at 50/150, with historical self-update comparators.'
        result['supplementary_plan_sha256'] = digest(amendment_path)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control-root', required=True, type=Path)
    parser.add_argument('--durable-root', required=True, type=Path)
    parser.add_argument('--historical-runs', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--section', choices=['all', 'uniform', 'original', 'supplementary'], default='all')
    args = parser.parse_args()
    collector = Collector(Path(__file__).resolve().parents[2], args.control_root, args.durable_root, args.historical_runs)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for section, filename in [('uniform', 'uniform-32k-results.json'), ('original', 'trajectory-only-original400-results.json'),
                              ('supplementary', 'trajectory-only-supplementary-results.json')]:
        if args.section == section or (args.section == 'all' and section != 'supplementary'):
            result = getattr(collector, section)()
            with (args.output_dir / filename).open('x') as stream:
                stream.write(json.dumps(result, indent=2) + '\n')
            print(filename)


if __name__ == '__main__':
    main()
