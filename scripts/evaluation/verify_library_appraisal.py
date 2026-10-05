"""Check the GT appraisal intervention in every committed training case.

Run alongside audit_learning.py: this check adds exact intervention and feedback
placement; it does not replace the general session, scoring and publication audit.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from clinical_skill_loop.agent.settings import render_prompt
from clinical_skill_loop.experiments.config import load_config
from scripts.experiments.prepare_library_appraisal import APPRAISALS, BASE_CONFIG, expected_files


def read(path):
    return json.loads(path.read_text())


def require(value, message):
    if not value:
        raise ValueError(message)


def initial_feedback(events):
    for line in events.read_text().splitlines():
        event = json.loads(line)
        if event['type'] == 'agent/inbox/spliced':
            inserted = event['data']['inserted']
            require(len(inserted) == 1, 'Unexpected initial reflection messages')
            content = inserted[0]['content']
            require(len(content) == 1 and content[0]['type'] == 'text',
                    'Unexpected initial reflection content')
            message = content[0]['text']
            marker = 'The score and gold diagnosis follow:\n'
            require(message.count(marker) == 1, 'Missing or duplicate GT feedback')
            return json.loads(message.split(marker, 1)[1])
    raise ValueError('Initial reflection feedback event missing')


def verify(root, condition, seed, repo):
    manifest = read(root / 'manifest.json')
    expected = expected_files(repo, condition, seed)
    solve = load_config(repo / 'configs/learning.toml')
    reflection = load_config(repo / BASE_CONFIG)
    require(manifest['feedback'] == 'score-gold-trajectory', 'Wrong feedback mode')
    require(not any(k in manifest for k in ('parent', 'publication_policy', 'update_gate')),
            'Unexpected learning intervention or inherited library')
    for prefix, config in (('', solve), ('reflection_', reflection)):
        require(manifest[prefix + 'settings'] == asdict(config.agent), 'Agent budget changed')
        require(manifest[prefix + 'model_revision'] == config.model_revision, 'Model revision changed')
        require(manifest[prefix + 'serving']['engine_seed'] == seed, 'Wrong training seed')
    for name in ('feedback.toml', 'reflection-prompt.md'):
        source = 'reflection.md' if name == 'reflection-prompt.md' else name
        require((root / name).read_bytes() == expected[source], f'{name} differs')
    require((root / 'solve-prompt.md').read_text() == solve.prompt_template, 'Diagnosis prompt changed')
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    require(manifest['split_sha256'] == hashlib.sha256(split_path.read_bytes()).hexdigest(), 'Split changed')
    require(manifest['cases'] == read(split_path)['train'], 'Training order changed')
    steps = read(root / 'steps.json')
    require(len(steps) <= 250, 'Training exceeded declared cutoff')
    if steps:
        require(steps[0]['version_before'] == 0, 'Nonempty initial library')
    for i, step in enumerate(steps):
        require(step['position'] == i, 'Committed case order changed')
        directory = root / 'steps' / f'{i:04d}'
        require((directory / 'solve/prompt.md').read_text() == render_prompt(solve.prompt_template, solve.agent),
                f'Diagnosis prompt changed at {i}')
        require((directory / 'reflection/prompt.md').read_text() == render_prompt(expected['reflection.md'].decode(), reflection.agent),
                f'Appraisal prompt changed at {i}')
        require(initial_feedback(directory / 'reflection/events.jsonl') == read(directory / 'solve/prediction.json'),
                f'GT feedback differs from submitted and scored answer at {i}')
    return dict(condition=condition, training_seed=seed, committed_cases=len(steps),
                sentence=APPRAISALS[condition],
                manifest_sha256=hashlib.sha256((root / 'manifest.json').read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--condition', required=True, choices=APPRAISALS)
    parser.add_argument('--training-seed', required=True, type=int, choices=(1, 2))
    parser.add_argument('--repo', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.run, args.condition, args.training_seed, args.repo), indent=2))


if __name__ == '__main__':
    main()
