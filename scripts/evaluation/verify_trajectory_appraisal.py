"""Audit exact appraisal placement and absence of evaluator feedback in training."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.verify_score_only_feedback import verify as verify_visibility
from scripts.experiments.prepare_trajectory_appraisal import APPRAISALS, BASE_CONFIG, expected_files


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(root, condition, repo, *, pilot=False, recorded_root=None):
    manifest = json.loads((root / 'manifest.json').read_text())
    expected = expected_files(repo, condition)
    solve = load_config(repo / 'configs/learning.toml')
    reflection = load_config(repo / BASE_CONFIG)
    require(manifest['feedback'] == 'trajectory-only', 'Wrong feedback mode')
    require(not any(k in manifest for k in ('parent', 'publication_policy', 'update_gate')),
            'Appraisal arms must start empty without additional interventions')
    for prefix, config in (('', solve), ('reflection_', reflection)):
        require(manifest[prefix + 'settings'] == asdict(config.agent), 'Agent budget changed')
        require(manifest[prefix + 'model_revision'] == config.model_revision, 'Model revision changed')
        require(manifest[prefix + 'serving']['engine_seed'] == (0 if pilot else 1), 'Wrong training seed')
    require((root / 'feedback.toml').read_bytes() == expected['feedback.toml'], 'Reflection config changed')
    require((root / 'reflection-prompt.md').read_bytes() == expected['reflection.md'], 'Appraisal changed')
    require(manifest['reflection_prompt_sha256'] == hashlib.sha256(expected['reflection.md']).hexdigest(),
            'Appraisal prompt hash differs')
    require((root / 'solve-prompt.md').read_text() == solve.prompt_template, 'Diagnosis prompt changed')
    require(manifest['prompt_sha256'] == hashlib.sha256(solve.prompt_template.encode()).hexdigest(),
            'Diagnosis prompt hash differs')
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    split = json.loads(split_path.read_text())
    require(manifest['split_sha256'] == hashlib.sha256(split_path.read_bytes()).hexdigest(), 'Split changed')
    require(manifest['cases'] == (split['train'][:1] if pilot else split['train']), 'Training order changed')
    steps = json.loads((root / 'steps.json').read_text())
    for i in range(len(steps)):
        directory = root / 'steps' / f'{i:04d}'
        require((directory / 'solve/prompt.md').read_text() == render_prompt(solve.prompt_template, solve.agent),
                f'Actual diagnosis prompt changed at {i}')
        require((directory / 'reflection/prompt.md').read_text()
                == render_prompt(expected['reflection.md'].decode(), reflection.agent),
                f'Actual appraisal differs at {i}')
    isolation = verify_visibility(root, recorded_root=recorded_root, feedback_mode='trajectory-only')
    return {'condition': condition, 'pilot': pilot, 'training_cases': len(steps),
            'sentence': APPRAISALS[condition], 'feedback_isolation': isolation,
            'manifest_sha256': hashlib.sha256((root / 'manifest.json').read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--condition', required=True, choices=APPRAISALS)
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--recorded-root', type=Path,
                        help='Original run path for relocated, unchanged artifacts')
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[2],
                        help='Frozen source checkout used to prepare this experiment')
    args = parser.parse_args()
    print(json.dumps(verify(args.run.resolve(), args.condition, args.repo.resolve(),
                            pilot=args.pilot, recorded_root=args.recorded_root), indent=2))


if __name__ == '__main__':
    main()
