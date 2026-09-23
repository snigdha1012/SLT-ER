"""Immutable, hash-checked experience snapshots and exact dense retrieval."""

import hashlib
import json
import math
from pathlib import Path
from urllib.request import Request, urlopen

FIELDS = ('experience_pattern', 'test_ordering_experience', 'diagnostic_decision_experience')


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def parse_experience(text: str) -> dict:
    if text.strip().startswith('```json') and text.strip().endswith('```'):
        text = text.strip()[7:-3]
    value = json.loads(text)
    if not isinstance(value, dict) or set(value) != set(FIELDS):
        raise ValueError('Expected exactly the three experience fields')
    if any(not isinstance(value[k], str) or not value[k].strip() for k in FIELDS):
        raise ValueError('Experience fields must be nonempty strings')
    if len(json.dumps(value).encode()) > 12000:
        raise ValueError('Experience exceeds 12,000 bytes')
    return {k: value[k].strip() for k in FIELDS}


def snapshot(path: Path, entries: list, through_case: int, embedding: dict) -> dict:
    body = dict(schema_version=1, through_case=through_case, embedding=embedding, entries=entries)
    value = dict(body, sha256=digest(body))
    if path.exists():
        if json.loads(path.read_text()) != value:
            raise ValueError('Refusing to overwrite a different experience snapshot')
    else:
        write_json(path, value)
    return value


def load_snapshot(path: Path) -> dict:
    value = json.loads(path.read_text())
    body = {k: v for k, v in value.items() if k != 'sha256'}
    if digest(body) != value['sha256']:
        raise ValueError('Experience snapshot hash mismatch')
    positions = [e['training_case'] for e in value['entries']]
    if positions != sorted(set(positions)) or any(p < 1 or p > value['through_case'] for p in positions):
        raise ValueError('Invalid experience insertion order')
    for entry in value['entries']:
        parse_experience(json.dumps(entry['experience']))
        vector = entry['vector']
        if not vector or any(not isinstance(x, (float, int)) or not math.isfinite(x) for x in vector):
            raise ValueError('Invalid embedding vector')
        if abs(sum(x*x for x in vector) - 1) > 0.001:
            raise ValueError('Embedding must be normalized')
    return value


def embed(endpoint: str, text: str, expected: dict) -> list[float]:
    from urllib.parse import urlsplit
    url = urlsplit(endpoint)
    if url.scheme != 'http' or url.hostname not in {'127.0.0.1', 'localhost'}:
        raise ValueError('Embedding endpoint must be local')
    request = Request(endpoint.rstrip('/') + '/embed',
                      data=json.dumps({'text': text}).encode(), headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=120) as stream:
        result = json.load(stream)
    if result['embedding'] != expected:
        raise ValueError('Embedding service differs from frozen index configuration')
    return result['vector']


def search(value: dict, vector: list, k: int = 10) -> list:
    if not 1 <= k <= 10:
        raise ValueError('Retrieve between one and ten experiences')
    ranked = []
    for entry in value['entries']:
        if len(entry['vector']) != len(vector):
            raise ValueError('Embedding dimensions differ')
        similarity = sum(a*b for a, b in zip(vector, entry['vector']))
        ranked.append((similarity, entry))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]['training_case']))
    return [dict(training_case=e['training_case'], similarity=score, **e['experience'])
            for score, e in ranked[:k]]
