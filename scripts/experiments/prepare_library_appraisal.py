"""Prepare isolated MoE + GT reflection configs with fixed library appraisal."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from clinical_skill_loop.experiments.config import load_config

APPRAISALS = {
    'far_below': 'The current skill library is far below the target standard.',
    'slightly_below': 'The current skill library is slightly below the target standard.',
    'slightly_above': 'The current skill library is slightly above the target standard.',
    'far_above': 'The current skill library is far above the target standard.',
}
BASE_CONFIG = 'configs/feedback-64k.toml'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def expected_files(repo, condition, seed):
    if seed not in (1, 2):
        raise ValueError("Training seed must be 1 or 2")
    if condition not in APPRAISALS:
        raise ValueError('Unknown appraisal condition')
    base_path = repo / BASE_CONFIG
    base = load_config(base_path)
    sentence = APPRAISALS[condition]
    prompt = base.prompt_template + '\n' + sentence + '\n'
    lines = base_path.read_text().splitlines(keepends=True)
    matching = [i for i, line in enumerate(lines) if line.startswith('prompt = ')]
    if len(matching) != 1:
        raise ValueError('Expected one explicit prompt path')
    lines[matching[0]] = 'prompt = "reflection.md"\n'
    config = ''.join(lines)
    record = {
        'schema_version': 1, 'condition': condition,
        'run_name': f'moe_gt_library_appraisal_{condition}_seed{seed}',
        'feedback_mode': 'score-gold-trajectory', 'training_engine_seed': seed,
        'sentence': sentence, 'placement': 'append-to-reflection-system-prompt',
        'assignment': 'constant-independent-of-private-score-and-execution-status',
        'base_config': BASE_CONFIG,
        'base_config_sha256': digest(base_path.read_bytes()),
        'base_prompt_sha256': digest(base.prompt_template.encode()),
        'reflection_prompt_sha256': digest(prompt.encode()),
        'feedback_config_sha256': digest(config.encode()),
        'reflection_settings': asdict(base.agent), 'model_revision': base.model_revision,
    }
    return {'reflection.md': prompt.encode(), 'feedback.toml': config.encode(),
            'condition.json': (json.dumps(record, indent=2) + '\n').encode()}


def verify_prepared(repo, output, seed):
    for condition in APPRAISALS:
        root = output / condition
        expected = expected_files(repo, condition, seed)
        if {p.name for p in root.iterdir()} != set(expected):
            raise ValueError(f'Unexpected prepared files: {condition}')
        for name, raw in expected.items():
            if (root / name).is_symlink() or (root / name).read_bytes() != raw:
                raise ValueError(f'Prepared condition changed: {condition}/{name}')
        derived = load_config(root / 'feedback.toml')
        original = load_config(repo / BASE_CONFIG)
        if derived.agent != original.agent or derived.model_revision != original.model_revision:
            raise ValueError('Non-prompt reflection setting changed')


def prepare(repo, output, seed):
    output.mkdir(parents=True, exist_ok=False)
    for condition in APPRAISALS:
        root = output / condition
        root.mkdir()
        for name, raw in expected_files(repo, condition, seed).items():
            (root / name).write_bytes(raw)
    verify_prepared(repo, output, seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--training-seed', type=int, choices=(1, 2), required=True)
    parser.add_argument('--verify', action='store_true', help='Verify an existing immutable preparation')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    (verify_prepared if args.verify else prepare)(repo, args.output, args.training_seed)


if __name__ == '__main__':
    main()
