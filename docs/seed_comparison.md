# Two-seed baseline comparison

Each model ran twice on the same 400 held-out patients, with engine seeds 0 and 1.
The data split remains seed 42. Every run passed the independent artifact audit;
all case sessions across these runs are distinct. Skills remained empty and frozen.

| Model | Seed 0 accuracy | Seed 1 accuracy | Mean accuracy | Range (percentage points) | Wall minutes, seed 0 / 1 | Mean wall minutes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen/Qwen3.8-27B-FP8 | 84.00% | 85.00% | 84.50% | 1.00 | 29.57 / 31.53 | 30.55 |
| Qwen/Qwen3.5-9B | 75.50% | 77.00% | 76.25% | 1.50 | 18.27 / 17.07 | 17.67 |
| google/gemma-4-12B-it | 74.25% | 74.75% | 74.50% | 0.50 | 29.38 / 32.42 | 30.90 |
| Qwen/Qwen3-30B-A3B-Instruct-2507-FP8 | 79.50% | 81.50% | 80.50% | 2.00 | 2.09 / 2.06 | 2.07 |

| Model | Weight format | Thinking | Total GPUs per run | GPUs per replica (TP) | Independent replicas | Workers per replica / total |
| --- | --- | --- | --- | ---: | ---: | --- |
| Qwen/Qwen3.8-27B-FP8 | Official FP8 | On (low requested) | 6 × A6000 (48 GB) | 1 | 6 | 4 / 24 |
| Qwen/Qwen3.5-9B | BF16 | On (low requested) | 6 × A6000 (48 GB) | 1 | 6 | 4 / 24 |
| google/gemma-4-12B-it | BF16 | On (low requested) | 6 × A6000 (48 GB) | 1 | 6 | 4 / 24 |
| Qwen/Qwen3-30B-A3B-Instruct-2507-FP8 | Official FP8 | Off (native) | 6 × A6000 (48 GB) | 1 | 6 | 4 / 24 |

| Model | Engine seed | Correct | Accuracy | Wall seconds | Non-completions | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen/Qwen3.8-27B-FP8 | 0 | 336/400 | 84.00% | 1774.082 | 1 | 681,024 |
| Qwen/Qwen3.8-27B-FP8 | 1 | 340/400 | 85.00% | 1891.743 | 1 | 680,454 |
| Qwen/Qwen3.5-9B | 0 | 302/400 | 75.50% | 1096.017 | 4 | 772,655 |
| Qwen/Qwen3.5-9B | 1 | 308/400 | 77.00% | 1024.437 | 4 | 749,906 |
| google/gemma-4-12B-it | 0 | 297/400 | 74.25% | 1762.605 | 45 | 838,770 |
| google/gemma-4-12B-it | 1 | 299/400 | 74.75% | 1945.252 | 34 | 801,891 |
| Qwen/Qwen3-30B-A3B-Instruct-2507-FP8 | 0 | 318/400 | 79.50% | 125.157 | 0 | 87,624 |
| Qwen/Qwen3-30B-A3B-Instruct-2507-FP8 | 1 | 326/400 | 81.50% | 123.529 | 0 | 85,845 |

Wall time includes data validation, model/tool sessions, and scoring; it excludes
model loading, compilation, warmup, and subsequent auditing. Timers use process
start and summary-write timestamps with approximately one second uncertainty.
All wall times measure six-GPU throughput. Each full model fits on one card;
the six replicas process different cases. These are not single-GPU runtimes.

The engine seed controls server-global random state; individual requests remain
unseeded, and online scheduling can affect outputs. Two runs provide descriptive
spread, not a reliable variance estimate or a guarantee of bitwise reproducibility.
The same 400 patients occur in both runs, so this is not an 800-patient test set.
Mean accuracy is the arithmetic mean of the two run accuracies.

FP8 on these Ampere GPUs uses fallback kernels. Thinking mode, tokenizers, and
output lengths also differ across models; speed differences cannot be attributed
to active parameter count alone. The frozen scorer evaluates primary diagnosis,
not treatment quality. All non-completions count as incorrect. No holdout results
were used to modify prompts, skills, sampling settings, or the scorer.
See [repeat protocol](seed_repeat_protocol.md) and [first-run comparison](model_comparison.md).

Local artifacts:

- `runs/baseline-400`: complete traces, manifest, timing, scores, and independent audit.
- `runs/baseline-400-seed1`: complete traces, manifest, timing, scores, and independent audit.
- `runs/baseline-qwen35-9b-400`: complete traces, manifest, timing, scores, and independent audit.
- `runs/baseline-qwen35-9b-400-seed1`: complete traces, manifest, timing, scores, and independent audit.
- `runs/baseline-gemma4-12b-400`: complete traces, manifest, timing, scores, and independent audit.
- `runs/baseline-gemma4-12b-400-seed1`: complete traces, manifest, timing, scores, and independent audit.
- `runs/baseline-qwen3-30b-a3b-400`: complete traces, manifest, timing, scores, and independent audit.
- `runs/baseline-qwen3-30b-a3b-400-seed1`: complete traces, manifest, timing, scores, and independent audit.
