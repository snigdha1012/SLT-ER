"""Case abstracts for the benchmark: "a brief summary of the patient and their chief complaint".

Built once per split by a local model (prompts/abstract.md) and cached, so every run and model sees
the same opening. An abstract that names a target diagnosis, a word of the discharge diagnosis, a
test or a result is retried once and otherwise replaced by the record's own opening sentences.

Run as a GPU job (it reads patient records; only counts are printed):
  python -m clinical_skill_loop.sdbench.abstracts ARCHIVE --split SPLIT --partitions train holdout \
      --endpoint URL --model NAME --output abstracts.json
"""

import argparse
import hashlib
import json
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..agent.gatekeeper import opening_count, sentences
from ..agent.tools import ObservationRepository
from ..data.archive import CDMArchive
from ..evaluation.diagnosis import LABELS
from .llm import chat, prompt

RESULT_TERMS = re.compile(r"\b(ct|cat scan|ultrasound|sonogra\w*|mri|mrcp|ercp|x-?ray|radiograph\w*|imaging|scan|"
                          r"wbc|white (blood )?count|leukocytosis|lipase|amylase|lactate|bilirubin|lfts?|"
                          r"labs?|laboratory|afebrile|febrile|temperature|tachycardi\w*)\b|\d+(\.\d+)?\s*(mg|mmol|%|"
                          r"k/ul|u/l|g/dl|mm\b|cm\b)")
GENERIC = {"acute", "chronic", "status", "history", "secondary", "primary", "disease", "unspecified", "other",
           "right", "left", "lower", "upper", "abdominal", "without", "with"}


def leaks(abstract: str, discharge_diagnosis: str) -> list[str]:
    text = abstract.lower()
    found = [label for label in LABELS if label in text]
    found += [w for w in set(re.findall(r"[a-z]{6,}", discharge_diagnosis.lower())) - GENERIC if w in text]
    found += [m.group(0) for m in RESULT_TERMS.finditer(text)]
    return found


def opening(history: str) -> str:
    parts = sentences(history)
    return " ".join(parts[:opening_count(parts)])


def _one(history: str, diagnosis: str, endpoint: str, model: str) -> dict:
    note = ""
    for attempt in range(2):
        try:
            text = re.sub(r"\s+", " ", chat(endpoint, model, prompt("abstract"), history + note, 200)).strip()
        except Exception:
            break
        bad = leaks(text, diagnosis)
        if text and not bad:
            return {"text": text, "method": "model" if attempt == 0 else "model-retry"}
        note = ("\n\nYour previous vignette mentioned findings, tests, results or the diagnosis. "
                "Write it again with only age, sex, the chief complaint, its duration and past history.")
    return {"text": opening(history), "method": "opening"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--partitions", nargs="+", default=["train", "holdout"])
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archive = CDMArchive(args.archive)
    repo = ObservationRepository(archive)
    diagnoses = {r["hadm_id"]: r["discharge_diagnosis"] for r in archive.rows("discharge_diagnosis.csv")}
    split = json.loads(args.split.read_text())
    cases = [c for p in args.partitions for c in split[p]]
    existing = json.loads(args.output.read_text())["abstracts"] if args.output.exists() else {}
    todo = [c["admission_id"] for c in cases if c["admission_id"] not in existing]
    with ThreadPoolExecutor(args.workers) as pool:
        built = list(pool.map(lambda a: _one(repo.get(a).history, diagnoses.get(a, ""), args.endpoint, args.model),
                              todo))
    abstracts = {**existing, **dict(zip(todo, built))}
    args.output.write_text(json.dumps({
        "schema_version": 1, "model": args.model, "split_sha256": hashlib.sha256(args.split.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256(prompt("abstract").encode()).hexdigest(),
        "abstracts": abstracts}, indent=1) + "\n")
    chosen = [abstracts[c["admission_id"]] for c in cases]
    methods = {m: sum(a["method"] == m for a in chosen) for m in ("model", "model-retry", "opening")}
    words = [len(a["text"].split()) for a in chosen]
    sents = [len(sentences(a["text"])) for a in chosen]
    print(json.dumps({"cases": len(chosen), "built_now": len(todo), "methods": methods,
                      "words_median": statistics.median(words), "words_deciles": statistics.quantiles(words, n=10),
                      "sentences_median": statistics.median(sents)}, indent=1))


def load(path: Path) -> dict[str, str]:
    return {k: v["text"] for k, v in json.loads(Path(path).read_text())["abstracts"].items()}


if __name__ == "__main__":
    main()
