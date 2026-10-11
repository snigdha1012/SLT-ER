"""Report operational progress without printing clinical records or identifiers."""
import argparse
from collections import Counter
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    root = parser.parse_args().run
    for step in sorted((root / 'steps').glob('*')):
        for phase in ['solve', 'teacher', 'reflection']:
            folder = step / phase
            if not folder.exists():
                continue
            record = {'step': step.name, 'phase': phase}
            if (folder / 'result.json').exists():
                result = json.loads((folder / 'result.json').read_text())
                record.update({k:result.get(k) for k in ['status', 'elapsed_seconds', 'tool_calls', 'error', 'error_type']})
            else:
                events = []
                for line in (folder / 'events.jsonl').read_text().splitlines() if (folder / 'events.jsonl').exists() else []:
                    try:
                        events.append(json.loads(line))
                    except ValueError:
                        pass
                record['tool_calls'] = dict(Counter(e['data']['name'] for e in events if e['type'] == 'tool/call'))
                record['last_event'] = events[-1]['type'] if events else None
            if (folder / 'access.jsonl').exists():
                access = [json.loads(line) for line in (folder / 'access.jsonl').read_text().splitlines()]
                record['last_access'] = access[-1] if access else None
            print(json.dumps(record), flush=True)


if __name__ == '__main__':
    main()
