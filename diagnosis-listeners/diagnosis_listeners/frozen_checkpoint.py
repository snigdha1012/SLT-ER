"""Load a completed, audited training library for independent holdout repeats."""
import json
from pathlib import Path

from .core import digest


def load_frozen_checkpoint(folder, split_sha256, archive_sha256, settings):
    folder = Path(folder).resolve()
    manifest = json.loads((folder / 'manifest.json').read_text())
    complete = json.loads((folder / 'complete.json').read_text())
    audit = json.loads((folder / 'audit.json').read_text())
    skills = json.loads((folder / 'final-skills.json').read_text())
    if not audit['passed'] or audit.get('errors') or complete['processed_cases'] != manifest['expected_cases']:
        raise ValueError('Frozen source must be completed and audited')
    if manifest['split_sha256'] != split_sha256 or manifest['archive_sha256'] != archive_sha256:
        raise ValueError('Frozen evaluation must use the training source dataset and split')
    if digest(skills) != complete['final_skill_hash']:
        raise ValueError('Frozen source skills changed after completion')
    if not any(c['partition'] == 'train' for c in manifest['plan']):
        raise ValueError('Frozen source must contain training cases')
    for name in ('model', 'max_tokens', 'max_steps', 'thinking', 'max_skills'):
        if settings[name] != manifest['arguments'][name]:
            raise ValueError(f'Frozen evaluation would change {name}')
    if settings.get('rule_selection', 'ebrs') != manifest['arguments'].get('rule_selection', 'ebrs'):
        raise ValueError('Frozen evaluation would change rule_selection')
    provenance = dict(directory=str(folder), manifest_hash=digest(manifest),
                      complete_hash=digest(complete), skill_hash=digest(skills),
                      training_seed=manifest['arguments']['seed'])
    return skills, provenance
