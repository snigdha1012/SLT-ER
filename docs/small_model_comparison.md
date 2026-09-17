# Small-model baseline comparison

Each model attempted the same 400 held-out cases once through DeepSeek Harness,
using six A6000 GPUs, 24 concurrent workers, fresh sessions, identical clinical
tools and prompts, and empty frozen skills. All runs passed the independent
artifact audit. Non-completions remain incorrect in the 400-case denominator.

| Model | Total GPUs per run | GPUs per replica | Independent replicas | Workers per replica / total |
| --- | --- | --- | ---: | --- |
| Qwen/Qwen3.8-27B-FP8 | 6 × A6000, 48 GB each | 1 (TP=1) | 6 | 4 / 24 |
| Qwen/Qwen3.5-9B | 6 × A6000, 48 GB each | 1 (TP=1) | 6 | 4 / 24 |
| google/gemma-4-12B-it | 6 × A6000, 48 GB each | 1 (TP=1) | 6 | 4 / 24 |

| Model | Correct | Accuracy | Wall minutes | Speedup vs 27B | Mean case seconds | Non-completions | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen/Qwen3.8-27B-FP8 | 336/400 | 84.00% | 29.57 | 1.00× | 89.3 | 1 | 681,024 |
| Qwen/Qwen3.5-9B | 302/400 | 75.50% | 18.27 | 1.62× | 54.0 | 4 | 772,655 |
| google/gemma-4-12B-it | 297/400 | 74.25% | 29.38 | 1.01× | 87.1 | 45 | 838,770 |

| Model | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis |
| --- | ---: | ---: | ---: | ---: |
| Qwen/Qwen3.8-27B-FP8 | 97.8% | 64.2% | 82.6% | 75.8% |
| Qwen/Qwen3.5-9B | 94.9% | 58.0% | 67.4% | 57.9% |
| google/gemma-4-12B-it | 91.6% | 50.6% | 69.6% | 64.2% |

Wall time includes data validation, all model/tool sessions, and automatic
scoring. It excludes downloading, server startup/compilation, and subsequent
auditing. Mean case latency overlaps across workers. The timer uses OS process
start and summary-file write timestamps, with about one second uncertainty.
Each replica holds the entire model on one GPU; the six GPUs process separate
cases. No model is sharded across multiple GPUs. These full-run wall times are
six-GPU throughput measurements, not single-GPU runtimes. Mean case latency is
also measured under four-worker contention, not as an isolated single request.

The reference uses official FP8 weights with an Ampere Marlin fallback; the new
models use official BF16 weights. Different tokenizers, thinking behavior, and
trajectory lengths affect runtime. These are practical deployment speedups,
not isolated kernel benchmarks. This is one stochastic run per model.

The frozen scorer evaluates one primary diagnosis in the final JSON; treatment
quality is not scored. Its conservative negation rule and output-format policy
remain unchanged. See [comparison protocol](small_model_protocol.md) and
[original scoring protocol](baseline_protocol.md) for details. These holdout
results must not become feedback for skill learning.

Local artifacts:

- `runs/baseline-400`: manifest, timing, scores, audit, and complete traces.
- `runs/baseline-qwen35-9b-400`: manifest, timing, scores, audit, and complete traces.
- `runs/baseline-gemma4-12b-400`: manifest, timing, scores, audit, and complete traces.
