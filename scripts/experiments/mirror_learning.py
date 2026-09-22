"""Archive committed learning steps and libraries from local disk to durable storage.

Extract each indexed archive into its ``relative_directory`` beneath a restored
run root. Copy the root metadata files unchanged. Archive hashes are checked on
both sides before the index is committed; normal experiment audits still apply.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def mirror(source, destination):
    source, destination = Path(source), Path(destination)
    if not (source / 'manifest.json').exists() or not (source / 'skills/v0/manifest.json').exists():
        return
    if source.resolve() == destination.resolve():
        raise ValueError('Runtime and durable storage must be separate directories')
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / 'manifest.json').exists() and digest(source / 'manifest.json') != digest(destination / 'manifest.json'):
        raise ValueError('Durable storage belongs to a different run manifest')
    index_path = destination / 'archive-index.json'
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    steps = sorted((source / 'steps').glob('*/step.json'))
    # A version may be published before its step is committed. Only referenced
    # versions are eligible for mirroring, so a crash cannot expose half a step.
    versions = {0}
    for step in steps:
        record = json.loads(step.read_text())
        versions.update([record['version_before'], record['version_after']])
    directories = [p.parent for p in steps]
    directories += [source / 'skills' / f'v{version}' for version in sorted(versions)]
    def pack(directory):
        relative = str(directory.relative_to(source))
        archive = destination / 'archives' / (relative.replace('/', '-') + '.tar.gz')
        archive.parent.mkdir(parents=True, exist_ok=True)
        local = source / ('.mirror-' + relative.replace('/', '-') + '.tar.gz')
        # Avoid repeated NSS group lookups on HPC hosts with large account files.
        subprocess.run(['tar', '--numeric-owner', '-I', 'gzip -1', '-cf', str(local),
                        '-C', str(directory), '.'], check=True)
        expected = digest(local)
        temporary = archive.with_suffix(archive.suffix + '.tmp')
        shutil.copyfile(local, temporary)
        if digest(temporary) != expected:
            raise RuntimeError(f'Archive copy verification failed: {relative}')
        temporary.replace(archive)
        local.unlink()
        return relative, {'archive': str(archive.relative_to(destination)),
                          'relative_directory': relative, 'sha256': expected,
                          'bytes': archive.stat().st_size}
    pending = [p for p in directories if str(p.relative_to(source)) not in index]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for relative, record in pool.map(pack, pending):
            index[relative] = record
            write(index_path, index)
    # Metadata uses atomic replacement; archives and their index are durable first.
    metadata = list(source.iterdir())
    for directory in ['checkpoints', 'restarts']:
        metadata.extend((source / directory).rglob('*'))
    for path in metadata:
        if (not path.is_file() or path.name.startswith('.') or path.suffix == '.tmp'
                or path.name in {'archive-index.json', 'archive-verification.json', 'storage.json'}):
            continue
        target = destination / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and (target.stat().st_size, target.stat().st_mtime_ns) == (path.stat().st_size, path.stat().st_mtime_ns):
            continue
        temporary = target.with_name(path.name + '.copy-tmp')
        shutil.copy2(path, temporary)
        temporary.replace(target)
    write(destination / 'storage.json', {
        'runtime_root': str(source), 'mirrored_unix': time.time(),
        'committed_steps': len(steps), 'archives': len(index),
        'restore': 'Verify archive-index.json hashes; extract each archive under its relative_directory; retain root metadata. Audit with --recorded-root set to runtime_root.'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--destination', type=Path, required=True)
    parser.add_argument('--process-record', type=Path)
    args = parser.parse_args()
    if args.process_record:
        from scripts.experiments.stronger_editor_window import live
        record = json.loads(args.process_record.read_text())
        while live(record):
            mirror(args.source, args.destination)
            time.sleep(10)
    mirror(args.source, args.destination)


if __name__ == '__main__':
    main()
