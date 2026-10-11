"""Evaluate the frozen seed-1 library on all confirmation patients at seeds 0 and 1."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.data.archive import sha256_file
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.experiments.serving import validate_serving
from scripts.experiments.process_stop import stop_owned


def main():
    repo = Path(__file__).resolve().parents[2]
    os.chdir(repo)
    root = Path('/work/11873/yimingxiong321/personalized-native-20261011-artifacts')
    frozen = json.loads((root / 'frozen-final-seed1.json').read_text())
    training = json.loads((root / 'learning-seed1-250/audit.json').read_text())
    if frozen['training_cases'] != 250 or training['verified_training_cases'] != 250 or not training['training_complete']:
        raise ValueError('Final evaluation requires all 250 audited training cases')
    library = Path(frozen['snapshot'])
    if verify_snapshot(library) != frozen['manifest']:
        raise ValueError('Final library changed')
    split = repo / frozen['confirmation_split']
    provenance = json.loads((root / 'provenance-seed1/provenance.json').read_text())
    if sha256_file(split) != provenance['confirmation_split_sha256']:
        raise ValueError('Confirmation split changed')
    config = load_config(repo / frozen['evaluation_config'])
    if config.agent.context_window != 32768 or config.agent.max_tokens != 4096:
        raise ValueError('Evaluation budget changed')
    old = [json.loads((root / f'serving/{role}-seed1-graphs/serving.json').read_text()) for role in ['student', 'teacher']]
    stop_owned([record for manifest in old for record in manifest['servers']])
    results = []
    for seed in [0, 1]:
        serving_dir = root / f'serving/evaluation-seed{seed}'
        subprocess.run(['/work/11873/yimingxiong321/nemotron_llm/envs/nemotron-vllm/bin/python3.12',
            'scripts/serving/start_vista_personalized.py', 'student', '--weights', old[0]['model_manifest']['weights'],
            '--output', str(serving_dir), '--port', '8031', '--memory', '0.90', '--seed', str(seed),
            '--context-window', '32768', '--max-num-seqs', '4', '--cuda-graphs'], check=True)
        manifest = json.loads((serving_dir / 'serving.json').read_text())
        validate_serving(manifest, config, 'http://127.0.0.1:8031/v1')
        output = root / f'confirmation-learning-seed1-inference-seed{seed}'
        if output.exists():
            raise ValueError('Never overwrite or selectively rerun an existing evaluation')
        subprocess.run([sys.executable, '-m', 'clinical_skill_loop.experiments.baseline',
            '/work/11873/yimingxiong321/mimic-iv.zip', '--split', str(split), '--partition', 'holdout',
            '--config', frozen['evaluation_config'], '--skills-snapshot', str(library),
            '--serving-manifest', str(serving_dir / 'serving.json'), '--endpoints', 'http://127.0.0.1:8031/v1',
            '--workers-per-endpoint', '4', '--output', str(output)], check=True)
        subprocess.run([sys.executable, 'scripts/evaluation/audit.py', str(output),
            '/work/11873/yimingxiong321/mimic-iv.zip', '--split', str(split)], check=True)
        summary = json.loads((output / 'summary.json').read_text())
        predictions = [json.loads(p.read_text()) for p in sorted((output / 'cases').glob('*/prediction.json'))]
        if summary['cases'] != 400 or len(predictions) != 400 or verify_snapshot(library) != frozen['manifest']:
            raise ValueError('Incorrect denominator or changed frozen library')
        results.append({'inference_seed': seed, 'correct': summary['correct'], 'accuracy': summary['accuracy'],
            'denominator': 400, 'completed': summary['statuses'].get('completed', 0),
            'failure_types': dict(Counter(p.get('error_type') or p['status'] for p in predictions if p['status'] != 'completed')),
            'invalid_format': summary['invalid_format'], 'output': str(output)})
        stop_owned(manifest['servers'])
    report = {'protocol': 'native-teacher-advice-v1', 'learning_seed': 1,
        'evaluations': results, 'mean_accuracy': sum(r['accuracy'] for r in results) / 2,
        'skill_hash': frozen['manifest']['tree_sha256'], 'confirmation_sha256': sha256_file(split),
        'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        'training_summary': json.loads((root / 'learning-seed1-250/summary.json').read_text()),
        'second_learning_run': 'not executed: only the supplied historical run is verified',
        'interpretation': 'New skill-interface protocol; differences from old runs are not attributable to teacher advice alone.'}
    (root / 'final-report-seed1.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
