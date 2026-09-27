"""Compare orchestrator-panel and single-turn holdout runs across engine seeds (aggregates only).

Usage: python scripts/evaluation/report_orchestrator.py RUNS_DIR [--output report.json]
RUNS_DIR holds <condition>-seed<N>/ baseline-runner outputs, e.g. orchestrator-seed0/ and
single-turn-seed0/. Every condition is compared with single-turn on the seeds both completed.
"""

import argparse
import json
import re
import statistics
from collections import Counter
from pathlib import Path

from clinical_skill_loop.orchestrator.costs import call_cost

OBSERVATION_TOOLS = ("physical_examination", "laboratory_tests", "imaging")


def case_metrics(case_dir: Path) -> dict:
    prediction = json.loads((case_dir / "prediction.json").read_text())
    calls = []
    for line in (case_dir / "events.jsonl").read_text().splitlines():
        event = json.loads(line)
        if event["type"] == "tool/call":
            try:
                arguments = json.loads(event["data"].get("arguments") or "{}")
            except json.JSONDecodeError:
                arguments = {}
            calls.append((event["data"]["name"].removeprefix("mcp__clinical__"), arguments))
    labs = [t for name, a in calls if name == "laboratory_tests" and isinstance(a, dict)
            for t in (a.get("tests") or []) if isinstance(t, str)]
    orchestrator = prediction.get("orchestrator", {})
    return {"correct": prediction["score"]["correct"], "label": prediction["expected_label"],
            "status": prediction["status"], "steps": prediction["steps"],
            "observation_calls": sum(name in OBSERVATION_TOOLS for name, _ in calls),
            "lab_tests_requested": len(labs), "distinct_lab_tests": len({t.lower() for t in labs}),
            "imaging_calls": sum(name == "imaging" for name, _ in calls),
            "estimated_cost_usd": sum(call_cost(name, a if isinstance(a, dict) else {}) for name, a in calls),
            "rounds": orchestrator.get("round_count"), "stop_reason": orchestrator.get("stop_reason"),
            "seconds": prediction["elapsed_seconds"], "tokens": prediction["usage"]["totalTokens"]}


def run_metrics(run: Path) -> dict:
    cases = [case_metrics(d) for d in sorted((run / "cases").iterdir()) if (d / "prediction.json").exists()]
    n = len(cases)
    mean = lambda key: sum(c[key] for c in cases) / n
    by_class = {}
    for label in sorted({c["label"] for c in cases}):
        rows = [c for c in cases if c["label"] == label]
        by_class[label] = sum(c["correct"] for c in rows) / len(rows)
    out = {"cases": n, "complete": (run / "summary.json").exists(), "accuracy": mean("correct"),
           "macro_accuracy": sum(by_class.values()) / len(by_class), "by_class": by_class,
           "statuses": dict(Counter(c["status"] for c in cases))}
    for key in ("steps", "observation_calls", "lab_tests_requested", "distinct_lab_tests",
                "imaging_calls", "estimated_cost_usd", "seconds", "tokens"):
        out["mean_" + key] = mean(key)
    rounds = [c["rounds"] for c in cases if c["rounds"] is not None]
    if rounds:
        out["mean_rounds"] = sum(rounds) / len(rounds)
        out["stop_reasons"] = dict(Counter(c["stop_reason"] for c in cases))
    return out


def spread(values: list[float]) -> dict:
    return {"mean": statistics.fmean(values), "sd": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values), "max": max(values), "n": len(values)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    runs = {}
    for path in sorted(args.runs.glob("*-seed*")):
        match = re.fullmatch(r"([a-z0-9-]+)-seed(\d+)", path.name)
        if match and (path / "cases").is_dir():
            runs.setdefault(match[1], {})[int(match[2])] = run_metrics(path)
    report = {"per_seed": runs, "across_complete_seeds": {}}
    for condition, seeds in runs.items():
        complete = {s: m for s, m in seeds.items() if m["complete"]}
        if complete:
            report["across_complete_seeds"][condition] = {
                key: spread([m[key] for m in complete.values()])
                for key in ("accuracy", "macro_accuracy", "mean_steps", "mean_observation_calls",
                            "mean_lab_tests_requested", "mean_imaging_calls", "mean_estimated_cost_usd",
                            "mean_seconds") + (("mean_rounds",) if "mean_rounds" in next(iter(complete.values())) else ())}
    report["paired_accuracy_difference_vs_single_turn"] = {}
    for condition in runs:
        if condition == "single-turn":
            continue
        paired = [s for s in sorted(set(runs[condition]) & set(runs.get("single-turn", {})))
                  if runs[condition][s]["complete"] and runs["single-turn"][s]["complete"]]
        if paired:
            report["paired_accuracy_difference_vs_single_turn"][condition] = spread(
                [runs[condition][s]["accuracy"] - runs["single-turn"][s]["accuracy"] for s in paired])
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
