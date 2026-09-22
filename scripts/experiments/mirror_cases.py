"""Mirror completed baseline cases and verify archived bytes against their audit."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.experiments.mirror_learning import digest, write


def mirror(source, destination):
    source, destination = Path(source), Path(destination)
    if not (source / 'manifest.json').exists():
        return
    if source.resolve() == destination.resolve():
        raise ValueError('Runtime and durable storage must be separate')
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / 'manifest.json').exists() and digest(source / 'manifest.json') != digest(destination / 'manifest.json'):
        raise ValueError('Destination belongs to a different run manifest')
    index_path = destination / 'archive-index.json'
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    pending = [p.parent for p in sorted((source / 'cases').glob('*/prediction.json'))
               if str(p.parent.relative_to(source)) not in index]
    def pack(directory):
        relative = str(directory.relative_to(source))
        archive = destination / 'archives' / f'{directory.name}.tar.gz'
        archive.parent.mkdir(exist_ok=True)
        local = source / f'.mirror-case-{directory.name}.tar.gz'
        # Numeric owners avoid per-file NSS/group lookups on large HPC account databases.
        subprocess.run(['tar', '--numeric-owner', '-I', 'gzip -1', '-cf', str(local),
                        '-C', str(directory), '.'], check=True)
        expected = digest(local)
        temporary = archive.with_suffix('.gz.tmp')
        shutil.copyfile(local, temporary)
        if digest(temporary) != expected:
            raise RuntimeError(f'Archive copy failed verification: {relative}')
        temporary.replace(archive)
        local.unlink()
        return relative, {'archive': str(archive.relative_to(destination)),
                          'relative_directory': relative, 'sha256': expected}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for relative, record in pool.map(pack, pending):
            index[relative] = record
            write(index_path, index)
    for path in source.iterdir():
        if (not path.is_file() or path.name.startswith('.') or path.suffix == '.tmp'
                or path.name in {'archive-index.json', 'archive-verification.json', 'storage.json'}):
            continue
        target = destination / path.name
        if target.exists() and (target.stat().st_size, target.stat().st_mtime_ns) == (path.stat().st_size, path.stat().st_mtime_ns):
            continue
        temporary = target.with_name(path.name + '.copy-tmp')
        shutil.copy2(path, temporary)
        temporary.replace(target)
    write(destination / 'storage.json', {'runtime_root': str(source),
        'completed_cases': len(index), 'mirrored_unix': time.time(),
        'restore': 'Verify archive hashes, extract each archive under relative_directory, and retain root metadata.'})


def verify(destination):
    destination = Path(destination)
    audit = json.loads((destination / 'audit.json').read_text())
    index = json.loads((destination / 'archive-index.json').read_text())
    if audit['manifest_sha256'] != digest(destination / 'manifest.json'):
        raise ValueError('Audit belongs to a different manifest')
    grouped = {}
    for relative, expected in audit['artifact_sha256'].items():
        parts = Path(relative).parts
        if len(parts) < 3 or parts[0] != 'cases' or '..' in parts:
            raise ValueError('Unexpected audited case path')
        directory = '/'.join(parts[:2])
        grouped.setdefault(directory, {})['./' + '/'.join(parts[2:])] = expected
    if set(grouped) != set(index) or len(index) != audit['verified_cases']:
        raise ValueError('Archive index does not cover exactly the audited cases')
    verified = 0
    for relative, record in index.items():
        archive = destination / record['archive']
        if not archive.resolve().is_relative_to(destination.resolve()):
            raise ValueError('Archive path leaves durable storage')
        if digest(archive) != record['sha256']:
            raise ValueError(f'Archive bytes changed: {relative}')
        with tarfile.open(archive) as stream:
            for name, expected in grouped[relative].items():
                with stream.extractfile(name) as member:
                    if hashlib.file_digest(member, 'sha256').hexdigest() != expected:
                        raise ValueError(f'Audited file changed: {relative}/{name}')
                verified += 1
    report = {'verified_cases': len(index), 'verified_files': verified,
              'audit_sha256': digest(destination / 'audit.json'), 'verified_unix': time.time()}
    write(destination / 'archive-verification.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--destination', type=Path, required=True)
    parser.add_argument('--process-record', type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.process_record:
        if not args.source:
            parser.error('--process-record requires --source')
        from scripts.experiments.stronger_editor_window import live
        record = json.loads(args.process_record.read_text())
        while live(record):
            mirror(args.source, args.destination)
            time.sleep(10)
    if args.source:
        mirror(args.source, args.destination)
    if args.verify:
        print(json.dumps(verify(args.destination)))
    elif not args.source:
        parser.error('Specify --source or --verify')


if __name__ == '__main__':
    main()
