#!/usr/bin/env python3
"""Publish compact, auditable trace excerpts without patient identifiers.

Examples are post-hoc illustrations, not a random or representative sample.
No treatment recommendations or complete clinical histories are exported.
"""
import argparse
import hashlib
import json
from pathlib import Path

EXAMPLES = [
    ("R01-binary", "moe-score-only-seed1", [100, 250], 170),
    ("R01-GT", "moe-self-64k-seed1", [100, 150, 250], 79),
    (
        "R02-binary",
        "moe-feedback-correctness-only-r02-trainseed2-ctx64k",
        [100, 150],
        3,
    ),
    ("R02-GT", "moe-feedback-gold-r02-trainseed2-ctx64k", [100, 250], 21),
    (
        "R02-binary",
        "moe-feedback-correctness-only-r02-trainseed2-ctx64k",
        [150, 250],
        24,
    ),
]


def extract(root):
    out = []
    for arm, run, checkpoints, position in EXAMPLES:
        for n in checkpoints:
            p = (
                root
                / run
                / "evaluations"
                / f"after-{n:04d}-seed0"
                / "cases"
                / f"{position:04d}"
            )
            prediction = json.loads((p / "prediction.json").read_text())
            events = [json.loads(l) for l in (p / "events.jsonl").open()]
            calls = {}
            actions = []
            usage = []
            labs = []
            imaging = []
            for e in events:
                d = e.get("data", {})
                if e["type"] == "tool/call":
                    arg = d["arguments"]
                    arg = json.loads(arg) if isinstance(arg, str) else arg
                    row = {
                        "event_seq": e["seq"],
                        "step": d["step"],
                        "tool": d["name"],
                        "arguments": arg,
                    }
                    calls[d["callId"]] = row
                    actions.append(row)
                elif e["type"] == "tool/result":
                    msg = d.get("message", {})
                    row = calls.get(msg.get("source", {}).get("callId"))
                    if row is None:
                        continue
                    row["result_event_seq"] = e["seq"]
                    row["error_code"] = d.get("error", {}).get("code")
                    for block in msg.get("content", []):
                        for b in block.get("content", []):
                            txt = b.get("text", "")
                            if "<skill_content " in txt:
                                row["skill_content_returned"] = True
                            if (
                                "No further report available for this region and modality."
                                in txt
                            ):
                                row["no_further_imaging"] = True
                            if row["tool"] == "mcp__clinical__imaging" and (
                                (arm == "R02-GT" and position == 21)
                                or (arm == "R01-binary" and position == 170)
                            ):
                                try:
                                    observation = json.loads(txt)
                                except json.JSONDecodeError:
                                    observation = {}
                                if "text" in observation:
                                    if arm == "R01-binary":
                                        observation = {
                                            **{
                                                k: v
                                                for k, v in observation.items()
                                                if k != "text"
                                            },
                                            "text_excerpt": "\n\n".join(
                                                t
                                                for t in observation["text"].split(
                                                    "\n\n"
                                                )
                                                if "appendix" in t.lower()
                                            ),
                                        }
                                    imaging.append(
                                        {"event_seq": e["seq"], **observation}
                                    )
                            if row["tool"] == "mcp__clinical__laboratory_tests":
                                try:
                                    obj = json.loads(txt)
                                except json.JSONDecodeError:
                                    continue
                                for test in obj.get("tests", []):
                                    for result in test.get("results", []):
                                        if result.get("test") in [
                                            "Lipase",
                                            "Amylase",
                                            "Alanine Aminotransferase (ALT)",
                                            "Asparate Aminotransferase (AST)",
                                            "Bilirubin, Direct",
                                            "Bilirubin, Total",
                                            "Alkaline Phosphatase",
                                        ]:
                                            labs.append(
                                                {"event_seq": e["seq"], **result}
                                            )
                elif e["type"] == "assistant/message":
                    usage.append(
                        {
                            "step": d["step"],
                            **d.get("usage", {}),
                            "stop_reason": d.get("message", {})
                            .get("source", {})
                            .get("replayState", {})
                            .get("response", {})
                            .get("stopReason"),
                        }
                    )
            try:
                diagnosis = json.loads(prediction["final_response"])["diagnosis"]
            except (json.JSONDecodeError, KeyError):
                diagnosis = None
            out.append(
                {
                    "arm": arm,
                    "training_cases": n,
                    "seed": 0,
                    "holdout_position_zero_based": position,
                    "source_relative": f"{run}/evaluations/after-{n:04d}-seed0/cases/{position:04d}",
                    "events_sha256": hashlib.sha256(
                        (p / "events.jsonl").read_bytes()
                    ).hexdigest(),
                    "prediction_sha256": hashlib.sha256(
                        (p / "prediction.json").read_bytes()
                    ).hexdigest(),
                    "expected_label": prediction["expected_label"],
                    "diagnosis": diagnosis,
                    "correct": prediction["score"]["correct"],
                    "status": prediction["status"],
                    "finish_reason": prediction["finish_reason"],
                    "actions": actions,
                    "model_calls": usage,
                    "selected_laboratory_observations": labs,
                    "selected_imaging_observations": imaging,
                }
            )
    training = []
    run = "moe-feedback-correctness-only-r02-trainseed2-ctx64k"
    for n in [72, 232, 242, 243, 249]:
        p = root / run / "steps" / f"{n-1:04d}"
        record = {
            "training_cases": n,
            "step": json.loads((p / "step.json").read_text()),
            "step_sha256": hashlib.sha256((p / "step.json").read_bytes()).hexdigest(),
        }
        if n == 72:
            event_path = p / "reflection/events.jsonl"
            for line in event_path.open():
                e = json.loads(line)
                if e["type"] == "user/message":
                    record["initial_reflection_message"] = e["data"]["content"]
                    record["event_seq"] = e["seq"]
                    break
            record["reflection_events_sha256"] = hashlib.sha256(
                event_path.read_bytes()
            ).hexdigest()
        training.append(record)
    baseline = []
    for seed in [0, 1]:
        p = root / f"local-empty-moe-seed{seed}-localdisk/cases/0170/prediction.json"
        pred = json.loads(p.read_text())
        baseline.append(
            {
                "holdout_position_zero_based": 170,
                "seed": seed,
                "diagnosis": json.loads(pred["final_response"])["diagnosis"],
                "correct": pred["score"]["correct"],
                "status": pred["status"],
                "prediction_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            }
        )
    return {
        "baseline_example": baseline,
        "training_origins": training,
        "selection": "Post-hoc illustrative cases, using zero-based holdout positions; seed 0 traces. No population effect is inferred from example selection.",
        "examples": out,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-root", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    a.output.write_text(json.dumps(extract(a.runs_root), indent=2) + "\n")


if __name__ == "__main__":
    main()
