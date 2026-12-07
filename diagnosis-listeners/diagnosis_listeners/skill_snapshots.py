"""Optional human-readable snapshots backed by immutable, shared skill versions."""
import json
import os
from pathlib import Path
import tempfile

from .core import digest
from .runner import write


def load_snapshot(folder, phase, root, expected_hash, enabled=True):
    if phase not in {'before', 'after'}:
        raise ValueError('Unknown skill snapshot phase')
    path = (Path(folder) / f'skills-{phase}.json' if enabled else
            Path(root) / 'skill-versions' / f'{expected_hash}.json')
    skills = json.loads(path.read_text())
    if not isinstance(skills, list) or digest(skills) != expected_hash:
        raise ValueError('Skill snapshot hash mismatch')
    return skills


def save_snapshot(folder, phase, skills, root, enabled=True):
    if phase not in {'before', 'after'}:
        raise ValueError('Unknown skill snapshot phase')
    if enabled:
        write(Path(folder) / f'skills-{phase}.json', skills)
        return
    # Cases run concurrently and can share a version. Publish a complete file
    # with a no-overwrite link, then verify an existing version if another case won.
    version = digest(skills)
    directory = Path(root) / 'skill-versions'
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{version}.json'
    if path.exists():
        load_snapshot(folder, phase, root, version, enabled=False)
        return
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=directory, prefix='.skill-', delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(skills, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
        try:
            os.link(temporary, path)
        except FileExistsError:
            pass
        load_snapshot(folder, phase, root, version, enabled=False)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
