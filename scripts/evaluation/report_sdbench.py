"""Report benchmark runs as SDBench does: accuracy, mean cost per case, and the accuracy-cost Pareto
frontier. Costs come from each case's sdbench-log.jsonl ($300 per visit + CPT-priced tests).
Aggregates only. Usage:
  python scripts/evaluation/report_sdbench.py RUN [RUN ...] [--output report.json] [--plot pareto.png]
"""

import argparse
import json
import statistics
from pathlib import Path

SOURCES = ("record", "synthetic", "refused", "unavailable", "blocked", "over_budget")


def case_stats(case_dir: Path) -> dict:
    entries = [json.loads(line) for line in (case_dir / "sdbench-log.jsonl").read_text().splitlines()] \
        if (case_dir / "sdbench-log.jsonl").exists() else []
    tests = [e for e in entries if e["tool"] == "order_test" and e.get("kind") in ("lab", "imaging")]
    return {"cost": entries[-1]["spent_usd"] if entries else 0.0,
            "visits": entries[-1]["visits"] if entries else 0,
            "questions": sum(e["tool"] == "ask_question" for e in entries),
            "tests": len(tests),
            "tests_synthetic": sum(e["source"] == "synthetic" for e in tests),
            "answers_synthetic": sum(e["tool"] == "ask_question" and e["source"] == "synthetic" for e in entries),
            "refusals": sum(e["source"] in ("refused", "blocked", "over_budget") for e in entries),
            "errors": sum(str(e["source"]).startswith("error") for e in entries)}


def run_report(run: Path) -> dict:
    predictions = {json.loads(p.read_text())["position"]: (p.parent, json.loads(p.read_text()))
                   for p in (run / "cases").glob("*/prediction.json")}
    judge = json.loads((run / "judge.json").read_text())["scores"] if (run / "judge.json").exists() else None
    stats = [case_stats(d) for d, _ in predictions.values()]
    n = len(predictions)
    mean = lambda key: round(statistics.fmean(s[key] for s in stats), 2) if stats else None
    total_tests = sum(s["tests"] for s in stats)
    report = {"cases": n,
              "label_accuracy": round(100 * sum(p["score"]["correct"] for _, p in predictions.values()) / n, 1) if n else None,
              "judge_accuracy": round(100 * sum(judge[str(k)]["score"] >= 4 for k in predictions) / n, 1)
              if judge and n else None,
              "mean_cost_usd": mean("cost"), "mean_visits": mean("visits"), "mean_questions": mean("questions"),
              "mean_tests": mean("tests"),
              "synthetic_test_share": round(100 * sum(s["tests_synthetic"] for s in stats) / total_tests, 1)
              if total_tests else None,
              "synthetic_answers": sum(s["answers_synthetic"] for s in stats),
              "refusals": sum(s["refusals"] for s in stats), "gatekeeper_errors": sum(s["errors"] for s in stats),
              "statuses": {k: sum(p["status"] == k for _, p in predictions.values())
                           for k in {p["status"] for _, p in predictions.values()}}}
    manifest = json.loads((run / "manifest.json").read_text())
    report["variant"] = manifest.get("benchmark", {}).get("variant")
    report["inference"] = manifest.get("inference", "single-turn")
    return report


def pareto(points: dict[str, tuple[float, float]]) -> list[str]:
    """Runs no other run beats on both lower cost and higher accuracy."""
    return [a for a, (ca, aa) in points.items()
            if not any(cb <= ca and ab >= aa and (cb, ab) != (ca, aa) for b, (cb, ab) in points.items() if b != a)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    reports = {run.name: run_report(run) for run in args.runs}
    metric = "judge_accuracy" if all(r["judge_accuracy"] is not None for r in reports.values()) else "label_accuracy"
    points = {k: (r["mean_cost_usd"], r[metric]) for k, r in reports.items() if r["cases"]}
    result = {"runs": reports, "pareto_metric": metric, "pareto_frontier": pareto(points)}
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    if args.plot and points:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for name, (cost, acc) in points.items():
            ax.scatter(cost, acc, color="#1f6feb" if name in result["pareto_frontier"] else "#9aa4ae")
            ax.annotate(name, (cost, acc), fontsize=7, xytext=(4, 3), textcoords="offset points")
        frontier = sorted(points[k] for k in result["pareto_frontier"])
        ax.plot([c for c, _ in frontier], [a for _, a in frontier], color="#1f6feb", lw=1)
        ax.set_xlabel("Mean cost per case (USD)")
        ax.set_ylabel(f"{metric.replace('_', ' ')} (%)")
        ax.set_title("Accuracy vs cost (blue: Pareto frontier)")
        fig.tight_layout()
        fig.savefig(args.plot, dpi=150)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
