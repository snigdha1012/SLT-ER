"""Compare the two publication policies using eight audited, expanded evaluations.

Run with python -m scripts.evaluation.collect_publication_comparison.
Output contains aggregate results and provenance, not patient identifiers.
"""

import argparse
import hashlib
import json
from pathlib import Path

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.evaluation.diagnosis import summarize
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.report_publication_policy import report as training_report


ARMS = {"all-cases": "correct_only_all_cases_seed3",
        "correct-cases": "correct_only_publish_after_correct_seed3"}


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(root, audit, relative):
    path = root / relative
    if digest(path) != audit["artifact_sha256"].get(relative):
        raise ValueError(f"Artifact changed or absent from audit: {path}")
    return read(path)


def evaluation(root, seed, library):
    manifest, audit, summary = [read(root / n) for n in ("manifest.json", "audit.json", "summary.json")]
    if not (audit["manifest_sha256"] == summary["manifest_sha256"] == digest(root / "manifest.json")):
        raise ValueError("Evaluation manifest mismatch")
    if not (audit["verified_cases"] == audit["unique_sessions"] == len(manifest["cases"]) == 400):
        raise ValueError("Evaluation must cover 400 audited patients")
    if any(audit[k] for k in ("patient_overlap", "skill_changes", "unexpected_tool_catalogs")):
        raise ValueError("Evaluation isolation audit failed")
    if manifest["partition"] != "holdout" or manifest["feedback"] != "none":
        raise ValueError("Expected frozen holdout evaluation")
    if manifest["serving"]["engine_seed"] != seed or manifest["skill_manifest"] != library:
        raise ValueError("Evaluation used the wrong seed or library")
    predictions, rows = [], []
    for i, case in enumerate(manifest["cases"]):
        p = verified(root, audit, f"cases/{i:04d}/prediction.json")
        if (p["position"], p["admission_id"], p["expected_label"]) != (i, case["admission_id"], case["pathology"]):
            raise ValueError("Evaluation patient order mismatch")
        if p["score"]["correct"] and p["status"] != "completed":
            raise ValueError("Unfinished case counted correct")
        predictions.append(p)
        rows.append({"position": i, "label": p["expected_label"],
                     "correct": p["score"]["correct"], "status": p["status"]})
    if any(summary.get(k) != v for k, v in summarize(predictions).items()):
        raise ValueError("Evaluation summary differs from audited predictions")
    return manifest, rows, {"seed": seed, "summary": summary,
                            "manifest_sha256": digest(root / "manifest.json"),
                            "audit_sha256": digest(root / "audit.json")}


def collect(runs):
    output = {"training": {}, "checkpoints": {}, "interpretation":
              "One learning trajectory per policy; paired intervals cover patient sampling "
              "for these frozen libraries, not variation across independent learning runs."}
    reference_training = reference_eval = None
    groups = {cutoff: {arm: {} for arm in ARMS} for cutoff in (100, 250)}
    for arm, name in ARMS.items():
        root = runs / name
        manifest = read(root / "manifest.json")
        if manifest.get("publication_policy") != {"mode": arm} or "update_gate" in manifest:
            raise ValueError("Wrong training publication policy")
        if manifest["feedback"] != "score-only-trajectory" or manifest["serving"]["engine_seed"] != 3:
            raise ValueError("Training feedback or engine seed changed")
        if verify_snapshot(root / "skills/v0")["files"]:
            raise ValueError("Publication-policy trajectories must start empty")
        common = {k: manifest[k] for k in ("cases", "settings", "reflection_settings", "model_revision",
                  "reflection_model_revision", "prompt_sha256", "reflection_prompt_sha256", "source_sha256",
                  "archive_sha256", "split_sha256", "config_sha256", "feedback_config_sha256")}
        if reference_training is None:
            reference_training = common
        if common != reference_training:
            raise ValueError("Training settings, data or source differ between policies")
        output["training"][arm] = training_report(root, root / "checkpoints/after-0250/audit.json")
        if output["training"][arm]["audited_training_cases"] != 250:
            raise ValueError("Both arms must reach 250 audited cases")
        for cutoff in (100, 250):
            audit = read(root / f"checkpoints/after-{cutoff:04d}/audit.json")
            if audit["verified_training_cases"] != cutoff or audit["manifest_sha256"] != digest(root / "manifest.json"):
                raise ValueError("Checkpoint audit mismatch")
            step = verified(root, audit, f"steps/{cutoff - 1:04d}/step.json")
            library = verify_snapshot(root / f"skills/v{step['version_after']}")
            if library["tree_sha256"] != step["tree_sha256"]:
                raise ValueError("Wrong retained checkpoint library")
            cell = {"version": step["version_after"], "tree_sha256": library["tree_sha256"], "evaluations": []}
            output["checkpoints"].setdefault(str(cutoff), {})[arm] = cell
            for seed in (0, 1):
                m, rows, result = evaluation(runs / f"{name}_after{cutoff}_seed{seed}", seed, library)
                stable = {k: m[k] for k in ("cases", "split_sha256", "archive_sha256", "settings",
                          "model_revision", "prompt_sha256", "config_sha256", "source_sha256", "workers_per_endpoint")}
                if reference_eval is None:
                    reference_eval = stable
                if stable != reference_eval:
                    raise ValueError("Evaluation patients, budgets or source differ")
                if m["settings"] != manifest["settings"] or m["split_sha256"] != manifest["split_sha256"]:
                    raise ValueError("Evaluation differs from training diagnosis settings or split")
                groups[cutoff][arm][seed] = rows
                cell["evaluations"].append(result)
            cell["mean_accuracy_percent"] = 100 * sum(e["summary"]["accuracy"] for e in cell["evaluations"]) / 2
    for cutoff, cells in groups.items():
        output["checkpoints"][str(cutoff)]["correct_cases_minus_all_cases"] = paired_seeds(
            cells["all-cases"], cells["correct-cases"], repetitions=5000, bootstrap_seed=20261001)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = collect(args.runs)
    with args.output.open("x") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
