# Small-model comparison protocol

Selected on September 17, 2026, before generating any new holdout predictions.
The user requested two recent, smaller models and a speed comparison.

## Models and primary sources

- [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), official BF16,
  revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a`.
  The [official Qwen catalog](https://huggingface.co/Qwen/models) lists newer
  Qwen3.8 models at larger sizes; no official Qwen3.8 9B checkpoint was found.
- [google/gemma-4-12B-it](https://huggingface.co/google/gemma-4-12B-it), official
  BF16, revision `707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7`.
  Google's [release log](https://ai.google.dev/gemma/docs/releases) dates the
  12B Unified release to June 3, 2026. It is a closer size comparison to Qwen 9B
  than the E4B variant. No assumption of better clinical accuracy is made.

## Fixed comparison

Each model runs the same saved 400 cases once, with fresh Harness sessions,
empty frozen skills, no feedback, and unchanged clinical observation tools and
primary-diagnosis scorer. The existing 27B run remains unchanged and is the
reference. No prompts or scorers are tuned using holdout outputs.

Run models sequentially, each with six TP1 replicas on GPUs 0–5, four workers per
replica, and the same static assignment of cases. Keep vLLM 0.29.0+cu129 and the
Harness environment fixed. Use CUDA graphs, 16,384 context tokens, 4,096 output
tokens per step, 20 steps, and 900 seconds per case. Keep temperature 1.0,
top-p 0.95, and top-k 20 explicitly fixed, including for models whose supplied
generation config has different defaults.

Enable thinking through each model's native template and select its native
vLLM reasoning/tool parsers. The Harness sends the same low reasoning-effort
setting, but model families need not interpret it equivalently. Preserve thought
content across tool turns. Any compatibility adaptation must be validated with
synthetic requests or training-side cases and documented before holdout launch.

## Timing and interpretation

Warm up and validate all replicas before starting the baseline timer. Record
process start through the final summary write using `record_run_timing.py`.
Exclude downloads, model loading, compilation, and subsequent artifact auditing.
Report total wall time, mean case latency, output-token totals, completion
failures, accuracy over all 400, and the ratio of reference wall time to each
new wall time. A faster complete agent run is the primary speed endpoint.

This is a practical deployment comparison: the reference uses official FP8
weights on an A6000 Marlin fallback, while the small models use BF16. Different
architectures, tokenizers, generated trajectory lengths, and thinking semantics
also affect speed. The measured wall-time ratio is not an isolated parameter-count
or inference-kernel benchmark. A single stochastic run does not establish a
statistically reliable ranking of model quality.

Audit each completed run independently and retain its complete local artifacts.
Aggregate reports may be committed; patient data and per-case traces remain ignored.
