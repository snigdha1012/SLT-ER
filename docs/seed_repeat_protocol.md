# Second stochastic replicate: engine seed 1

Repeat each of the four existing model conditions once on all 400 saved holdouts.
Keep patient selection and order fixed (split seed 42). This is a generation
replicate, not a new data split. Each repeat uses six A6000s, six TP=1 replicas,
four workers per replica, the same pinned weights, tools, prompts, scorer,
sampling parameters, and model-specific thinking mode as its first run.

The first runs used vLLM 0.29.0's default engine seed 0. The repeats explicitly
launch all six replicas with `--seed 1`; this is recorded and checked against
live process arguments before launch. Requests remain unseeded individually,
as in the first runs. Server-global random state changes; concurrent scheduling
can still affect outputs. Neither seed label guarantees bitwise replay of an
online run. See [vLLM reproducibility documentation](https://docs.vllm.ai/en/latest/usage/reproducibility/).

For the completed seed-1 experiments, the controller reconstructed each model's
recorded server arguments and only added the engine seed. It warms every replica before timing, records the serving
environment and timer, runs all 400 cases once, and independently audits each
run. It never replaces original results or silently retries a failed case.

Report both accuracy values, their arithmetic mean and range, both wall times,
completion failures, and each hardware/thinking setting. With only two runs,
the observed spread is descriptive; it is not a precise estimate of run-to-run
variance. Preserve the fixed scorer and include all failures in each denominator.

## Commands

Set `CDM_ARCHIVE` to the local MIMIC-CDM ZIP. With GPUs 0–5 and ports 8000–8005
available, the controller reproduces the recorded deployments sequentially:

```bash
.venv-harness/bin/python scripts/repeat_baselines.py "$CDM_ARCHIVE" \
  --seed 1 --runs runs/baseline-qwen3-30b-a3b-400 \
  runs/baseline-qwen35-9b-400 runs/baseline-gemma4-12b-400 runs/baseline-400
```

Existing repeat directories are deliberately rejected to preserve completed or
partial attempts. This command has already completed for seed 1. Use a new seed
for a newly authorized replicate; do not delete artifacts to rerun a scored case.

Regenerate the comparison from the eight audited runs:

```bash
.venv/bin/python scripts/report_seed_repeats.py \
  runs/baseline-400 runs/baseline-qwen35-9b-400 \
  runs/baseline-gemma4-12b-400 runs/baseline-qwen3-30b-a3b-400 \
  --seed 1 --output docs/seed_comparison.md
```

The report checks model revisions, deployment arguments excluding engine seed,
clinical instructions, scoring/source hashes, patient order, GPU layout, timing
hashes, and session uniqueness before writing the comparison.

## Moving the checkout

The controller now replaces historical interpreter and weight paths with the
current checkout's locations, supports explicit path overrides, and verifies
model-file hashes before a real run. Use `--dry-run` first. The completed seed-1
runs predate this portability change and retain their original manifests. See
[operations](operations.md) for all path options and cross-host comparison limits.
