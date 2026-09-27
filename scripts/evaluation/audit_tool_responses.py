"""Audit observation-tool answers against the recorded case data (names and counts only).

For every lab or imaging request in saved runs, replay the deterministic tool and ask:
- Did it return "not available" although the patient has a matching record under a looser
  match (a false negative from name/region/modality mapping)?
- How much of the patient's recorded evidence (exam, labs, abdominal imaging) did the agent get?

Usage: python scripts/evaluation/audit_tool_responses.py ARCHIVE RUN_DIR [RUN_DIR ...]
No clinical values or report text are printed.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from clinical_skill_loop.agent.tools import ClinicalTools, ObservationRepository, normalize
from clinical_skill_loop.data.archive import CDMArchive

ABDOMINAL = re.compile(r"abdom|pelvi|ruq|rlq|luq|llq|right upper|right lower|left upper|left lower|gall|"
                       r"liver|hepat|biliar|pancrea|append|bowel|colon|kidney|renal|spleen|periumbilical|"
                       r"epigastr|flank|retroperiton")
MODALITY_WORDS = [("mrcp", "MRCP"), ("ercp", "ERCP"), ("hida", "HIDA"), ("mri", "MRI"), ("magnetic", "MRI"),
                  ("ct", "CT"), ("computed", "CT"), ("ultra", "Ultrasound"), ("sonogra", "Ultrasound"),
                  ("us", "Ultrasound"), ("x ray", "Radiograph"), ("xray", "Radiograph"),
                  ("radiograph", "Radiograph"), ("film", "Radiograph")]


def broad_modality(text: str) -> str | None:
    words = normalize(text)
    for key, value in MODALITY_WORDS:
        if re.search(r"\b" + key, words):
            return value
    return None


def calls_of(case_dir: Path) -> list[tuple[str, dict]]:
    calls = []
    for line in (case_dir / "events.jsonl").read_text().splitlines():
        event = json.loads(line)
        if event["type"] == "tool/call":
            try:
                arguments = json.loads(event["data"].get("arguments") or "{}")
            except json.JSONDecodeError:
                arguments = {}
            calls.append((event["data"]["name"].removeprefix("mcp__clinical__"),
                          arguments if isinstance(arguments, dict) else {}))
    return calls


def audit_case(observations, calls, labels) -> dict:
    tools = ClinicalTools(observations)
    out = Counter()
    lab_false = Counter()
    img_false = Counter()
    recorded_items = {row["itemid"] for row in observations.laboratory}
    recorded_names = {normalize(labels.get(i, "")) for i in recorded_items}
    abdominal_imaging = Counter(
        (r["modality"] if r["modality"] in {"CT", "Ultrasound", "MRCP", "MRI", "Radiograph", "ERCP"}
         else "other") for r in observations.radiology if r["region"] == "Abdomen")
    obtained_items, obtained_imaging, exam = set(), Counter(), False
    for name, arguments in calls:
        if name == "physical_examination":
            exam = True
        elif name == "laboratory_tests":
            tests = arguments.get("tests") or []
            for row in tools.laboratory_tests([t for t in tests if isinstance(t, str)])["tests"]:
                out["lab_requests"] += 1
                if row.get("results"):
                    out["lab_found"] += 1
                    obtained_items.update(
                        item for item, meta in tools.labels.items()
                        if normalize(meta["label"]) in {normalize(r["test"]) for r in row["results"]})
                    continue
                key = normalize(row["requested"])
                loose = key and any(key in n or (len(n) > 3 and n in key) for n in recorded_names if n)
                if loose:
                    out["lab_false_negative"] += 1
                    lab_false[key] += 1
                else:
                    out["lab_truly_unrecorded"] += 1
        elif name == "imaging":
            region, modality = str(arguments.get("region", "")), str(arguments.get("modality", ""))
            result = tools.imaging(region, modality)
            out["imaging_requests"] += 1
            wanted = broad_modality(modality)
            if "status" not in result:
                out["imaging_found"] += 1
                obtained_imaging[result.get("modality", "?")] += 1
                continue
            # Recorded abdominal report of this broad modality not yet returned under any request?
            remaining = abdominal_imaging.get(wanted, 0) - obtained_imaging.get(wanted, 0)
            if ABDOMINAL.search(normalize(region)) and wanted and remaining > 0:
                out["imaging_false_negative"] += 1
                img_false[(normalize(region), normalize(modality))] += 1
            else:
                out["imaging_truly_unavailable"] += 1
        else:
            out["invalid_tool_calls"] += 1
    out["cases"] = 1
    out["exam_recorded"] = observations.physical_examination != "Not available."
    out["exam_obtained"] = exam
    out["recorded_lab_items"] = len(recorded_items)
    out["obtained_lab_items"] = len(obtained_items & recorded_items)
    for modality in ("CT", "Ultrasound", "MRCP"):
        has = abdominal_imaging.get(modality, 0) > 0
        out[f"has_{modality}"] = has
        out[f"got_{modality}"] = has and obtained_imaging.get(modality, 0) > 0
    out["has_any_abdominal_imaging"] = sum(abdominal_imaging.values()) > 0
    out["got_any_abdominal_imaging"] = sum(obtained_imaging.values()) > 0
    return {"counts": out, "lab_false": lab_false, "img_false": img_false}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("runs", nargs="+", type=Path)
    args = parser.parse_args()
    repo = ObservationRepository(CDMArchive(args.archive))
    labels = {str(row["itemid"]): row["label"] for row in repo.catalog}
    report = {}
    for run in args.runs:
        manifest = json.loads((run / "manifest.json").read_text())
        totals, lab_false, img_false = Counter(), Counter(), Counter()
        for position, case in enumerate(manifest["cases"]):
            case_dir = run / "cases" / f"{position:04d}"
            if not (case_dir / "prediction.json").exists():
                continue
            result = audit_case(repo.get(case["admission_id"]), calls_of(case_dir), labels)
            totals.update(result["counts"]); lab_false.update(result["lab_false"]); img_false.update(result["img_false"])
        n = totals["cases"]
        report[run.name] = {
            "cases": n,
            "lab_requests": totals["lab_requests"], "lab_found": totals["lab_found"],
            "lab_false_negative": totals["lab_false_negative"], "lab_truly_unrecorded": totals["lab_truly_unrecorded"],
            "imaging_requests": totals["imaging_requests"], "imaging_found": totals["imaging_found"],
            "imaging_false_negative": totals["imaging_false_negative"],
            "imaging_truly_unavailable": totals["imaging_truly_unavailable"],
            "invalid_tool_calls": totals["invalid_tool_calls"],
            "coverage": {
                "exam_obtained_when_recorded": round(totals["exam_obtained"] / max(1, totals["exam_recorded"]), 3),
                "lab_items_obtained_of_recorded": round(totals["obtained_lab_items"] / max(1, totals["recorded_lab_items"]), 3),
                "mean_recorded_lab_items": round(totals["recorded_lab_items"] / n, 1),
                **{f"{m}_obtained_when_recorded": f"{totals[f'got_{m}']}/{totals[f'has_{m}']}"
                   for m in ("CT", "Ultrasound", "MRCP")},
                "any_abdominal_imaging_obtained_when_recorded":
                    f"{totals['got_any_abdominal_imaging']}/{totals['has_any_abdominal_imaging']}"},
            "top_lab_false_negatives": lab_false.most_common(15),
            "top_imaging_false_negatives": [[list(k), v] for k, v in img_false.most_common(15)]}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
