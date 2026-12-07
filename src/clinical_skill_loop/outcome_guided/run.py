"""Outcome-guided loop: student attempt -> expert feedback on its reasoning -> saved skill instruction."""

import argparse
import json
import time
from pathlib import Path

from ..data.archive import CDMArchive, sha256_file
from ..data.validation import validate_split
from ..agent.tools import ObservationRepository
from ..evaluation.diagnosis import score_response
from . import skill_store
from .expert import run_expert
from .student import run_student


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_case(case: dict, observations, args, rules: list[str], root: Path, learn: bool) -> dict:
    """One case. The reference label is read only by scoring and the expert, never the student."""
    root.mkdir(parents=True, exist_ok=False)
    attempt = run_student(observations, args.endpoint, args.model, skill_store.skills_text(rules),
                          max_steps=args.max_steps, max_tokens=args.max_tokens)
    score = score_response(attempt["final_response"], case["pathology"])
    write_json(root / "attempt.json", attempt)
    record = {"admission_id": case["admission_id"], "reference_diagnosis": case["pathology"], "score": score,
              "rules_before": len(rules), "tools_used": [c["tool"] for c in attempt["tool_calls"]]}
    if learn:
        feedback = run_expert(attempt, case["pathology"], score["correct"], args.endpoint, args.model)
        write_json(root / "feedback.json", feedback)
        updated = skill_store.add_rule(rules, feedback["reusable_instruction"])
        record.update(expert_verdict=feedback["verdict"], rule_added=updated != rules)
        rules[:] = updated
    record["rules_after"] = len(rules)
    write_json(root / "record.json", record)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, default=Path("splits/pilot-seed42.json"))
    parser.add_argument("--partition", choices=["train", "holdout"], default="train")
    parser.add_argument("--cases", type=int, default=1, help="Number of sequential cases")
    parser.add_argument("--start", type=int, default=0, help="Zero-based index of the first case")
    parser.add_argument("--endpoint", default="http://127.0.0.1:8005/v1")
    parser.add_argument("--model", default="Qwen/Qwen3-4B")
    parser.add_argument("--max-steps", type=int, default=12)
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--skills", type=Path, help="Initial skill directory containing rules.json")
    parser.add_argument("--allow-archive-rehash", action="store_true",
                        help="Accept a re-zipped archive whose outer SHA-256 differs from the split; inner member "
                             "checksums and every split admission are still verified")
    parser.add_argument("--no-learning", action="store_true", help="Frozen skills: no expert call, no update")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    split = json.loads(args.split.read_text())
    archive = CDMArchive(args.archive)
    outer_match = sha256_file(args.archive) == split["archive_sha256"]
    if not outer_match:
        if not args.allow_archive_rehash:
            parser.error("Archive checksum differs from the saved split; pass --allow-archive-rehash only for a re-zipped copy")
        archive.audit()  # raises unless every member matches the dataset's SHA256SUMS
    validate_split(archive, split, check_archive_hash=outer_match)
    cases = split[args.partition][args.start:args.start + args.cases]
    repository = ObservationRepository(archive)
    args.output.mkdir(parents=True, exist_ok=False)
    rules = skill_store.load_rules(args.skills / "rules.json") if args.skills else []
    write_json(args.output / "manifest.json", {
        "protocol": "outcome-guided-skill-v1", "fine_tuning": False, "model": args.model, "endpoint": args.endpoint,
        "partition": args.partition, "cases": [c["admission_id"] for c in cases], "learning": not args.no_learning,
        "archive_sha256": split["archive_sha256"], "archive_outer_sha256_matches": outer_match, "split_sha256": sha256_file(args.split),
        "initial_rules": rules, "started_unix": time.time()})
    records = []
    for index, case in enumerate(cases):
        record = run_case(case, repository.get(case["admission_id"]), args, rules,
                          args.output / "cases" / f"{args.start + index:04d}", not args.no_learning)
        records.append(record)
        skill_store.save(args.output / "library" / f"after-{index + 1:04d}", rules)
        print(json.dumps({k: record[k] for k in ("admission_id", "reference_diagnosis", "rules_after")}
                         | {"predicted": record["score"]["predicted_label"], "correct": record["score"]["correct"]}),
              flush=True)
    skill_store.save(args.output / "library" / "final", rules)
    write_json(args.output / "summary.json", {"cases": len(records),
               "correct": sum(r["score"]["correct"] for r in records), "final_rules": rules})


if __name__ == "__main__":
    main()
