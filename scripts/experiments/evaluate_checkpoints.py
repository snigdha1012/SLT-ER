"""Evaluate distinct nonempty training checkpoints and reuse a recorded baseline."""

import argparse
import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.data.archive import sha256_file
from clinical_skill_loop.evaluation.artifacts import read_run
from clinical_skill_loop.experiments.config import load_config


def read(path):
    return json.loads(path.read_text())


def hardware(manifest):
    serving = manifest["serving"]
    servers = serving["servers"]
    return {"gpu_count": len({g for s in servers for g in s["gpu_ids"].split(',')}),
            "replicas": len(servers),
            "tensor_parallel_sizes": [int(s["argv"][s["argv"].index("--tensor-parallel-size") + 1]) for s in servers],
            "workers_per_endpoint": manifest["workers_per_endpoint"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("training", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, default=Path("data/splits/pilot-seed42.json"))
    parser.add_argument("--config", type=Path, default=Path("configs/learning.toml"))
    parser.add_argument("--versions", nargs="+", type=int, required=True,
                        help="Two or three representative nonempty versions, in chronological order")
    parser.add_argument("--baseline-run", type=Path, required=True)
    parser.add_argument("--serving-manifest", type=Path, required=True)
    parser.add_argument("--endpoints", nargs="+", required=True)
    parser.add_argument("--workers-per-endpoint", type=int, default=4)
    args = parser.parse_args()
    training = args.training.resolve()
    manifest = read(training / "manifest.json")
    audit = read(training / "audit.json")
    summary = read(training / "summary.json")
    if audit["verified_training_cases"] != 100 or summary["training_cases"] != 100:
        parser.error("Complete and audit all 100 training cases before evaluating holdouts")
    if audit["manifest_sha256"] != sha256_file(training / "manifest.json"):
        parser.error("Training audit does not match its manifest")
    config = load_config(args.config)
    if asdict(config.agent) != manifest["settings"] or config.prompt_template != (training / "solve-prompt.md").read_text():
        parser.error("Evaluation configuration must match the training solver")
    baseline, baseline_summary, baseline_timing = read_run(args.baseline_run)
    serving = read(args.serving_manifest)
    if not (baseline["settings"] == manifest["settings"] and baseline["model_revision"] == manifest["model_revision"] == config.model_revision):
        parser.error("Model and solve settings must match the existing baseline")
    if baseline["split_sha256"] != manifest["split_sha256"] or manifest["split_sha256"] != sha256_file(args.split):
        parser.error("All runs must use the same saved split")
    patch = read(args.baseline_run / "cases/0000/patch.yml")
    original_prompt = next(p["config"]["personaPrefix"] for p in patch if p.get("id") == "system-prompt")
    if (training / "solve-prompt.md").read_text().replace("{{max_steps}}", str(config.agent.max_steps)) != original_prompt:
        parser.error("Diagnosis prompt differs from the existing baseline")
    if serving["engine_seed"] != baseline["serving"].get("engine_seed", 0):
        parser.error("Serving engine seed differs from the selected baseline")
    if baseline["skills"] != "empty-frozen" or baseline["feedback"] != "none":
        parser.error("Select an empty-skill baseline without feedback")
    results = {"existing-empty-skill-baseline": {
        "run": str(args.baseline_run.resolve()), "accuracy": baseline_summary["accuracy"],
        "correct": baseline_summary["correct"], "cases": baseline_summary["cases"],
        "wall_seconds": baseline_timing["wall_seconds"], **hardware(baseline)}}
    if not 2 <= len(args.versions) <= 3 or args.versions != sorted(set(args.versions)) or args.versions[0] <= 0:
        parser.error("Select two or three distinct positive versions in chronological order")
    seed = serving["engine_seed"]
    evaluations = training / "evaluations" / f"seed-{seed}"
    evaluations.mkdir(parents=True, exist_ok=True)
    initial = verify_snapshot(training / "skills/v0")
    plan = [{"training_cases": 0, "version": 0, "tree_sha256": initial["tree_sha256"],
             "reuse": "existing-empty-skill-baseline"}]
    seen = {initial["tree_sha256"]: "existing-empty-skill-baseline"}
    steps = read(training / "steps.json")
    for version in args.versions:
        matches = [s for s in steps if s["version_after"] == version]
        if not matches:
            parser.error(f"Unknown skill version: v{version}")
        first = matches[0]
        digest = first["tree_sha256"]
        entry = {"training_cases": first["training_cases"], "version": version, "tree_sha256": digest}
        if digest in seen:
            entry["reuse"] = seen[digest]
        else:
            entry["evaluate"] = True
            seen[digest] = f"after-{first['training_cases']:03d}"
        plan.append(entry)
    for checkpoint in plan:
        if checkpoint.get("evaluate"):
            label = f"after-{checkpoint['training_cases']:03d}"
            output = evaluations / label
            library = training / "skills" / f"v{checkpoint['version']}"
            if verify_snapshot(library)["tree_sha256"] != checkpoint["tree_sha256"]:
                raise ValueError("Checkpoint skill contents changed")
            if not (output / "summary.json").exists():
                command = [sys.executable, "-m", "clinical_skill_loop.experiments.baseline", str(args.archive),
                           "--config", str(args.config), "--split", str(args.split), "--partition", "holdout",
                           "--skills-snapshot", str(library), "--serving-manifest", str(args.serving_manifest),
                           "--workers-per-endpoint", str(args.workers_per_endpoint), "--output", str(output),
                           "--endpoints", *args.endpoints]
                with (evaluations / f"{label}.log").open("a") as stream:
                    subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True)
            subprocess.run([sys.executable, "scripts/evaluation/audit.py", str(output), str(args.archive),
                            "--split", str(args.split)], check=True)
            saved, scored, timing = read_run(output)
            if saved.get("skill_manifest", {}).get("tree_sha256") != checkpoint["tree_sha256"]:
                raise ValueError("Existing evaluation uses a different library")
            results[label] = {"run": str(output), "accuracy": scored["accuracy"], "correct": scored["correct"],
                              "cases": scored["cases"], "wall_seconds": timing["wall_seconds"], **hardware(saved)}
        key = checkpoint.get("reuse", f"after-{checkpoint['training_cases']:03d}")
        checkpoint["result"] = results[key]
        (training / f"evaluation-seed{seed}.json").write_text(json.dumps(plan, indent=2) + "\n")
        print(json.dumps(checkpoint), flush=True)
    lines = ["# Skill checkpoint evaluation", "", "Same 400 holdouts; frozen libraries; no holdout feedback or updates.", "",
             "| Training cases | Skill version | Accuracy | Correct | Delta vs baseline | Seconds | GPUs | Replicas × TP | Workers/replica | Reused |",
             "| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |"]
    for checkpoint in plan:
        r = checkpoint["result"]
        delta = (r["accuracy"] - baseline_summary["accuracy"]) * 100
        lines.append(f"| {checkpoint['training_cases']} | v{checkpoint['version']} | {r['accuracy']:.2%} | "
                     f"{r['correct']}/{r['cases']} | {delta:+.2f} pp | {r['wall_seconds']:.1f} | {r['gpu_count']} | "
                     f"{r['replicas']} × {r['tensor_parallel_sizes']} | {r['workers_per_endpoint']} | {checkpoint.get('reuse', 'No')} |")
    lines.extend(["", f"[Machine-readable results and run paths](evaluation-seed{seed}.json)", "",
                  "One learning trajectory and one stochastic evaluation per distinct library. "
                  "Accuracy differences do not establish a reliable improvement without repeated learning runs.", ""])
    (training / f"evaluation-seed{seed}.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
