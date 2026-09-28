#!/usr/bin/env python3
"""Extract descriptive skill use and execution metrics without modifying runs.

Public output contains case positions, not patient identifiers or clinical text.
Successful loads require a matching tool response containing skill_content.
Usage tokens are cumulative across model calls, not maximum context length.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics

RUNS = {
    "R01-GT": "moe-self-64k-seed1",
    "R01-binary": "moe-score-only-seed1",
    "R02-GT": "moe-feedback-gold-r02-trainseed2-ctx64k",
    "R02-binary": "moe-feedback-correctness-only-r02-trainseed2-ctx64k",
}


def read(p):
    return json.loads(p.read_text())


def case_metrics(p):
    r = read(p / "prediction.json")
    last_usage = {}
    calls = {}
    loaded = []
    initial_loads = []
    unknown = []
    imaging = []
    for line in (p / "events.jsonl").open():
        e = json.loads(line)
        d = e.get("data", {})
        if e["type"] == "assistant/message":
            last_usage = d.get("usage", {})
        if e["type"] == "tool/call":
            calls[d["callId"]] = d
            if d["name"] == "mcp__clinical__imaging":
                imaging.append(d["arguments"])
        elif e["type"] == "tool/result":
            msg = d.get("message", {})
            call = calls.get(msg.get("source", {}).get("callId"), {})
            text = json.dumps(msg.get("content", []))
            if call.get("name") == "skill" and "<skill_content " in text:
                arg = call.get("arguments", "{}")
                arg = json.loads(arg) if isinstance(arg, str) else arg
                loaded.append(arg.get("name", "?"))
                if call.get("step") == 1:
                    initial_loads.append(arg.get("name", "?"))
            if d.get("error", {}).get("code") == "UNKNOWN_TOOL":
                unknown.append(call.get("name", "?"))
    return {
        "position": r["position"],
        "label": r["expected_label"],
        "correct": r["score"]["correct"],
        "prediction": r["score"]["predicted_label"],
        "valid_format": r["score"]["valid_format"],
        "strict_format": r["score"].get("strict_format", False),
        "status": r["status"],
        "finish_reason": r["finish_reason"],
        "error_type": r.get("error_type"),
        "last_input_tokens": last_usage.get("inputTokens"),
        "last_output_tokens": last_usage.get("outputTokens"),
        "steps": r["steps"],
        "input_tokens": r.get("usage", {}).get("inputTokens", 0),
        "output_tokens": r.get("usage", {}).get("outputTokens", 0),
        "elapsed_seconds": r["elapsed_seconds"],
        "skill_calls": r.get("tool_calls", {}).get("skill", 0),
        "loaded": loaded,
        "first_step_unique_loads": len(set(initial_loads)),
        "unique_loads": len(set(loaded)),
        "repeat_loads": len(loaded) - len(set(loaded)),
        "unknown_tools": unknown,
        "imaging_calls": len(imaging),
        "repeat_imaging_calls": len(imaging) - len(set(imaging)),
    }


def summarize(rows):
    return {
        "cases": len(rows),
        "correct": sum(r["correct"] for r in rows),
        "failed": sum(r["status"] != "completed" for r in rows),
        "with_successful_skill_load": sum(bool(r["loaded"]) for r in rows),
        "with_12_first_step_loads": sum(
            r["first_step_unique_loads"] == 12 for r in rows
        ),
        "with_repeated_load": sum(r["repeat_loads"] > 0 for r in rows),
        "with_unknown_tool": sum(bool(r["unknown_tools"]) for r in rows),
        "with_repeated_imaging": sum(r["repeat_imaging_calls"] > 0 for r in rows),
        "mean_steps": statistics.mean(r["steps"] for r in rows),
        "mean_input_tokens": statistics.mean(r["input_tokens"] for r in rows),
        "mean_skill_loads": statistics.mean(len(r["loaded"]) for r in rows),
        "skill_load_cases": dict(Counter(s for r in rows for s in set(r["loaded"]))),
        "unknown_tool_calls": dict(
            Counter(s for r in rows for s in r["unknown_tools"])
        ),
    }


def baseline_reference(root):
    runs = []
    for seed in [0, 1]:
        p = root / f"local-empty-moe-seed{seed}-localdisk"
        rows = [
            read(c / "prediction.json")
            for c in sorted((p / "cases").glob("[0-9][0-9][0-9][0-9]"))
        ]
        assert len(rows) == 400
        labels = sorted({r["expected_label"] for r in rows})
        runs.append(
            {
                "seed": seed,
                "cases": 400,
                "correct": sum(r["score"]["correct"] for r in rows),
                "class_correct": {
                    label: sum(
                        r["score"]["correct"]
                        for r in rows
                        if r["expected_label"] == label
                    )
                    for label in labels
                },
                "class_cases": {
                    label: sum(r["expected_label"] == label for r in rows)
                    for label in labels
                },
                "manifest_sha256": hashlib.sha256(
                    (p / "manifest.json").read_bytes()
                ).hexdigest(),
            }
        )
    return runs


def extract(root):
    out = {
        "schema_version": 1,
        "notes": [
            "Post hoc descriptive analysis; load does not prove reasoning or causal benefit.",
            "Repeated holdout patients and inference seeds are not independent training replications.",
            "Input/output tokens are summed over model calls.",
        ],
        "runs": {},
    }
    for arm, name in RUNS.items():
        p = root / name
        steps = read(p / "steps.json")[:250]
        versions = {}
        growth = []
        for s in steps:
            v = s["version_after"]
            if v not in versions:
                q = p / "skills" / f"v{v}"
                m = read(q / "manifest.json")
                files = {n: (q / "skills" / n).read_text() for n in m["files"]}
                assert all(
                    hashlib.sha256((q / "skills" / n).read_bytes()).hexdigest() == sha
                    for n, sha in m["files"].items()
                )
                versions[v] = {
                    "version": v,
                    "created_after": (
                        next(
                            (
                                t["training_cases"]
                                for t in steps
                                if t["version_after"] == v
                            ),
                            0,
                        )
                        if v
                        else 0
                    ),
                    "hash": m["tree_sha256"],
                    "count": len(files),
                    "bytes": sum(len(x.encode()) for x in files.values()),
                    "skills": {
                        n.split("/")[0]: {"sha256": m["files"][n], "text": txt}
                        for n, txt in files.items()
                    },
                }
            vr = versions[v]
            growth.append({**s, "skill_count": vr["count"], "skill_bytes": vr["bytes"]})
        evaluations = {}
        for n in [50, 100, 150, 250]:
            for seed in [0, 1]:
                ep = p / "evaluations" / f"after-{n:04d}-seed{seed}"
                rows = [
                    case_metrics(c)
                    for c in sorted((ep / "cases").glob("[0-9][0-9][0-9][0-9]"))
                ]
                assert len(rows) == 400
                evaluations[f"{n}-{seed}"] = {
                    "training_cases": n,
                    "seed": seed,
                    "version": steps[n - 1]["version_after"],
                    "summary": summarize(rows),
                    "cases": rows,
                    "manifest_sha256": hashlib.sha256(
                        (ep / "manifest.json").read_bytes()
                    ).hexdigest(),
                }
                print(
                    arm,
                    n,
                    seed,
                    evaluations[f"{n}-{seed}"]["summary"]["correct"],
                    flush=True,
                )
        out["runs"][arm] = {
            "run_name": name,
            "steps_sha256": hashlib.sha256((p / "steps.json").read_bytes()).hexdigest(),
            "growth": growth,
            "versions": list(versions.values()),
            "evaluations": evaluations,
        }
    out["baseline"] = baseline_reference(root)
    return out


def public_data(data):
    out = {
        "schema_version": 1,
        "notes": data["notes"],
        "baseline": data["baseline"],
        "runs": {},
    }
    for arm, d in data["runs"].items():
        ed = {}
        for key, e in d["evaluations"].items():
            rows = e["cases"]
            summary = dict(e["summary"])
            summary["completed_wrong"] = sum(
                r["status"] == "completed" and not r["correct"] for r in rows
            )
            summary["class_correct"] = {
                label: sum(r["correct"] for r in rows if r["label"] == label)
                for label in sorted({r["label"] for r in rows})
            }
            summary["prediction_by_true_label"] = {
                label: dict(
                    Counter(
                        (
                            "failed"
                            if r["status"] != "completed"
                            else (r["prediction"] or "other_or_invalid")
                        )
                        for r in rows
                        if r["label"] == label
                    )
                )
                for label in sorted({r["label"] for r in rows})
            }
            summary["token_limit_terminal_calls"] = [
                {
                    k: r[k]
                    for k in [
                        "position",
                        "last_input_tokens",
                        "last_output_tokens",
                        "steps",
                    ]
                }
                for r in rows
                if r["finish_reason"] == "max-tokens"
            ]
            summary["failed_with_repeated_load"] = sum(
                r["status"] != "completed" and r["repeat_loads"] > 0 for r in rows
            )
            summary["failed_with_unknown_tool"] = sum(
                r["status"] != "completed" and bool(r["unknown_tools"]) for r in rows
            )
            ed[key] = {k: v for k, v in e.items() if k not in ["cases", "summary"]}
            ed[key]["summary"] = summary
        transitions = {}
        for lo, hi in [(50, 100), (100, 150), (150, 250), (100, 250)]:
            counts = Counter()
            for seed in [0, 1]:
                for a, b in zip(
                    d["evaluations"][f"{lo}-{seed}"]["cases"],
                    d["evaluations"][f"{hi}-{seed}"]["cases"],
                ):
                    assert a["position"] == b["position"] and a["label"] == b["label"]
                    state = lambda r: (
                        "correct"
                        if r["correct"]
                        else ("failed" if r["status"] != "completed" else "wrong")
                    )
                    counts[state(a) + "->" + state(b)] += 1
            transitions[f"{lo}-{hi}"] = dict(counts)
        versions = [
            {
                **{k: v for k, v in v.items() if k != "skills"},
                "skills": {n: {"sha256": s["sha256"]} for n, s in v["skills"].items()},
            }
            for v in d["versions"]
        ]
        out["runs"][arm] = {
            "run_name": d["run_name"],
            "steps_sha256": d.get("steps_sha256"),
            "growth": d["growth"],
            "versions": versions,
            "evaluations": ed,
            "transitions": transitions,
        }
    return out


def main():
    if not __debug__:
        raise SystemExit(
            "Validation requires assertions; run without -O or PYTHONOPTIMIZE."
        )
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-root", type=Path)
    ap.add_argument("--cached-full-data", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--full-output", type=Path)
    a = ap.parse_args()
    if not a.cached_full_data and not a.runs_root:
        ap.error("Provide --runs-root or --cached-full-data")
    data = read(a.cached_full_data) if a.cached_full_data else extract(a.runs_root)
    if a.full_output:
        a.full_output.write_text(json.dumps(data, indent=2) + "\n")
    a.output.write_text(json.dumps(public_data(data), indent=2) + "\n")


if __name__ == "__main__":
    main()
