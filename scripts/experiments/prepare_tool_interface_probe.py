"""Prepare a fixed 2x2 deletion probe without changing retained skill bytes."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from clinical_skill_loop.agent.skills import snapshot, verify_snapshot

SOURCE_HASH = 'f749206c4bb884771e41d88495777c6a9195cada2777525c4f8ca4b2ff6f9b20'
CONDITIONS = {
    'intact': (),
    'remove-tool-protocol': ('tool-invoke-protocol',),
    'remove-loading-rule': ('skill-usage-clarification',),
    'remove-both': ('tool-invoke-protocol', 'skill-usage-clarification'),
}


def prepare(source: Path, output: Path):
    original = verify_snapshot(source)
    if original['tree_sha256'] != SOURCE_HASH:
        raise ValueError('Expected publication all-case v78; refusing a different library')
    output.mkdir(parents=True, exist_ok=False)
    records = {}
    for condition, removed in CONDITIONS.items():
        with tempfile.TemporaryDirectory(prefix='tool-interface-') as temporary:
            tree = Path(temporary) / 'skills'
            shutil.copytree(source / 'skills', tree)
            for name in removed:
                shutil.rmtree(tree / name)
            manifest = snapshot(tree, output / condition)
        expected = {f: h for f, h in original['files'].items()
                    if f.split('/')[0] not in removed}
        if manifest['files'] != expected:
            raise ValueError('A retained skill changed')
        verify_snapshot(output / condition)
        records[condition] = {'removed_skills': list(removed), **manifest}
    provenance = {'source_tree_sha256': SOURCE_HASH, 'conditions': records}
    (output / 'intervention.json').write_text(json.dumps(provenance, indent=2) + '\n')
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.source, args.output)


if __name__ == '__main__':
    main()
