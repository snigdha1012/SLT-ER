"""Summarize an audited replay-gated training prefix; never infer holdout benefit."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def summarize_decisions(decisions):
    """Describe gate behavior and sampling disagreement, not unseen-case accuracy."""
    tested = [decision for decision in decisions if decision["skipped"] is None]
    outcomes = Counter()
    disagreement = {condition: {"patients": 0, "disagreeing": 0}
                    for condition in ("parent", "candidate")}
    sample_sensitive = 0
    for decision in tested:
        parent, candidate = (decision["correct"][condition] for condition in ("parent", "candidate"))
        outcomes["rejected" if candidate < parent else "accepted_tie" if candidate == parent else "accepted_improvement"] += 1
        by_patient = defaultdict(list)
        by_sample = defaultdict(lambda: Counter(parent=0, candidate=0))
        for session in decision["sessions"]:
            by_patient[session["condition"], session["position"]].append(session["correct"])
            by_sample[session["repetition"]][session["condition"]] += session["correct"]
        for (condition, _), scores in by_patient.items():
            if len(scores) >= 2:
                disagreement[condition]["patients"] += 1
                disagreement[condition]["disagreeing"] += len(set(scores)) > 1
        # Would each individual sample group make the same accept/reject decision?
        decisions_by_sample = {counts["candidate"] >= counts["parent"] for counts in by_sample.values()}
        sample_sensitive += len(decisions_by_sample) > 1
    return {
        "submitted_candidates": len(decisions), "tested_candidates": len(tested),
        "skipped": dict(Counter(d["skipped"] for d in decisions if d["skipped"] is not None)),
        "outcomes": {key: outcomes[key] for key in ("rejected", "accepted_tie", "accepted_improvement")},
        "repeat_correctness_disagreement": disagreement,
        "candidates_with_different_single_sample_decisions": sample_sensitive,
        "replay_sessions": sum(len(d["sessions"]) for d in decisions),
        "replay_cumulative_session_seconds": sum(d["cumulative_session_seconds"] for d in decisions),
        "replay_tokens": {key: sum(d["usage"][key] for d in decisions)
                          for key in ("inputTokens", "outputTokens", "totalTokens")},
    }


def report(root, audit_path):
    root = Path(root)
    audit_path = Path(audit_path)
    audit_bytes = audit_path.read_bytes()
    audit = json.loads(audit_bytes)
    manifest_bytes = (root / "manifest.json").read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != audit["manifest_sha256"]:
        raise ValueError("Audit belongs to a different manifest")
    manifest = json.loads(manifest_bytes)
    if "update_gate" not in manifest:
        raise ValueError("This run does not use a replay gate")

    def read_verified(relative):
        content = (root / relative).read_bytes()
        if hashlib.sha256(content).hexdigest() != audit["artifact_sha256"].get(relative):
            raise ValueError(f"Artifact missing from audit or changed: {relative}")
        return json.loads(content)

    steps, decisions, learning_sessions = [], [], []
    for position in range(audit["verified_training_cases"]):
        prefix = f"steps/{position:04d}"
        step = read_verified(f"{prefix}/step.json")
        steps.append(step)
        for phase in ("solve", "reflection"):
            learning_sessions.append(read_verified(f"{prefix}/{phase}/result.json"))
        if "replay_gate" in step:
            decisions.append(read_verified(f"{prefix}/replay/decision.json"))
    interrupted = [read_verified(relative) for relative in audit["artifact_sha256"]
                   if "/replay/" in relative and "/interrupted/" in relative and relative.endswith("/result.json")]
    result = summarize_decisions(decisions)
    result.update(
        source_commit=manifest["source_commit"], feedback=manifest["feedback"],
        update_gate=manifest["update_gate"], audited_training_cases=len(steps),
        audit_sha256=hashlib.sha256(audit_bytes).hexdigest(),
        manifest_sha256=audit["manifest_sha256"],
        final_skill_version=steps[-1]["version_after"] if steps else 0,
        update_statuses=dict(Counter(step["update_status"] for step in steps)),
        learning_cumulative_session_seconds=sum(s["elapsed_seconds"] for s in learning_sessions),
        learning_tokens={key: sum(s["usage"][key] for s in learning_sessions)
                         for key in ("inputTokens", "outputTokens", "totalTokens")},
        interrupted_replay_sessions_with_saved_results=len(interrupted),
        interrupted_replay_cumulative_session_seconds=sum(s["elapsed_seconds"] for s in interrupted),
        interrupted_replay_tokens={key: sum(s.get("usage", {}).get(key, 0) for s in interrupted)
                                  for key in ("inputTokens", "outputTokens", "totalTokens")},
        interpretation="Replay counts describe adaptive training decisions, not holdout improvement. "
                       "Repeated calls are not independent patients. Session seconds are not GPU or wall time. "
                       "Interrupted sessions without result.json have no complete usage measurement.",
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--audit", type=Path, help="Defaults to RUN/audit.json; a saved checkpoint audit is also valid")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report(args.run, args.audit or args.run / "audit.json")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
