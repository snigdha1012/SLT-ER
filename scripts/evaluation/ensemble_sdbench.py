"""MAI-DxO "Ensemble" variant: aggregate independent runs of the same cases into one diagnosis.

Each case's final diagnoses from the given runs go to an aggregation model (prompts/aggregate.md).
Cost follows the paper: the tests of all runs with duplicates counted once, plus the visits of the
run with the most visits. Run in a GPU job; aggregates only. Usage:
  python scripts/evaluation/ensemble_sdbench.py RUN RUN [RUN ...] --endpoint URL --model NAME --output DIR
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from clinical_skill_loop.evaluation.diagnosis import score_response, summarize
from clinical_skill_loop.sdbench.costs import VISIT_USD
from clinical_skill_loop.sdbench.llm import chat, prompt


def load(run: Path) -> dict[int, tuple[Path, dict]]:
    return {json.loads(p.read_text())["position"]: (p.parent, json.loads(p.read_text()))
            for p in (run / "cases").glob("*/prediction.json")}


def log(case_dir: Path) -> list[dict]:
    path = case_dir / "sdbench-log.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runs = [load(r) for r in args.runs]
    positions = sorted(set.intersection(*(set(r) for r in runs)))

    def aggregate(position):
        members = [r[position] for r in runs]
        diagnoses = [m[1]["score"].get("diagnosis") or "(no diagnosis)" for m in members]
        listing = "\n".join(f"Panel {i + 1}: {d}" for i, d in enumerate(diagnoses))
        try:
            reply = chat(args.endpoint, args.model, prompt("aggregate"), listing, 200)
        except Exception as exc:
            reply = ""
        entries = [log(m[0]) for m in members]
        tests = {}
        for e in (e for es in entries for e in es):
            if e["tool"] == "order_test" and e.get("kind") in ("lab", "imaging") and e["source"] in ("record", "synthetic"):
                tests.setdefault(e["input"].lower(), e.get("usd", 0.0))
        visits = max((es[-1]["visits"] for es in entries if es), default=0)
        first = members[0][1]
        score = score_response(reply, first["expected_label"])
        return {"position": position, "admission_id": first["admission_id"], "expected_label": first["expected_label"],
                "final_response": reply, "score": score, "status": "completed" if reply else "error",
                "steps": sum(m[1]["steps"] for m in members),
                "elapsed_seconds": sum(m[1]["elapsed_seconds"] for m in members),
                "usage": {k: sum(m[1]["usage"][k] for m in members) for k in ("inputTokens", "outputTokens", "totalTokens")},
                "skill_hash_before": first["skill_hash_before"], "skill_hash_after": first["skill_hash_after"],
                "cost_usd": round(sum(tests.values()) + VISIT_USD * visits, 2), "members": len(members)}

    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(aggregate, positions))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "predictions.json").write_text(json.dumps(results, indent=1) + "\n")
    summary = summarize(results)
    summary["mean_cost_usd"] = round(sum(r["cost_usd"] for r in results) / len(results), 2) if results else None
    summary["members"] = [r.name for r in args.runs]
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: summary[k] for k in ("cases", "accuracy", "mean_cost_usd", "members")}, indent=2))


if __name__ == "__main__":
    main()
