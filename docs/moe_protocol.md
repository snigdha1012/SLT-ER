# Qwen3 MoE baseline protocol

Selected before the new holdout run, following the user's request to measure
whether a model with approximately 3B active parameters is faster.

## Model

Use official [Qwen3-30B-A3B-Instruct-2507-FP8](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507-FP8),
revision `5a5a776300a41aaa681dd7ff0106608ef2bc90db`. The underlying
[official model card](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507)
specifies 30.5B total parameters and 3.3B active parameters, selecting 8 of 128
experts. All expert weights still need storage; active parameter count does not
mean only 3.3B parameters occupy GPU memory.

The existing local BF16 checkpoint is larger than one 48 GB A6000. Use the
publisher's FP8 checkpoint to attempt the same single-GPU-per-replica setup as
previous runs. Validate Ampere kernel compatibility and memory before launch;
record any necessary deployment deviation explicitly.

This Instruct-2507 model is non-thinking only. Disable the reasoning parser and
reasoning-effort API field, and use the native Hermes tool parser. Keep the
clinical system prompt, tools, observation boundary, empty skill library, and
scorer unchanged. Do not represent this as an equal-thinking-budget comparison.
Fewer generated tokens may contribute to end-to-end speed improvements.

## Fixed experiment

Use all 400 saved holdouts, fresh sessions, no feedback or learning, no retries
of scored failures, 16,384 context tokens, 4,096 output tokens per step,
20 model steps, and 900 seconds per case. Keep temperature 1.0, top-p 0.95, and
top-k 20 fixed; these differ from this model's recommended sampling defaults.

Target six A6000 GPUs, six independent TP=1 model replicas, and four workers per
replica (24 total). Run synthetic checks and four training-side cases before
starting the holdout. Time process launch through automatic summary writing,
excluding downloading, loading, compilation, and subsequent independent auditing.

Compare accuracy, completion failures, output tokens, and total wall time with
all three previous baselines. Clearly label total GPUs, tensor parallelism,
replica count, quantization, and thinking mode for every setting. The speed ratio
measures complete deployments, not the causal effect of MoE architecture alone.

## Pre-run compatibility findings

The first TP=1 replica loaded about 29.53 GiB of model weights using vLLM's
Marlin FP8 linear and MoE backends. Transient allocation warnings occurred during
weight conversion, but loading and CUDA-graph warmup completed. Four training-side
cases completed with valid final answers and the clinical tools in about 5–6
seconds each. One incorrectly named tool attempt was rejected by Harness and
the model recovered. The expanded integration suite passed 19 tests, including
verification that non-thinking requests omit the reasoning-effort field.

The existing extreme repeated-word stress test produced 24 HTTP responses but
only 21 exact correct answers; diagnostics showed an incorrect answer, extra
formatting, and a repetition ending at the synthetic 32-token cap. This is
retained as a model-output limitation, not reported as a clean accuracy pass.
An additional varied long-text test passed 24/24 with zero transport errors.
These synthetic findings do not change the clinical prompt, scorer, or budgets.
