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

The new controller reconstructs each model's recorded server arguments and only
adds the engine seed. It warms every replica before timing, records the serving
environment and timer, runs all 400 cases once, and independently audits each
run. It never replaces original results or silently retries a failed case.

Report both accuracy values, their arithmetic mean and range, both wall times,
completion failures, and each hardware/thinking setting. With only two runs,
the observed spread is descriptive; it is not a precise estimate of run-to-run
variance. Preserve the fixed scorer and include all failures in each denominator.
