"""Sequential training: solve, score, reflect, validate, publish, then next case."""

import argparse
import hashlib
import importlib.metadata
import json
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

from ..agent.harness import run_case
from ..agent.skills import snapshot, verify_snapshot
from ..agent.tools import ObservationRepository
from ..data.archive import CDMArchive, sha256_file
from ..data.validation import validate_split
from ..evaluation.diagnosis import score_response, summarize
from ..learning.feedback import evidence_was_read, trajectory
from ..learning.library import publish
from ..learning.reflection import reflect
from ..learning.report import write_index, write_diff, write_training_summary
from .config import load_config


def write_json(path: Path, value) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def checkpoint_plan(steps: list[dict], initial_hash: str, cutoffs: list[int]) -> list[dict]:
    """Evaluate each distinct nonempty library once; reuse the existing baseline."""
    seen = {initial_hash: "existing-empty-skill-baseline"}
    checkpoints = []
    for cutoff in cutoffs:
        record = {"training_cases": cutoff, "version": 0, "tree_sha256": initial_hash} if cutoff == 0 else {
            "training_cases": cutoff, "version": steps[cutoff - 1]["version_after"],
            "tree_sha256": steps[cutoff - 1]["tree_sha256"]}
        digest = record["tree_sha256"]
        if digest in seen:
            record["reuse"] = seen[digest]
        else:
            record["evaluate"] = True
            seen[digest] = f"after-{cutoff:03d}"
        checkpoints.append(record)
    return checkpoints


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, default=Path("data/splits/pilot-seed42.json"))
    parser.add_argument("--config", type=Path, default=Path("configs/learning.toml"))
    parser.add_argument("--feedback-config", type=Path, default=Path("configs/feedback.toml"))
    parser.add_argument("--endpoint", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--serving-manifest", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="Pilot only; omit for all training cases")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    solve, feedback = load_config(args.config), load_config(args.feedback_config)
    if (solve.agent.model, solve.model_revision) != (feedback.agent.model, feedback.model_revision):
        parser.error("This condition uses the same frozen model for solving and reflection")
    split = json.loads(args.split.read_text())
    archive = CDMArchive(args.archive)
    validate_split(archive, split)
    cases = split["train"]
    if args.limit is not None:
        if not 1 <= args.limit <= len(cases):
            parser.error("Invalid training limit")
        cases = cases[:args.limit]
    root = args.output.resolve()
    if (root / "manifest.json").exists():
        parser.error("Use a new run directory; interrupted runs remain intact for inspection")
    root.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parents[1]
    manifest = {"schema_version": 1, "experiment": "sequential-skill-learning", "partition": "train",
                "cases": cases, "feedback": "score-gold-trajectory", "history": "all-completed-training-cases",
                "settings": asdict(solve.agent), "reflection_settings": asdict(feedback.agent),
                "model_revision": solve.model_revision, "endpoint": args.endpoint,
                "prompt_sha256": hashlib.sha256(solve.prompt_template.encode()).hexdigest(),
                "reflection_prompt_sha256": hashlib.sha256(feedback.prompt_template.encode()).hexdigest(),
                "config_sha256": sha256_file(args.config), "feedback_config_sha256": sha256_file(args.feedback_config),
                "packages": {p: importlib.metadata.version(p)
                             for p in ["deepseek-harness-sdk", "deepseek-harness-runtime-bin", "mcp"]},
                "archive_sha256": split["archive_sha256"], "split_sha256": sha256_file(args.split),
                "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                "source_sha256": {str(p.relative_to(source)): sha256_file(p) for p in sorted(source.rglob("*"))
                                  if p.is_file() and "__pycache__" not in p.parts},
                "serving": json.loads(args.serving_manifest.read_text()),
                "metric": "single-final-JSON-primary-diagnosis-v2", "started_unix": time.time()}
    write_json(root / "manifest.json", manifest)
    (root / "solve-prompt.md").write_text(solve.prompt_template)
    (root / "reflection-prompt.md").write_text(feedback.prompt_template)
    (root / "config.toml").write_bytes(args.config.read_bytes())
    (root / "feedback.toml").write_bytes(args.feedback_config.read_bytes())
    empty = root / "empty-skills"
    empty.mkdir()
    versions = root / "skills"
    initial = snapshot(empty, versions / "v0")
    version, steps, predictions, completed = 0, [], [], []
    repository = ObservationRepository(archive)
    started = time.monotonic()
    for position, case in enumerate(cases):
        step_start = time.monotonic()
        step_root = root / "steps" / f"{position:04d}"
        library = versions / f"v{version}" / "skills"
        directory = step_root / "solve"
        result = run_case(repository.get(case["admission_id"]), directory, args.endpoint,
                          solve.agent, solve.prompt_template, skill_source=library)
        result.update(position=position, admission_id=case["admission_id"], expected_label=case["pathology"])
        result["score"] = score_response(result["final_response"], case["pathology"])
        if result["status"] != "completed":
            result["score"]["correct"] = False
        write_json(directory / "prediction.json", result)
        text = trajectory(directory)
        (directory / "trajectory.json").write_text(text, encoding="utf-8")
        completed.append(directory)
        predictions.append(result)
        record = {"position": position, "training_cases": position + 1, "version_before": version,
                  "correct": result["score"]["correct"], "solve_status": result["status"]}
        reflection = reflect(step_root / "reflection", args.endpoint, feedback.agent,
                             feedback.prompt_template, completed, library)
        record["reflection_status"] = reflection["status"]
        try:
            if reflection["status"] != "completed":
                raise ValueError("Reflection did not complete")
            if not evidence_was_read(step_root / "reflection/access.jsonl", position, len(text)):
                raise ValueError("Reflection did not read the complete current trajectory and library")
            selected_path = step_root / "reflection/selected.json"
            if not selected_path.exists():
                raise ValueError("No validated proposal submitted through submit_skills")
            selected = json.loads(selected_path.read_text())
            attempt = step_root / "reflection/attempts" / selected["validation_id"]
            skill_manifest = verify_snapshot(attempt / "snapshot")
            if skill_manifest["tree_sha256"] != selected["tree_sha256"]:
                raise ValueError("Submitted skill snapshot changed")
            proposal = json.loads((attempt / "proposal.json").read_text())
            write_json(step_root / "proposal.json", proposal)
            record["validation_id"] = selected["validation_id"]
            record["validation_attempts"] = len(list((step_root / "reflection/attempts").iterdir()))
            version, skill_manifest = publish(attempt / "snapshot/skills", versions, version)
            record["update_status"] = "accepted" if version != record["version_before"] else "unchanged"
        except (ValueError, TypeError) as exc:
            record.update(update_status="rejected", rejection_reason=str(exc))
            skill_manifest = json.loads((versions / f"v{version}/manifest.json").read_text())
        record.update(version_after=version, tree_sha256=skill_manifest["tree_sha256"],
                      elapsed_seconds=round(time.monotonic() - step_start, 3))
        write_diff(library, versions / f"v{version}/skills", step_root / "skills.diff")
        steps.append(record)
        write_json(step_root / "step.json", record)
        write_json(root / "steps.json", steps)
        write_index(root, steps)
        print(json.dumps(record), flush=True)
    cutoffs = [n for n in [0, 10, 25, 50, 100] if n <= len(cases)]
    if args.limit and len(cases) not in cutoffs:
        cutoffs.append(len(cases))
    write_json(root / "checkpoints.json", checkpoint_plan(steps, initial["tree_sha256"], cutoffs))
    summary = summarize(predictions)
    summary.update(training_cases=len(cases), skill_versions=version,
                   accepted_updates=sum(s["update_status"] == "accepted" for s in steps),
                   rejected_updates=sum(s["update_status"] == "rejected" for s in steps),
                   elapsed_seconds=round(time.monotonic() - started, 3), finished_unix=time.time())
    write_json(root / "summary.json", summary)
    write_training_summary(root, steps, summary)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
