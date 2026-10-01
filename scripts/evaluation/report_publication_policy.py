"""Summarize an audited publication-policy run without exporting patient records."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def report(root, audit_path=None):
    root = Path(root)
    audit_path = Path(audit_path) if audit_path else root / "audit.json"
    audit_bytes = audit_path.read_bytes()
    audit = json.loads(audit_bytes)
    manifest_bytes = (root / "manifest.json").read_bytes()
    if hashlib.sha256(manifest_bytes).hexdigest() != audit["manifest_sha256"]:
        raise ValueError("Audit belongs to a different manifest")
    manifest = json.loads(manifest_bytes)
    if "publication_policy" not in manifest:
        raise ValueError("This run has no publication-policy configuration")

    def verified(relative):
        data = (root / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != audit["artifact_sha256"].get(relative):
            raise ValueError(f"Artifact missing from audit or changed: {relative}")
        return json.loads(data)

    steps, sessions = [], []
    for i in range(audit["verified_training_cases"]):
        prefix = f"steps/{i:04d}"
        step = verified(f"{prefix}/step.json")
        if step["position"] != i:
            raise ValueError("Training positions are not contiguous")
        steps.append(step)
        for phase in ("solve", "reflection"):
            sessions.append(verified(f"{prefix}/{phase}/result.json"))
    by_outcome = {}
    for label, correct in (("correct", True), ("incorrect_or_unfinished", False)):
        subset = [s for s in steps if s["correct"] is correct]
        by_outcome[label] = {"cases": len(subset), "updates": dict(Counter(s["update_status"] for s in subset))}
    return {
        "source_commit": manifest["source_commit"], "feedback": manifest["feedback"],
        "publication_policy": manifest["publication_policy"],
        "audited_training_cases": len(steps),
        "audit_sha256": hashlib.sha256(audit_bytes).hexdigest(),
        "manifest_sha256": audit["manifest_sha256"],
        "final_skill_version": steps[-1]["version_after"] if steps else 0,
        "update_statuses": dict(Counter(s["update_status"] for s in steps)),
        "by_training_outcome": by_outcome,
        "policy_ineligible_valid_candidates": sum(
            not s["publication_policy"]["eligible"] for s in steps if "publication_policy" in s),
        "sessions": len(sessions),
        "tokens": {k: sum(s.get("usage", {}).get(k, 0) for s in sessions)
                   for k in ("inputTokens", "outputTokens", "totalTokens")},
        "cumulative_session_seconds": sum(s["elapsed_seconds"] for s in sessions),
        "interpretation": "Blocked means a valid changed proposal was withheld by policy; "
                          "unchanged means a valid identical library, not a failed reflection. "
                          "These are training decisions, not holdout results. Summed session "
                          "time is not wall time; costs cover committed solve/reflection sessions.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--audit", type=Path, help="Optional saved checkpoint audit")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report(args.run, args.audit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
