# Clinical Agent Improvement Loop

## Core Idea

Study whether a clinical agent improves by updating its skill library after
receiving feedback, without changing model parameters. Compare how different
feedback signals shape skill evolution and performance on unseen cases.

## Setup

- **Agent:** [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness),
  using file-based skills. Start a new session for every case and carry over only
  the skill library, not previous conversations.
- **Dataset:** [MIMIC-CDM](https://github.com/paulhager/MIMIC-Clinical-Decision-Making-Dataset),
  containing 2,400 abdominal pathology cases. The initial experiment uses 100
  training cases and 400 held-out cases, with no patient overlap.
- **Models:** Local inference through vLLM. We have evaluated Qwen3.8-27B-FP8,
  Qwen3.5-9B, Gemma4-12B, and Qwen3-30B-A3B-Instruct-2507-FP8 as baseline candidates.
- **Hardware:** Six RTX A6000 GPUs (48 GB each). Each baseline used one complete
  model per GPU, with six independent replicas processing cases concurrently.

## Improvement Loop

The planned training loop is simple: the agent completes a case, receives
feedback, reflects, and updates its skill library. The next case starts in a
fresh session with the revised library.

Save skill versions and execution traces separately. The agent can use the
current case and its skill library, but cannot access previous cases, hidden
answers, or historical traces. This lets us study whether improvements come
from the skills it develops.

## Feedback Conditions

Start with correct/incorrect feedback only. Later compare this with similar
solved cases, relevant clinical guidelines, and targeted feedback from a stronger
LLM. Each condition uses the same student and training cases but maintains a
separate skill library. These are different forms of supervision, not all scalar
rewards.

## Evaluation

Evaluate early, intermediate, and final skill versions on the same 400 held-out
cases, with no feedback or skill updates during testing. Holdout results must not
guide training.

Show both the performance curve as training cases accumulate and concrete
examples of how skills change. The goal is to understand which feedback helps
the agent improve, how that improvement develops, and whether it transfers to
unseen cases.

## Current Progress

The baseline pipeline is complete: the agent reads a case history, requests
physical examination findings, laboratory tests, and imaging through clinical
tools, then returns a diagnosis and proposed treatment. The current score
measures primary-diagnosis accuracy; treatment quality is not scored.

All four models have completed two runs on the fixed 400-case holdout, using empty
skill libraries. See the [baseline comparison](docs/seed_comparison.md) for scores,
runtimes, and each model's GPU and thinking settings.

**The feedback and skill-update loop is the next step.** It has not been run yet.
The [implementation plan](docs/next_steps.md) starts with synthetic skill-editing
tests, followed by a training-only pilot.

## Getting Started

For local development, use Python 3.11+ and run from the repository root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/clinical-loop --help
```

These checks require neither GPUs nor clinical data. See
[Contributing](CONTRIBUTING.md) for Harness integration tests and
[Experiment operations](docs/operations.md) for data setup and model serving.
Clinical data, model weights, and case-level results are kept outside Git.
