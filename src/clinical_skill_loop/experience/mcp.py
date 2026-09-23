"""Read-only retrieval from the snapshot available before this diagnosis."""
import argparse
import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from .store import embed, load_snapshot, search


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--embedding-endpoint', required=True)
    parser.add_argument('--log', type=Path, required=True)
    args = parser.parse_args()
    library = load_snapshot(args.snapshot)
    server = FastMCP('case-experience')

    @server.tool()
    def search_experience(query: str) -> dict:
        """Find up to ten similar past training experiences. Describe the current
        symptoms and observed findings, not just a disease name. These are past
        cases, not findings in the current patient. The library is read-only.
        """
        if not query.strip() or len(query) > 6000:
            raise ValueError('Provide a clinical query of 1 to 6,000 characters')
        results = search(library, embed(args.embedding_endpoint, query, library['embedding'])) if library['entries'] else []
        response = dict(snapshot_sha256=library['sha256'], through_case=library['through_case'], results=results)
        with args.log.open('a') as stream:
            stream.write(json.dumps(dict(query=query, **response)) + '\n')
        return response

    server.run(transport='stdio')


if __name__ == '__main__':
    main()
