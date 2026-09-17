# Interactive baseline: 400 held-out cases

The fixed baseline scored **318/400 (79.50%)**
on the primary-diagnosis metric. The Wilson 95% interval is **75.3%–83.2%**;
macro accuracy is **74.9%**.

This is one run of `Qwen/Qwen3-30B-A3B-Instruct-2507-FP8` through DeepSeek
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
| Appendicitis | 178 | 170 | 95.5% |
| Cholecystitis | 81 | 62 | 76.5% |
| Diverticulitis | 46 | 33 | 71.7% |
| Pancreatitis | 95 | 53 | 55.8% |

Completion statuses: `{"completed": 400}`.
Non-completion reasons: `{}`.
Unparseable final answers: **1**.
Non-strict formatting, including unparseable answers: **1**.
Unknown tool attempts rejected by Harness: `{"imaging": 3, "laboratory_tests": 6, "physical_examination": 155}`.
Non-completed cases receive no accuracy credit and remain in the denominator.

Tool counts include attempted calls, including any rejected unknown names.

| Tool | Attempts | Cases with an attempt |
| --- | ---: | ---: |
| mcp__clinical__physical_examination | 398 | 398 |
| mcp__clinical__laboratory_tests | 805 | 399 |
| mcp__clinical__imaging | 483 | 400 |
| physical_examination | 155 | 155 |
| laboratory_tests | 6 | 5 |
| imaging | 3 | 3 |
| skill | 151 | 68 |

Mean model steps: **5.64**.
Mean case latency under concurrent execution: **6.5 seconds**.
Total wall-clock duration for all 400 cases and automatic scoring:
**2.09 minutes (125.2 seconds)**.
Started: `2026-09-17T20:10:18.410000+00:00`; finished: `2026-09-17T20:12:23.567144+00:00`.
This spans baseline process launch through the summary write, including data
validation, with 24 workers across six GPUs. Model setup and the later independent
audit are excluded. The start was recovered from Linux process accounting while
the run was live; allow about one second of timestamp uncertainty. Individual case
latencies overlap and must not be summed to obtain wall-clock duration.
Total input tokens: **5,744,778**;
total output tokens, including reasoning: **87,624**.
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
`none (non-thinking model)`,
with 4,096 output tokens per step and a 16,384-token context. There is only one
generation run, so the confidence interval describes uncertainty across these
cases, not variability across stochastic reruns. Do not use holdout errors as
feedback for subsequent skill learning.

## Provenance and local artifacts

- Experiment source commit: `af7f824c401085c6592a01c733ad2e734c8f8062`.
- Model revision: `5a5a776300a41aaa681dd7ff0106608ef2bc90db`.
- Serving versions: `{"flashinfer-python": "0.6.18", "torch": "2.13.0+cu129", "transformers": "5.17.0", "vllm": "0.29.0+cu129"}`.
- Harness SDK/runtime: `0.1.5rc1`.
- Manifest SHA-256: `7f7d52471716f0b2c7b42035984714e7f038a5175c9c11370a6a98851b420fff`.
- Local run: `runs/baseline-qwen3-30b-a3b-400`.
- `summary.json`: aggregate metrics; `case_results.csv`: case-level results.
- `audit.json`: verification and artifact hashes; `manifest.json`: frozen configuration.
- `timing.json`: start/end timestamps, total wall time, and timing provenance.
- `cases/*/events.jsonl`: full Harness traces; `cases/*/prediction.json`: scored outputs.

Case-level files and clinical text remain outside Git. This report contains only
aggregate results. Re-run `scripts/audit_baseline.py` before regenerating it.
