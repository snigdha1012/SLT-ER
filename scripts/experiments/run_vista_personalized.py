"""Start the verified seed-1 training order only after a complete native preflight."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.learning.feedback import loaded_native_skills


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', default='', choices=['', '-graphs'])
    variant = parser.parse_args().variant
    repo = Path(__file__).resolve().parents[2]
    os.chdir(repo)
    root = Path('/work/11873/yimingxiong321/personalized-native-20261011-artifacts')
    preflight = root / ('preflight-seed1' + variant)
    audit = json.loads((preflight / 'audit.json').read_text())
    steps = json.loads((preflight / 'steps.json').read_text())
    if audit['verified_training_cases'] != 3 or not audit['training_complete']:
        raise ValueError('Complete the three-case preflight and offline audit first')
    if not any(s['update_status'] == 'accepted' for s in steps):
        raise ValueError('Preflight has not demonstrated publication')
    if not all(s['solve_status'] == s['reflection_status'] == s['teacher_status'] == 'completed' for s in steps):
        raise ValueError('Inspect unsuccessful preflight sessions before formal learning')
    for phase in ['solve', 'teacher', 'reflection']:
        if not any(s['version_before'] > 0 and loaded_native_skills(
                preflight / 'steps' / f"{s['position']:04d}" / phase / 'events.jsonl') for s in steps):
            raise ValueError(f'Preflight did not demonstrate native skill loading in {phase}')
    for step in steps:
        digest = verify_snapshot(preflight / 'skills' / f"v{step['version_before']}")['tree_sha256']
        if step['teacher_library_hash'] != digest or step['reflection_library_hash'] != digest:
            raise ValueError('Mismatched teacher/student frozen skills')
    if subprocess.check_output(['git', 'status', '--porcelain'], text=True).strip():
        raise ValueError('Commit all experiment code before starting')
    output = root / 'learning-seed1-250'
    if output.exists():
        raise ValueError('Formal output already exists; inspect before resuming, never overwrite')
    command = [sys.executable, '-m', 'clinical_skill_loop.experiments.learning',
        '/work/11873/yimingxiong321/mimic-iv.zip', '--split', str(root / 'provenance-seed1/confirmation.json'),
        '--config', 'configs/learning.toml', '--feedback-config', 'configs/feedback-64k.toml',
        '--endpoint', 'http://127.0.0.1:8031/v1', '--serving-manifest', str(root / f'serving/student-seed1{variant}/serving.json'),
        '--teacher-config', 'configs/personalized-teacher-native.toml', '--teacher-endpoint', 'http://127.0.0.1:8032/v1',
        '--teacher-serving-manifest', str(root / f'serving/teacher-seed1{variant}/serving.json'),
        '--limit', '250', '--output', str(output)]
    (root / 'formal-command.json').write_text(json.dumps(command, indent=2) + '\n')
    subprocess.run(command, check=True)
    subprocess.run([sys.executable, 'scripts/evaluation/audit_learning.py', str(output),
        '/work/11873/yimingxiong321/mimic-iv.zip', '--split', str(root / 'provenance-seed1/confirmation.json')], check=True)
    steps = json.loads((output / 'steps.json').read_text())
    final = output / 'skills' / f"v{steps[-1]['version_after']}"
    (root / 'frozen-final-seed1.json').write_text(json.dumps({
        'snapshot': str(final), 'manifest': verify_snapshot(final), 'training_cases': len(steps),
        'evaluation_config': 'configs/diagnosis-32k-probe.toml', 'partition': 'holdout',
        'confirmation_split': 'splits/confirmation400-matchedmix-seed20260924.json',
        'inference_seeds': [0, 1], 'patients_per_evaluation': 400,
        'evaluation_status': 'pending'}, indent=2) + '\n')


if __name__ == '__main__':
    main()
