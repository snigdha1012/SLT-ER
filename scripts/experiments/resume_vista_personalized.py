"""Resume the interrupted seed-1 run with an explicit, archived token-failure transition."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.data.archive import sha256_file
from clinical_skill_loop.evaluation.provenance import verify_sources
from clinical_skill_loop.experiments.learning import write_json
from clinical_skill_loop.learning.state import committed_steps

ROOT = Path('/work/11873/yimingxiong321/personalized-native-20261011-artifacts')
POLICY = 'max-tokens-reject-update-continue-v1'


def migrate(repo, run):
    saved_path = run / 'manifest.json'
    saved = json.loads(saved_path.read_text())
    source = repo / 'src/clinical_skill_loop'
    hashes = {str(p.relative_to(source)): sha256_file(p) for p in sorted(source.rglob('*'))
              if p.is_file() and '__pycache__' not in p.parts}
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if saved.get('teacher_failure_policy') == POLICY:
        if saved['source_sha256'] != hashes or saved['source_commit'] != commit:
            raise ValueError('Already migrated run differs from current source')
        return
    verify_sources(saved)
    changed = {name for name in set(hashes) | set(saved['source_sha256'])
               if hashes.get(name) != saved['source_sha256'].get(name)}
    if changed != {'experiments/learning.py', 'learning/teacher.py', 'learning/report.py'}:
        raise ValueError(f'Unexpected source changes: {sorted(changed)}')
    steps = committed_steps(run)
    if len(steps) != 101 or steps[-1]['version_after'] != 76:
        raise ValueError('Expected the verified 101-case prefix at v76')
    failed = run / 'steps/0101/teacher/result.json'
    result = json.loads(failed.read_text())
    digest = verify_snapshot(run / 'skills/v76')['tree_sha256']
    if result['status'] != 'incomplete' or result['finish_reason'] != 'max-tokens':
        raise ValueError('Expected the saved teacher token exhaustion')
    if result['skill_hash_before'] != digest or result['skill_hash_after'] != digest:
        raise ValueError('Failed teacher used a different library')
    evidence = {str(p.relative_to(run)): sha256_file(p)
                for p in sorted((run / 'steps').glob('*/step.json'))}
    evidence[str(failed.relative_to(run))] = sha256_file(failed)
    archive = run / 'source-transitions/token-limit-fix'
    archive.mkdir(parents=True, exist_ok=False)
    (archive / 'original-manifest.json').write_bytes(saved_path.read_bytes())
    updated = dict(saved, source_commit=commit, source_sha256=hashes, teacher_failure_policy=POLICY)
    write_json(archive / 'new-manifest.json', updated)
    write_json(archive / 'transition.json', {
        'reason': 'User-requested recovery: reject only teacher max-tokens update and continue without retry',
        'time_unix': time.time(), 'completed_prefix': 101, 'next_case': 102,
        'old_source_commit': saved['source_commit'], 'new_source_commit': commit,
        'changed_source_paths': sorted(changed), 'original_manifest_sha256': sha256_file(saved_path),
        'new_manifest_sha256': sha256_file(archive / 'new-manifest.json'),
        'preserved_evidence_sha256': evidence, 'preserved_library_sha256': digest,
        'model_prompt_sampling_token_budgets_and_case_order': 'unchanged'})
    write_json(saved_path, updated)
    assert all(sha256_file(run / name) == value for name, value in evidence.items())
    print('Archived source transition; 101 committed cases and failed teacher result preserved.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--detach', action='store_true')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    os.chdir(repo)
    if subprocess.check_output(['git', 'status', '--porcelain'], text=True).strip():
        raise ValueError('Commit recovery code before starting')
    if args.detach:
        command = [sys.executable, '-u', str(Path(__file__).resolve())]
        with (ROOT / 'resumed-pipeline.log').open('x') as log:
            process = subprocess.Popen(command, cwd=repo, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        record = dict(pid=process.pid, argv=command, log=str(ROOT / 'resumed-pipeline.log'))
        write_json(ROOT / 'resumed-pipeline-process.json', record)
        print(json.dumps(record), flush=True)
        return
    with (ROOT / 'resume-pipeline.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for port in (8031, 8032):
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=15) as response:
                assert response.status == 200
        run = ROOT / 'learning-seed1-250'
        migrate(repo, run)
        command = json.loads((ROOT / 'formal-command.json').read_text())
        if Path(command[-1]) != run or '--resume' in command:
            raise ValueError('Unexpected formal command')
        command[0] = sys.executable
        command.append('--resume')
        write_json(ROOT / 'resume-command.json', command)
        subprocess.run(command, check=True)
        subprocess.run([sys.executable, 'scripts/evaluation/audit_learning.py', str(run),
                        '/work/11873/yimingxiong321/mimic-iv.zip', '--split',
                        str(ROOT / 'provenance-seed1/confirmation.json')], check=True)
        steps = committed_steps(run)
        if len(steps) != 250:
            raise ValueError('Refuse to freeze incomplete training')
        final = run / 'skills' / f"v{steps[-1]['version_after']}"
        write_json(ROOT / 'frozen-final-seed1.json', {
            'snapshot': str(final), 'manifest': verify_snapshot(final), 'training_cases': len(steps),
            'evaluation_config': 'configs/diagnosis-32k-probe.toml', 'partition': 'holdout',
            'confirmation_split': 'splits/confirmation400-matchedmix-seed20260924.json',
            'inference_seeds': [0, 1], 'patients_per_evaluation': 400, 'evaluation_status': 'pending'})
        subprocess.run([sys.executable, 'scripts/experiments/evaluate_vista_personalized.py'], check=True)


if __name__ == '__main__':
    main()
