#!/usr/bin/env python3
"""Summarize completed, audited frozen-library interventions.

Run after controllers have completed. Keeps post-hoc probes separate from the
primary training/evaluation results; publishes no patient identifiers.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
from analyze_skill_mechanisms import case_metrics, read, summarize


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def state(row):
    return (
        "correct"
        if row["correct"]
        else ("failed" if row["status"] != "completed" else "wrong")
    )


def example_detail(path):
    """Retain diagnostic evidence, without the generated treatment text."""
    prediction = read(path / "prediction.json")
    try:
        diagnosis = json.loads(prediction["final_response"])["diagnosis"]
    except (json.JSONDecodeError, KeyError):
        diagnosis = None
    calls = []
    lipase = []
    for line in (path / "events.jsonl").open():
        event = json.loads(line)
        data = event.get("data", {})
        if event["type"] == "tool/call" and data["name"].startswith("mcp__clinical__"):
            calls.append({key: data[key] for key in ["step", "name", "arguments"]})
        elif event["type"] == "tool/result":
            for block in data.get("message", {}).get("content", []):
                for content in block.get("content", []):
                    try:
                        observation = json.loads(content.get("text", ""))
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(observation, dict):
                        continue
                    for test in observation.get("tests", []):
                        for result in test.get("results", []):
                            if result.get("test") == "Lipase":
                                lipase.append({"event_seq": event["seq"], **result})
    return {
        "diagnosis": diagnosis,
        "clinical_tool_calls": calls,
        "lipase_observations": lipase,
        "events_sha256": digest(path / "events.jsonl"),
    }


def collect(controls, snapshot_output, runs_root=None):
    result = {
        "scope": "Post-hoc reused-holdout sensitivity probes. One inference seed per condition; not independent generalization or a new training result. Runtime paths and concurrent request scheduling vary.",
        "groups": [],
    }
    for control in controls:
        if (control / "skipped.json").exists():
            result["groups"].append(
                {
                    "planned": read(control / "planned.json"),
                    "skipped": read(control / "skipped.json"),
                }
            )
            continue
        if not (control / "completed.json").exists():
            raise ValueError(f"Incomplete controller: {control}")
        protocol = read(control / "protocol.json")
        runs = read(control / "results.json")
        group = {
            "source_manifest": protocol["source_manifest"],
            "created_unix": protocol["created_unix"],
            "completed_unix": read(control / "completed.json")["completed_unix"],
            "conditions": [],
        }
        if (control / "path-amendment.json").exists():
            group["path_amendment"] = read(control / "path-amendment.json")
        source = protocol["source_manifest"]["files"]
        all_rows = []
        for run in runs:
            stage = control / run["condition"]
            path = Path(run["runtime"])
            if runs_root is not None:
                path = runs_root / path.name
            rows = [
                case_metrics(c)
                for c in sorted((path / "cases").glob("[0-9][0-9][0-9][0-9]"))
            ]
            assert len(rows) == 400 and [r["position"] for r in rows] == list(
                range(400)
            )
            assert run["audit"]["verified_cases"] == 400
            audit = read(path / "audit.json")
            assert digest(path / "audit.json") == run["audit"]["audit_sha256"]
            assert audit["verified_cases"] == audit["unique_sessions"] == 400
            assert audit["patient_overlap"] == audit["skill_changes"] == 0
            snapshot = run["snapshot"]
            expected = {
                k: v for k, v in source.items() if k.split("/")[0] not in run["removed"]
            }
            assert snapshot["files"] == expected
            for name, sha in snapshot["files"].items():
                assert (
                    digest(control / (run["condition"] + "-snapshot") / "skills" / name)
                    == sha
                )
            raw = read(path / "summary.json")
            metrics = summarize(rows)
            assert (
                raw["cases"] == 400
                and raw["correct"] == metrics["correct"]
                and raw["skill_changes"] == 0
            )
            manifest = read(path / "manifest.json")
            assert digest(path / "manifest.json") == raw["manifest_sha256"]
            assert audit["manifest_sha256"] == raw["manifest_sha256"]
            metrics["class_correct"] = {
                label: sum(r["correct"] for r in rows if r["label"] == label)
                for label in sorted({r["label"] for r in rows})
            }
            metrics["finish_reasons"] = dict(
                Counter(
                    str(r.get("error_type") or r["finish_reason"])
                    for r in rows
                    if r["status"] != "completed"
                )
            )
            info = {
                "condition": run["condition"],
                "removed": run["removed"],
                "snapshot_manifest": snapshot,
                "summary": metrics,
                "settings": read(path / "resolved_config.json"),
                "source_sha256": manifest["source_sha256"],
                "source_commit": manifest["source_commit"],
                "packages": manifest["packages"],
                "split_sha256": manifest["split_sha256"],
                "archive_sha256": manifest["archive_sha256"],
                "workers_per_endpoint": manifest["workers_per_endpoint"],
                "server_argv": read(stage / "server-process.json")["argv"],
                "manifest_sha256": digest(path / "manifest.json"),
                "audit_sha256": digest(path / "audit.json"),
                "summary_sha256": digest(path / "summary.json"),
                "verified_durable_cases": run["audit"]["verified_cases"],
                "timing": read(path / "timing.json"),
                "examples": [
                    {
                        k: r[k]
                        for k in [
                            "position",
                            "label",
                            "correct",
                            "prediction",
                            "status",
                            "finish_reason",
                            "loaded",
                            "repeat_loads",
                            "steps",
                            "input_tokens",
                            "unknown_tools",
                        ]
                    }
                    for r in rows
                    if r["position"] in [3, 21, 24, 79]
                ],
            }
            for example in info["examples"]:
                example.update(
                    example_detail(path / "cases" / f"{example['position']:04d}")
                )
            if run["removed"]:
                dest = snapshot_output / run["condition"]
                if dest.exists():
                    assert read(dest / "manifest.json") == snapshot
                else:
                    shutil.copytree(control / (run["condition"] + "-snapshot"), dest)
                for name, sha in snapshot["files"].items():
                    assert digest(dest / "skills" / name) == sha
                assert {
                    p.relative_to(dest / "skills").as_posix()
                    for p in (dest / "skills").rglob("*")
                    if p.is_file()
                } == set(snapshot["files"])
                info["published_snapshot"] = dest.as_posix()
            all_rows.append(rows)
            group["conditions"].append(info)
        reference = group["conditions"][0]
        for i, condition in enumerate(group["conditions"]):
            for key in [
                "settings",
                "source_sha256",
                "packages",
                "split_sha256",
                "archive_sha256",
                "workers_per_endpoint",
                "server_argv",
            ]:
                assert condition[key] == reference[key], f"Unmatched probe field {key}"
            assert condition["settings"]["agent"]["context_window"] == 16384
            condition["paired_transitions_from_intact"] = dict(
                Counter(
                    state(a) + "->" + state(b) for a, b in zip(all_rows[0], all_rows[i])
                )
            )
        result["groups"].append(group)
    return result


def main():
    if not __debug__:
        raise SystemExit(
            "Validation requires assertions; run without -O or PYTHONOPTIMIZE."
        )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controls", nargs="+", type=Path, required=True)
    parser.add_argument(
        "--runs-root", type=Path, help="Root of relocated expanded probe runs"
    )
    parser.add_argument(
        "--snapshot-output", type=Path, default=Path("results/skills/mechanism-probes")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("results/skill-mechanisms-probes.json")
    )
    args = parser.parse_args()
    args.snapshot_output.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            collect(args.controls, args.snapshot_output, args.runs_root), indent=2
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
