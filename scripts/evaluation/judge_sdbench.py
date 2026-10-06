"""Judge benchmark runs on the SDBench rubric: a five-point score against the discharge diagnosis,
>= 4 counted correct (paper: management "would remain largely unchanged").

Reads patient records, so run it in a GPU job with a local model; prints aggregates only and writes
<run>/judge.json. Usage:
  python scripts/evaluation/judge_sdbench.py ARCHIVE RUN [RUN ...] --endpoint URL --model NAME
"""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from clinical_skill_loop.data.archive import CDMArchive
from clinical_skill_loop.sdbench.llm import chat, json_object, prompt


def judge_one(endpoint, model, reference, prediction) -> dict:
    score = prediction["score"]
    candidate = score.get("diagnosis") if score.get("valid_format") else None
    if not candidate or score.get("abstained"):
        return {"score": 1, "error": None, "skipped": True}
    try:
        reply = json_object(chat(endpoint, model, prompt("judge"),
                                 f"Reference diagnosis: {reference}\nCandidate diagnosis: {candidate}", 120))
        value = int(reply["score"])
        if not 1 <= value <= 5:
            raise ValueError(value)
        return {"score": value, "reason": str(reply.get("reason", "")), "error": None}
    except Exception as exc:
        return {"score": 1, "error": type(exc).__name__}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()
    reference = {r["hadm_id"]: r["discharge_diagnosis"]
                 for r in CDMArchive(args.archive).rows("discharge_diagnosis.csv")}
    summary = {}
    for run in args.runs:
        predictions = [json.loads(p.read_text()) for p in sorted((run / "cases").glob("*/prediction.json"))]
        with ThreadPoolExecutor(args.workers) as pool:
            judged = list(pool.map(lambda p: judge_one(args.endpoint, args.model,
                                                       reference.get(p["admission_id"], p["expected_label"]), p),
                                   predictions))
        (run / "judge.json").write_text(json.dumps({
            "model": args.model, "prompt_sha256": hashlib.sha256(prompt("judge").encode()).hexdigest(),
            "scores": {str(p["position"]): j for p, j in zip(predictions, judged)}}, indent=1) + "\n")
        n = len(predictions)
        correct = [j["score"] >= 4 for j in judged]
        label = [p["score"]["correct"] for p in predictions]
        summary[run.name] = {"cases": n, "judge_accuracy": round(100 * sum(correct) / n, 1) if n else None,
                             "label_accuracy": round(100 * sum(label) / n, 1) if n else None,
                             "judge_label_agreement": round(100 * sum(a == b for a, b in zip(correct, label)) / n, 1) if n else None,
                             "judge_errors": sum(j["error"] is not None for j in judged),
                             "score_counts": {s: sum(j["score"] == s for j in judged) for s in range(1, 6)}}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
