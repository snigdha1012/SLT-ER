"""Score the history Gatekeeper against sentence-level ground truth (training patients only).

For sampled training histories, a writer model turns a chosen non-opening sentence into a question
that sentence answers (ground truth: that sentence), and writes one question the history does not
answer (ground truth: "Not documented"). Each gatekeeper (a model endpoint, or the keyword
fallback) answers every question. Only aggregate scores are printed; per-question records with
sentence indices (no text) go to --output.

Usage: python scripts/evaluation/eval_gatekeeper.py ARCHIVE --writer URL MODEL
           --gatekeeper qwen4b URL MODEL --gatekeeper qwen35 URL MODEL [--n 200] [--output gk.json]
"""

import argparse
import json
import random
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

from clinical_skill_loop.agent.gatekeeper import Gatekeeper, opening_count, sentences
from clinical_skill_loop.agent.tools import ObservationRepository
from clinical_skill_loop.data.archive import CDMArchive

POSITIVE = ("Here is one sentence from a patient's history of present illness:\n\n{sentence}\n\n"
            "Write one short question a doctor might ask that this sentence answers. Use your own words; do "
            "not copy distinctive phrases from the sentence. Return only the question.")
NEGATIVE = ("Here is a patient's history of present illness:\n\n{history}\n\nWrite one short, clinically "
            "relevant question about this patient's history that the text above does NOT answer. "
            "Return only the question.")


def chat(endpoint: str, model: str, prompt: str) -> str:
    payload = {"model": model, "temperature": 0, "max_tokens": 80, "chat_template_kwargs": {"enable_thinking": False},
               "messages": [{"role": "user", "content": prompt}]}
    request = Request(endpoint.rstrip("/") + "/chat/completions", data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        return (json.load(response)["choices"][0]["message"].get("content") or "").strip()


def build_items(repo, cases, n, seed, writer):
    rng = random.Random(seed)
    sample = rng.sample(cases, min(n, len(cases)))
    jobs = []
    for case in sample:
        history = repo.get(case["admission_id"]).history
        parts = sentences(history)
        start = opening_count(parts)
        candidates = [i for i in range(start, len(parts)) if len(parts[i].split()) >= 5]
        for i in rng.sample(candidates, min(3, len(candidates))):
            jobs.append({"case": case["admission_id"], "kind": "answerable", "target": i,
                         "prompt": POSITIVE.format(sentence=parts[i])})
        if candidates:
            jobs.append({"case": case["admission_id"], "kind": "unanswerable", "target": None,
                         "prompt": NEGATIVE.format(history=history)})
    with ThreadPoolExecutor(16) as pool:
        questions = list(pool.map(lambda j: chat(*writer, j["prompt"]), jobs))
    for job, question in zip(jobs, questions):
        job["question"] = question
        del job["prompt"]
    return [j for j in jobs if j["question"]]


def answer(repo, item, gatekeeper):
    endpoint, model = gatekeeper
    gate = Gatekeeper(repo.get(item["case"]).history, endpoint, model)
    started = time.monotonic()
    gate.ask(item["question"])
    call = gate.calls[-1]
    return {"chosen": call["sentences"], "method": call["method"], "seconds": time.monotonic() - started}


def score(items, answers):
    pos = [(i, a) for i, a in zip(items, answers) if i["kind"] == "answerable"]
    neg = [(i, a) for i, a in zip(items, answers) if i["kind"] == "unanswerable"]
    pct = lambda xs: round(100 * sum(xs) / len(xs), 1) if xs else None
    return {
        "answerable_questions": len(pos),
        "hit_rate": pct([i["target"] in a["chosen"] for i, a in pos]),
        "exact_rate": pct([a["chosen"] == [i["target"]] for i, a in pos]),
        "missed_as_not_documented": pct([not a["chosen"] for _, a in pos]),
        "mean_sentences_returned": round(statistics.fmean(len(a["chosen"]) for _, a in pos), 2) if pos else None,
        "unanswerable_questions": len(neg),
        "correct_not_documented": pct([not a["chosen"] for _, a in neg]),
        "keyword_fallback_rate": pct([a["method"] == "keywords" for _, a in pos + neg]),
        "mean_seconds": round(statistics.fmean(a["seconds"] for a in answers), 3) if answers else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, default=Path("splits/train1000-holdout400-seed42.json"))
    parser.add_argument("--writer", nargs=2, metavar=("URL", "MODEL"), required=True)
    parser.add_argument("--gatekeeper", nargs=3, action="append", metavar=("NAME", "URL", "MODEL"), default=[])
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    repo = ObservationRepository(CDMArchive(args.archive))
    cases = json.loads(args.split.read_text())["train"]           # never the holdout
    items = build_items(repo, cases, args.n, args.seed, tuple(args.writer))
    gatekeepers = {name: (url, model) for name, url, model in args.gatekeeper}
    gatekeepers["keywords"] = (None, None)
    report = {"patients": len({i["case"] for i in items}), "questions": len(items), "writer": args.writer[1],
              "gatekeepers": {}}
    records = {}
    for name, gk in gatekeepers.items():
        with ThreadPoolExecutor(16) as pool:
            answers = list(pool.map(lambda item: answer(repo, item, gk), items))
        report["gatekeepers"][name] = score(items, answers)
        records[name] = [{"case": i["case"], "kind": i["kind"], "target": i["target"], **a}
                         for i, a in zip(items, answers)]
    if args.output:
        args.output.write_text(json.dumps({"report": report, "records": records}, indent=1) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
