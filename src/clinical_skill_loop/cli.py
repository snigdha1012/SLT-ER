"""Explicit, small commands for the foundation phase."""

import argparse
import json
from collections import Counter
from pathlib import Path

from .data import CDMArchive, sha256_file
from .inference import smoke_test
from .splits import make_split
from .skills import snapshot


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Manifests must not silently overwrite an earlier experiment decision.
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit-data", help="Validate and summarize a local MIMIC-CDM ZIP")
    audit.add_argument("archive", type=Path)
    audit.add_argument("--output", type=Path)
    split = commands.add_parser("split", help="Write a patient-disjoint split manifest")
    split.add_argument("archive", type=Path)
    split.add_argument("--train", type=int, default=100)
    split.add_argument("--holdout", type=int, default=400)
    split.add_argument("--seed", type=int, default=42)
    split.add_argument("--output", type=Path, required=True)
    smoke = commands.add_parser("smoke-inference", help="Test a local server with synthetic text")
    smoke.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    smoke.add_argument("--model", default="Qwen/Qwen3.8-27B-FP8")
    skills = commands.add_parser("snapshot-skills", help="Copy a stopped agent's skill library")
    skills.add_argument("source", type=Path)
    skills.add_argument("destination", type=Path)
    args = parser.parse_args()
    if args.command == "audit-data":
        result = CDMArchive(args.archive).audit()
        if args.output:
            write_json(args.output, result)
    elif args.command == "split":
        result = make_split(CDMArchive(args.archive).index(), args.train, args.holdout, args.seed)
        result["archive_sha256"] = sha256_file(args.archive)
        write_json(args.output, result)
        result = {"manifest": str(args.output), "seed": args.seed,
                  "class_counts": {s: dict(Counter(c["pathology"] for c in result[s]))
                                   for s in ("train", "holdout")}}
    elif args.command == "snapshot-skills":
        result = snapshot(args.source, args.destination)
    else:
        result = smoke_test(args.base_url, args.model)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
