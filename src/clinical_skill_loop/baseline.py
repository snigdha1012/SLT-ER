"""Run a fixed split through independent Harness sessions and retain every outcome."""

import argparse
import importlib.metadata
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from .clinical import ObservationRepository
from .data import CDMArchive, sha256_file
from .evaluation import score_response, summarize
from .harness import HarnessSettings, run_case


def validate_split(archive: CDMArchive, split: dict) -> None:
    if sha256_file(archive.path) != split["archive_sha256"]:
        raise ValueError("Archive checksum differs from the saved split")
    index = {c.admission_id: c for c in archive.index()}
    patient_groups = []
    for name in ("train", "holdout"):
        patients = set()
        admissions = set()
        for case in split[name]:
            if asdict(index[case["admission_id"]]) != case:
                raise ValueError("Split metadata differs from the archive index")
            if case["patient_id"] in patients or case["admission_id"] in admissions:
                raise ValueError("Repeated patient or admission within a split")
            patients.add(case["patient_id"])
            admissions.add(case["admission_id"])
        patient_groups.append(patients)
    if patient_groups[0] & patient_groups[1]:
        raise ValueError("Train/holdout patient overlap")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, default=Path("data/splits/pilot-seed42.json"))
    parser.add_argument("--partition", choices=["train", "holdout"], required=True)
    parser.add_argument("--limit", type=int, help="Training smoke tests only; holdout always runs all 400")
    parser.add_argument("--endpoints", nargs="+", default=["http://127.0.0.1:8000/v1"])
    parser.add_argument("--workers-per-endpoint", type=int, default=1)
    parser.add_argument("--serving-manifest", type=Path, help="Required for the final holdout run")
    parser.add_argument("--model", default=HarnessSettings.model)
    parser.add_argument("--model-revision", help="Required when selecting another model")
    parser.add_argument("--reasoning-effort", choices=["low", "none"], default="low")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    split = json.loads(args.split.read_text())
    archive = CDMArchive(args.archive)
    validate_split(archive, split)
    cases = split[args.partition]
    if args.partition == "holdout" and (args.limit is not None or len(cases) != 400):
        parser.error("The baseline must include all 400 saved holdout cases")
    if args.partition == "holdout" and args.serving_manifest is None:
        parser.error("Record the serving environment before the holdout run")
    if args.limit is not None:
        if not 0 < args.limit <= len(cases):
            parser.error("Invalid training smoke-test limit")
        cases = cases[:args.limit]
    if len(args.endpoints) > 6 or len(set(args.endpoints)) != len(args.endpoints):
        parser.error("Use one to six distinct endpoints")
    if not 1 <= args.workers_per_endpoint <= 4:
        parser.error("Use one to four workers per endpoint")
    if args.model != HarnessSettings.model and not args.model_revision:
        parser.error("Pin --model-revision when selecting another model")
    settings = HarnessSettings(model=args.model,
                               reasoning_effort=None if args.reasoning_effort == "none" else args.reasoning_effort)
    source = Path(__file__).parent
    source_hashes = {str(p.relative_to(source)): sha256_file(p) for p in sorted(source.rglob("*"))
                     if p.is_file() and "__pycache__" not in p.parts}
    manifest = {"schema_version": 1, "partition": args.partition, "cases": cases,
                "split_sha256": sha256_file(args.split), "archive_sha256": split["archive_sha256"],
                "settings": asdict(settings), "endpoints": args.endpoints,
                "workers_per_endpoint": args.workers_per_endpoint,
                "model_revision": args.model_revision or "017b9c7af6b5689d5dd426a76e0bc077eb5ca20a",
                "source_sha256": source_hashes,
                "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                "packages": {p: importlib.metadata.version(p)
                             for p in ["deepseek-harness-sdk", "deepseek-harness-runtime-bin", "mcp"]},
                "metric": "single-final-JSON-primary-diagnosis-v2",
                "skills": "empty-frozen", "feedback": "none"}
    if args.serving_manifest:
        manifest["serving"] = json.loads(args.serving_manifest.read_text())
        manifest["serving_manifest_sha256"] = sha256_file(args.serving_manifest)
    args.output.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output / "manifest.json"
    if manifest_path.exists():
        if json.loads(manifest_path.read_text()) != manifest:
            raise ValueError("Resume configuration/source differs from the saved manifest")
    else:
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    repo = ObservationRepository(archive)

    def worker(endpoint, assigned):
        output = []
        for position, case in assigned:
            directory = args.output / "cases" / f"{position:04d}"
            prediction = directory / "prediction.json"
            if prediction.exists():
                result = json.loads(prediction.read_text())
            else:
                result = run_case(repo.get(case["admission_id"]), directory, endpoint, settings)
                result["position"] = position
                result["admission_id"] = case["admission_id"]
                result["expected_label"] = case["pathology"]
                result["score"] = score_response(result["final_response"], case["pathology"])
                if result["status"] != "completed":
                    result["score"]["correct"] = False
                prediction.write_text(json.dumps(result, indent=2) + "\n")
            output.append(result)
            # Progress deliberately omits diagnosis and accuracy during the run.
            print(json.dumps({"position": position, "status": result["status"],
                              "seconds": result["elapsed_seconds"], "steps": result["steps"]}), flush=True)
        return output

    assignments = args.endpoints * args.workers_per_endpoint
    with ThreadPoolExecutor(max_workers=len(assignments)) as pool:
        futures = [pool.submit(worker, endpoint, list(enumerate(cases))[i::len(assignments)])
                   for i, endpoint in enumerate(assignments)]
        results = sorted([r for future in futures for r in future.result()], key=lambda r: r["position"])
    if len(results) != len(cases) or len({r["session_id"] for r in results}) != len(cases):
        raise ValueError("Incomplete results or reused sessions")
    summary = summarize(results)
    summary["manifest_sha256"] = sha256_file(manifest_path)
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
