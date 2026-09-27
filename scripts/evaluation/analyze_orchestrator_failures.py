"""Case-level failure analysis: panel-orchestrator runs against paired single-turn runs.

Usage: python scripts/evaluation/analyze_orchestrator_failures.py RUNS_DIR [--conditions orchestrator ...]
RUNS_DIR holds <condition>-seed<N>/ runs (see report_orchestrator.py). Cases are paired by seed
and holdout position. Output is aggregate counts only; no patient text is printed.
"""

import argparse
import json
import re
import statistics
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from clinical_skill_loop.evaluation.diagnosis import LABELS

# Organ-level terms: a wrong answer that names the right organ system is a near miss.
RELATED = {"appendicitis": r"append|cecal|caecal|right lower quadrant|rlq",
           "cholecystitis": r"biliary|gallbladder|gall bladder|cholelith|choledoch|cholang|gallstone|sludge",
           "diverticulitis": r"divertic|colitis|colon|sigmoid",
           "pancreatitis": r"pancrea"}
NEGATION = re.compile(r"\b(no|not|without|unlikely|ruled out|rule out|versus|vs|or)\b")
UNAVAILABLE = ("Not available", "No further report")


def label_of(text: str | None) -> str | None:
    """Same label rule as the fixed scorer, applied to a round's leading diagnosis."""
    text = (text or "").lower()
    matches = [label for label in LABELS if re.search(r"\b" + label + r"\b", text)]
    return matches[0] if len(matches) == 1 and not NEGATION.search(text) else None


def error_type(prediction: dict) -> str:
    score, expected = prediction["score"], prediction["expected_label"]
    if score["correct"]:
        return "correct"
    if prediction["status"] != "completed" or not score["valid_format"]:
        return "incomplete_or_invalid_format"
    text = (score.get("diagnosis") or "").lower()
    if score.get("predicted_label"):
        return "other_of_four"
    if re.search(r"\b" + expected + r"\b", text):
        return "correct_named_but_hedged"      # scorer rejected: negation, 'or', or several labels
    if re.search(RELATED[expected], text):
        return "same_organ_near_miss"
    return "unrelated"


def observations(case_dir: Path) -> dict:
    calls, unavailable = [], 0
    results = {}
    for line in (case_dir / "events.jsonl").read_text().splitlines():
        event = json.loads(line)
        data = event.get("data", {})
        if event["type"] == "tool/call":
            try:
                arguments = json.loads(data.get("arguments") or "{}")
            except json.JSONDecodeError:
                arguments = {}
            calls.append((data.get("callId"), data.get("name", "").removeprefix("mcp__clinical__"), arguments))
        elif event["type"] == "tool/result":
            for block in data.get("message", {}).get("content", []):
                if isinstance(block, dict) and block.get("type") == "tool-result":
                    results[block.get("toolCallId")] = "".join(
                        p.get("text", "") for p in block.get("content", []) if isinstance(p, dict))
    imaging = set()
    for call_id, name, arguments in calls:
        text = results.get(call_id, "")
        if name == "laboratory_tests":
            unavailable += text.count("Not available or name not recognized")
        elif name == "imaging":
            if "No further report" in text:
                unavailable += 1
            elif isinstance(arguments, dict):
                imaging.add(str(arguments.get("modality", "")).strip().lower())
    return {"calls": len(calls), "unavailable": unavailable, "imaging": sorted(imaging),
            "invalid_tool_names": sum(name not in {"physical_examination", "laboratory_tests", "imaging", "skill"}
                                      for _, name, _ in calls)}


def load_case(case_dir: Path) -> dict:
    prediction = json.loads((case_dir / "prediction.json").read_text())
    row = {"position": prediction["position"], "expected": prediction["expected_label"],
           "correct": prediction["score"]["correct"], "error_type": error_type(prediction),
           "tokens": prediction["usage"]["inputTokens"], **observations(case_dir)}
    panel = prediction.get("orchestrator")
    if panel:
        rounds = panel["rounds"]
        leading = [label_of(r.get("leading_diagnosis")) for r in rounds]
        final = prediction["score"].get("predicted_label")
        row.update(
            rounds=panel["round_count"], stop=panel["stop_reason"],
            empty_rounds=sum(not r["calls"] for r in rounds),
            first_leading_correct=bool(leading) and leading[0] == row["expected"],
            ever_leading_correct=row["expected"] in leading,
            last_leading_correct=bool(leading) and leading[-1] == row["expected"],
            final_differs_from_last_leading=bool(leading) and leading[-1] != final,
            last_confidence=next((r["confidence"] for r in reversed(rounds) if r["confidence"] is not None), None),
            unavailable_ledger=len(panel.get("unavailable", [])))
    return row


def load_run(run: Path) -> dict[int, dict]:
    dirs = [d for d in sorted((run / "cases").iterdir()) if (d / "prediction.json").exists()]
    return {row["position"]: row for row in map(load_case, dirs)}


def pct(numerator, denominator):
    return round(100 * numerator / denominator, 1) if denominator else None


def analyze(condition: dict[int, dict[int, dict]], single: dict[int, dict[int, dict]]) -> dict:
    seeds = sorted(set(condition) & set(single))
    pairs = [(condition[s][p], single[s][p]) for s in seeds for p in condition[s] if p in single[s]]
    out = {"seeds": seeds, "paired_cases": len(pairs)}

    # 1. Flips against single-turn, overall and by class.
    flips = defaultdict(Counter)
    for c, b in pairs:
        key = ("both_right" if c["correct"] and b["correct"] else "gained" if c["correct"] else
               "lost" if b["correct"] else "both_wrong")
        flips["all"][key] += 1
        flips[c["expected"]][key] += 1
    out["flips_vs_single_turn"] = {k: dict(v) for k, v in flips.items()}

    # 2. Patient-level stability across seeds.
    per_patient = defaultdict(lambda: [0, 0, 0])
    for c, b in pairs:
        stats = per_patient[c["position"]]
        stats[0] += c["correct"]; stats[1] += b["correct"]; stats[2] += 1
    lost = sum(b / n >= 0.8 and c / n <= 0.2 for c, b, n in per_patient.values())
    gained = sum(c / n >= 0.8 and b / n <= 0.2 for c, b, n in per_patient.values())
    out["patients_consistently_lost"] = lost
    out["patients_consistently_gained"] = gained
    out["patients_by_class_lost"] = dict(Counter(
        condition[seeds[0]][p]["expected"] for p, (c, b, n) in per_patient.items() if b / n >= 0.8 and c / n <= 0.2))
    out["patients_by_class_gained"] = dict(Counter(
        condition[seeds[0]][p]["expected"] for p, (c, b, n) in per_patient.items() if c / n >= 0.8 and b / n <= 0.2))

    # 3. Error taxonomy for both conditions, overall and by class.
    for name, rows in (("condition", [c for c, _ in pairs]), ("single_turn", [b for _, b in pairs])):
        table = defaultdict(Counter)
        for row in rows:
            table["all"][row["error_type"]] += 1
            table[row["expected"]][row["error_type"]] += 1
        out[f"errors_{name}"] = {k: dict(v) for k, v in table.items()}
    lost_types = Counter(c["error_type"] for c, b in pairs if b["correct"] and not c["correct"])
    out["error_type_of_lost_cases"] = dict(lost_types)

    # 4. Trajectory of the panel's leading diagnosis.
    rows = [c for c, _ in pairs if "rounds" in c]
    if rows:
        n = len(rows)
        out["trajectory"] = {
            "first_round_leading_accuracy": pct(sum(r["first_leading_correct"] for r in rows), n),
            "last_round_leading_accuracy": pct(sum(r["last_leading_correct"] for r in rows), n),
            "final_answer_accuracy": pct(sum(r["correct"] for r in rows), n),
            "single_turn_accuracy_same_cases": pct(sum(b["correct"] for _, b in pairs), len(pairs)),
            "ever_correct_but_final_wrong": pct(sum(r["ever_leading_correct"] and not r["correct"] for r in rows), n),
            "first_correct_final_wrong": pct(sum(r["first_leading_correct"] and not r["correct"] for r in rows), n),
            "first_wrong_final_correct": pct(sum(not r["first_leading_correct"] and r["correct"] for r in rows), n),
            "never_correct": pct(sum(not r["ever_leading_correct"] and not r["correct"] for r in rows), n),
            "final_answer_differs_from_last_round": pct(sum(r["final_differs_from_last_leading"] for r in rows), n)}
        by_class = {}
        for label in LABELS:
            sub = [r for r in rows if r["expected"] == label]
            if sub:
                by_class[label] = {"first_round": pct(sum(r["first_leading_correct"] for r in sub), len(sub)),
                                   "final": pct(sum(r["correct"] for r in sub), len(sub)),
                                   "talked_out_of_it": pct(sum(r["first_leading_correct"] and not r["correct"]
                                                               for r in sub), len(sub))}
        out["trajectory_by_class"] = by_class

        # 5. Stopping, rounds, confidence.
        out["accuracy_by_stop_reason"] = {
            stop: {"cases": len(sub), "accuracy": pct(sum(r["correct"] for r in sub), len(sub))}
            for stop in sorted({r["stop"] for r in rows}) for sub in [[r for r in rows if r["stop"] == stop]]}
        out["accuracy_by_rounds"] = {
            k: {"cases": len(sub), "accuracy": pct(sum(r["correct"] for r in sub), len(sub))}
            for k in sorted({r["rounds"] for r in rows}) for sub in [[r for r in rows if r["rounds"] == k]]}
        buckets = [(0, 0.8), (0.8, 0.9), (0.9, 0.95), (0.95, 1.01)]
        out["accuracy_by_last_confidence"] = {
            f"{lo:.2f}-{min(hi, 1):.2f}": {"cases": len(sub), "accuracy": pct(sum(r["correct"] for r in sub), len(sub))}
            for lo, hi in buckets
            for sub in [[r for r in rows if r["last_confidence"] is not None and lo <= r["last_confidence"] < hi]]}
        out["mean_empty_rounds"] = statistics.fmean(r["empty_rounds"] for r in rows)

    # 6. Information gathered.
    def info(rows):
        n = len(rows)
        return {"mean_tool_calls": round(statistics.fmean(r["calls"] for r in rows), 2),
                "mean_unavailable_requests": round(statistics.fmean(r["unavailable"] for r in rows), 2),
                "cases_with_ct": pct(sum("ct" in r["imaging"] for r in rows), n),
                "cases_with_ultrasound": pct(sum(any(m in {"ultrasound", "us"} for m in r["imaging"]) for r in rows), n),
                "cases_with_any_imaging": pct(sum(bool(r["imaging"]) for r in rows), n),
                "mean_input_tokens": round(statistics.fmean(r["tokens"] for r in rows)),
                "invalid_tool_name_calls": sum(r["invalid_tool_names"] for r in rows)}
    out["information_condition"] = info([c for c, _ in pairs])
    out["information_single_turn"] = info([b for _, b in pairs])
    out["ultrasound_accuracy"] = {
        name: {"with_us": pct(sum(r["correct"] for r in sub_us), len(sub_us)),
               "without_us": pct(sum(r["correct"] for r in sub_no), len(sub_no))}
        for name, rows_ in (("condition", [c for c, _ in pairs]), ("single_turn", [b for _, b in pairs]))
        for sub_us, sub_no in [([r for r in rows_ if any(m in {"ultrasound", "us"} for m in r["imaging"])],
                                [r for r in rows_ if not any(m in {"ultrasound", "us"} for m in r["imaging"])])]}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--conditions", nargs="+", default=["orchestrator", "orchestrator-nochallenger"])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    paths = {}
    for path in sorted(args.runs.glob("*-seed*")):
        match = re.fullmatch(r"([a-z0-9-]+)-seed(\d+)", path.name)
        if match and (path / "summary.json").exists() and match[1] in set(args.conditions) | {"single-turn"}:
            paths[(match[1], int(match[2]))] = path
    with ProcessPoolExecutor(args.workers) as pool:
        loaded = dict(zip(paths, pool.map(load_run, paths.values())))
    runs = defaultdict(dict)
    for (condition, seed), cases in loaded.items():
        runs[condition][seed] = cases
    report = {c: analyze(runs[c], runs["single-turn"]) for c in args.conditions if c in runs}
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
