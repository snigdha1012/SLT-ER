"""Verify all saved baseline cases against source data, sessions, and raw traces."""

if not __debug__:
    raise RuntimeError("Run without -O or PYTHONOPTIMIZE; validation requires assertions.")

import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from clinical_skill_loop.baseline import validate_split
from clinical_skill_loop.clinical import ObservationRepository
from clinical_skill_loop.data import CDMArchive, sha256_file
from clinical_skill_loop.evaluation import score_response, summarize
from clinical_skill_loop.harness import ALLOWED_TOOLS


def verify_rejected_tools(events):
    """Unknown model-generated names are safe only if Harness rejected them."""
    rejected = Counter()
    for event in events:
        if event['type'] != 'tool/call' or event['data']['name'] in ALLOWED_TOOLS:
            continue
        call = event['data']
        results = [e for e in events if e['type'] == 'tool/result'
                   and e['data']['message']['source'].get('callId') == call['callId']]
        assert len(results) == 1, 'Unknown tool must have exactly one rejection'
        result = results[0]['data']
        assert result.get('error', {}).get('code') == 'UNKNOWN_TOOL'
        blocks = result['message']['content']
        assert blocks and all(b['type'] == 'tool-result' and b.get('isError') is True
                              for b in blocks)
        rejected[call['name']] += 1
    return rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, default=Path("data/splits/pilot-seed42.json"))
    args = parser.parse_args()
    manifest_path = args.run / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    split = json.loads(args.split.read_text())
    archive = CDMArchive(args.archive)
    validate_split(archive, split)
    assert manifest["partition"] == "holdout"
    assert manifest["cases"] == split["holdout"] and len(manifest["cases"]) == 400
    assert manifest["split_sha256"] == sha256_file(args.split)
    assert manifest["feedback"] == "none" and manifest["skills"] == "empty-frozen"
    repo = ObservationRepository(archive)
    source = Path(__file__).resolve().parents[1] / "src/clinical_skill_loop"
    for name, expected in manifest["source_sha256"].items():
        # Historical runs remain auditable after unrelated runner development.
        committed = subprocess.check_output([
            "git", "show", f"{manifest['source_commit']}:src/clinical_skill_loop/{name}"])
        assert hashlib.sha256(committed).hexdigest() == expected, f"Recorded source differs: {name}"
        if name in {"evaluation.py", "clinical.py", "data.py", "splits.py"}:
            assert sha256_file(source / name) == expected, f"Audit implementation changed: {name}"
    sessions, results, hashes = set(), [], {}
    tools_by_case = Counter()
    rejected_tools = Counter()
    for position, case in enumerate(manifest["cases"]):
        root = args.run / "cases" / f"{position:04d}"
        result = json.loads((root / "prediction.json").read_text())
        raw = json.loads((root / "result.json").read_text())
        assert all(result[k] == value for k, value in raw.items())
        assert result["position"] == position and result["admission_id"] == case["admission_id"]
        assert result["expected_label"] == case["pathology"]
        assert result["session_id"] not in sessions
        sessions.add(result["session_id"])
        observation = json.loads((root / "observations.json").read_text())
        assert observation == repo.get(case["admission_id"]).to_dict()
        events = [json.loads(line) for line in (root / "events.jsonl").read_text().splitlines()]
        assert len({e["seq"] for e in events}) == len(events)
        users = [e["data"] for e in events if e["type"] == "user/message"]
        assert len(users) == 1
        assert users[0]["content"] == [{"type": "text", "text": "Patient history:\n" + observation["history"]}]
        catalogs = [e["data"]["header"]["tools"] for e in events
                    if e["type"] == "request/header" and "tools" in e["data"]["header"]]
        assert catalogs and all({t["name"] for t in catalog} == ALLOWED_TOOLS for catalog in catalogs)
        calls = Counter(e["data"]["name"] for e in events if e["type"] == "tool/call")
        assert dict(calls) == result["tool_calls"]
        rejected_tools.update(verify_rejected_tools(events))
        tools_by_case.update(calls.keys())
        assert result["steps"] == sum(e["type"] == "step/start" for e in events)
        if result["status"] == "completed":
            ends = [e for e in events if e["type"] == "turn/end"]
            assert ends[-1]["data"]["reason"]["kind"] == "completed"
            messages = [e["data"]["message"] for e in events if e["type"] == "assistant/message"]
            final_text = "".join(b["text"] for b in messages[-1]["content"] if b["type"] == "text")
            assert final_text == result["final_response"]
        before = json.loads((root / "skills-before/manifest.json").read_text())
        after = json.loads((root / "skills-after/manifest.json").read_text())
        assert before == after and before["files"] == {}
        assert not list((root / "working-skills").iterdir())
        assert result["skill_hash_before"] == result["skill_hash_after"] == before["tree_sha256"]
        score = score_response(result["final_response"], case["pathology"])
        if result["status"] != "completed":
            score["correct"] = False
        assert score == result["score"]
        results.append(result)
        for name in ("prediction.json", "result.json", "events.jsonl", "observations.json", "patch.yml"):
            hashes[f"cases/{position:04d}/{name}"] = sha256_file(root / name)
    computed = summarize(results)
    stored = json.loads((args.run / "summary.json").read_text())
    assert all(stored[k] == value for k, value in computed.items())
    assert stored["manifest_sha256"] == sha256_file(manifest_path)
    audit = {"verified_cases": len(results), "unique_sessions": len(sessions),
             "patient_overlap": 0, "skill_changes": 0, "unexpected_tool_catalogs": 0,
             "cases_using_each_tool": dict(tools_by_case), "statuses": stored["statuses"],
             "rejected_unknown_tool_calls": dict(rejected_tools),
             "manifest_sha256": sha256_file(manifest_path), "artifact_sha256": hashes}
    (args.run / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    with (args.run / "case_results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["position", "admission_id", "session_id", "expected_label",
                                                   "predicted_label", "correct", "valid_format", "status",
                                                   "steps", "elapsed_seconds", "input_tokens", "output_tokens"])
        writer.writeheader()
        for r in results:
            writer.writerow({**{k: r[k] for k in ["position", "admission_id", "session_id", "expected_label",
                                                   "status", "steps", "elapsed_seconds"]},
                             **{k: r["score"][k] for k in ["predicted_label", "correct", "valid_format"]},
                             "input_tokens": r["usage"]["inputTokens"], "output_tokens": r["usage"]["outputTokens"]})
    print(json.dumps({k: v for k, v in audit.items() if k != "artifact_sha256"}, indent=2))


if __name__ == "__main__":
    main()
