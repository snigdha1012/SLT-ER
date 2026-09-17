# Interactive baseline: 400 held-out cases

The fixed baseline scored **299/400 (74.75%)**
on the primary-diagnosis metric. The Wilson 95% interval is **70.3%–78.8%**;
macro accuracy is **69.7%**.

This is one run of `google/gemma-4-12B-it` through DeepSeek
Harness, with clinical observation tools, a fresh runtime/session for every case,
and an empty frozen skill library. It includes all 400 saved holdouts. No feedback
or learning occurred. See [the exact protocol](baseline_protocol.md).

## Results

Hardware: **6 × RTX A6000 (48 GB each)**, with **one complete model per GPU
(TP=1)**, **six independent replicas**, and **4 workers per replica / 24 total**.
The model is not sharded across GPUs. Reported full-run wall time is for this
six-GPU setup; case latency is measured under concurrent load.

| Cohort | Cases | Correct | Accuracy |
| --- | ---: | ---: | ---: |
| Appendicitis | 178 | 166 | 93.3% |
| Cholecystitis | 81 | 41 | 50.6% |
| Diverticulitis | 46 | 34 | 73.9% |
| Pancreatitis | 95 | 58 | 61.1% |

Completion statuses: `{"completed": 366, "error": 1, "incomplete": 33}`.
Non-completion reasons: `{"StepBudgetExceeded": 1, "max-tokens": 33}`.
Unparseable final answers: **35**.
Non-strict formatting, including unparseable answers: **59**.
Unknown tool attempts rejected by Harness: `{}`.
Non-completed cases receive no accuracy credit and remain in the denominator.

Tool counts include attempted calls, including any rejected unknown names.

| Tool | Attempts | Cases with an attempt |
| --- | ---: | ---: |
| mcp__clinical__physical_examination | 375 | 364 |
| mcp__clinical__laboratory_tests | 771 | 379 |
| mcp__clinical__imaging | 462 | 339 |
| skill | 12 | 12 |

Mean model steps: **5.05**.
Mean case latency under concurrent execution: **83.4 seconds**.
Total wall-clock duration for all 400 cases and automatic scoring:
**32.42 minutes (1945.3 seconds)**.
Started: `2026-09-17T20:56:56.240000+00:00`; finished: `2026-09-17T21:29:21.492137+00:00`.
This spans baseline process launch through the summary write, including data
validation, with 24 workers across six GPUs. Model setup and the later independent
audit are excluded. The start was recovered from Linux process accounting while
the run was live; allow about one second of timestamp uncertainty. Individual case
latencies overlap and must not be summed to obtain wall-clock duration.
Total input tokens: **6,446,639**;
total output tokens, including reasoning: **801,891**.
Input token totals count repeated conversation prefixes on subsequent model steps.

## Verification

The independent artifact audit verified **400 cases and 400 unique sessions**,
zero train/holdout patient overlap, no unexpected tool catalogs, unchanged empty
skill trees, observation files matching the archive, and scores reproduced from
the saved raw responses. Source file hashes match the pre-run manifest.

Serving checks and their local evidence are recorded in the serving manifest
and experiment protocol. The Harness integration test exercises all three
clinical tools, reasoning replay, and session isolation with synthetic data.

## Interpretation and limits

This is an interactive primary-diagnosis baseline, not a reproduction of the
paper's full evaluator. The frozen scorer recognizes one cohort keyword in the
final JSON diagnosis and rejects negation/differential tokens. It is conservative:
qualifiers containing negation tokens can also lose credit. It does not apply the
upstream fuzzy or alternative-diagnosis matching, and treatment quality is not
scored. Full responses and tool traces are retained for transparent review.

Sampling used temperature 1.0, top-p 0.95, top-k 20, and reasoning effort
`low`,
with 4,096 output tokens per step and a 16,384-token context. There is only one
generation run, so the confidence interval describes uncertainty across these
cases, not variability across stochastic reruns. Do not use holdout errors as
feedback for subsequent skill learning.

## Provenance and local artifacts

- Experiment source commit: `67d6dacf5f7bd88e03506fe114bc3f4f4f40b369`.
- Model revision: `707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7`.
- Serving versions: `{"flashinfer-python": "0.6.18", "torch": "2.13.0+cu129", "transformers": "5.17.0", "vllm": "0.29.0+cu129"}`.
- Harness SDK/runtime: `0.1.5rc1`.
- Manifest SHA-256: `795d8eccabe7bdd755b57431019d4d189f33ccba17db185997cc6d6cf1f2d07e`.
- Local run: `runs/baseline-gemma4-12b-400-seed1`.
- `summary.json`: aggregate metrics; `case_results.csv`: case-level results.
- `audit.json`: verification and artifact hashes; `manifest.json`: frozen configuration.
- `timing.json`: start/end timestamps, total wall time, and timing provenance.
- `cases/*/events.jsonl`: full Harness traces; `cases/*/prediction.json`: scored outputs.

Case-level files and clinical text remain outside Git. This report contains only
aggregate results. Re-run `scripts/audit_baseline.py` before regenerating it.
