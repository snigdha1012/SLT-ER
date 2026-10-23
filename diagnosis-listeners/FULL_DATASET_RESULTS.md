# Full dataset results

Completed all **2,400 admissions** with Qwen3-4B on Miata GPU 7: **7,200 scheduled listener continuations**. The saved split supplied 1,000 training cases; skills were then frozen for 1,400 nontraining cases. The saved 400-case holdout is patient-disjoint from training. Five admissions in the other 1,000-case group share patients with training.

| Prefix | Correct / all 2,400 | Accuracy | Failures | Main-agent agreement (valid pairs) | 400-case holdout accuracy |
|---|---:|---:|---:|---:|---:|
| 25% | 953/2400 | 39.71% | 99 | 1837/2189 (83.92%) | 137/400 (34.25%) |
| 50% | 944/2400 | 39.33% | 128 | 1870/2170 (86.18%) | 141/400 (35.25%) |
| 75% | 992/2400 | 41.33% | 120 | 1940/2179 (89.03%) | 144/400 (36.00%) |

Failures count as incorrect in accuracy. Agreement excludes pairs without valid answers from both the listener and main agent.

## Accuracy by disease class, all cases

| Disease | Cases | 25% | 50% | 75% |
|---|---:|---:|---:|---:|
| appendicitis | 957 | 2.82% | 3.45% | 5.43% |
| cholecystitis | 648 | 73.30% | 76.85% | 79.48% |
| diverticulitis | 257 | 84.82% | 83.27% | 86.38% |
| pancreatitis | 538 | 43.31% | 36.99% | 37.73% |

## Consensus and skill updates

Main-agent correctness: 1020/2400 (42.50%). Main-agent format/execution failures: 130.
Consensus correctness: 967/2400 (40.29%); abstentions: 110.
Training published 898 skill updates; 507 followed incorrect consensus. Gold labels were withheld from reflection. These updates are consensus pseudo-labels, not verified correct supervision. The experiment does not establish that the skill updates improved accuracy.

## Execution and verification

The first 107 cases used sequential listeners. After the user requested batching, their records were retained byte for byte, and the remaining 2,293 cases used concurrent listeners. Training cases stayed ordered; frozen evaluation ran up to four cases concurrently. Actual peak HTTP concurrency was eight. The change is journaled in `execution-segments.json` and the CSV exports.
All 24 workflow tests passed. The full artifact audit passed: 2,400 archive cases covered, 7,200 listeners scheduled, 347 listener failures retained, and 29,582 request records checked. One transport request was interrupted during the batching migration and its timing remains explicitly unverified. The job exited with code 0. GPU 7 was released after completion.

## Local artifacts

- [Detailed results by split](runs/full-dataset-2400/fraction-results.md)
- [25% summary](runs/full-dataset-2400/fraction-25/summary.json)
- [50% summary](runs/full-dataset-2400/fraction-50/summary.json)
- [75% summary](runs/full-dataset-2400/fraction-75/summary.json)
- [Full artifact audit](runs/full-dataset-2400/audit.json)
- [Final skill rules](runs/full-dataset-2400/final-skills.json)

Each fraction directory contains predictions CSV, evidence JSONL, and correct-answer evidence JSONL. Those files link to complete listener observations and citations. Clinical artifacts remain local and ignored by Git.
