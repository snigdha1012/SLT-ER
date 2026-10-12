# Miata personalized-advice Gemma experiment

These scripts record the deployment started on 2026-10-12. They use account-specific
absolute paths; review the constants before starting a separate deployment.
Do not run them over an existing training directory or reuse a running GPU.

- Student: official BF16 Gemma 4 12B-it, revision
  `707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7`, thinking off, `gemma4` parsers, GPU 6.
- Teacher: Qwen3.8-27B-FP8, revision
  `017b9c7af6b5689d5dd426a76e0bc077eb5ca20a`, thinking on, GPU 7.
- Both training engines use seed 2. Diagnosis uses 16K context; reflection and
  advice use 64K. All use 4096 output tokens and 900 seconds.
- Student reflection explicitly enables unlimited steps. Diagnosis, teacher advice
  and holdout retain 20 steps. The prompt and other scientific settings follow the
  Vista personalized experiment, except the student and unlimited reflection.
- Three-case preflight and audit precede independent empty-library training on
  250 cases. Training audit precedes frozen 400-case holdout at inference seeds
  0 and 1. This script schedules one learning seed, not two.
- Source is pinned to `dcf2dabe8092891c67fd95a0cf982f96c4390a1c`, cloned into
  the experiment directory. Updating the orchestration repository does not change
  this pinned experiment source.

The setup script downloads both models into the user's own directory and installs
vLLM 0.31.0 CUDA 12.9. It pins torchcodec to its CUDA 12.9 build because the default
resolver selected an incompatible CUDA 13 binary during the original setup.
Hugging Face access to Gemma must already be configured. The existing user-owned
Harness environment and authorized MIMIC archive are prerequisites.

```bash
/data/yx6637/LLM/.conda/bin/python scripts/miata/setup_gemma_personalized.py --detach
# Wait for SETUP_COMPLETE in the experiment's setup.log, then:
.venv-harness/bin/python scripts/miata/run_gemma_personalized.py --detach
```

Outputs: `/data/yx6637/gemma-personalized-vista-match-20261012`.
The launcher checks GPU memory before starting each service and refuses to
overwrite an existing preflight. Model manifests, commands, resolved configs,
audits and logs are retained. Mid-run recovery requires inspection; this is not
an unattended resume script. Model data and patient artifacts are not included
in this repository.

Deployment validation: unlimited-reflection unit tests passed (6 tests), scripts
compiled, both GPU services became ready, and the three-case preflight audit
passed before the formal run began. The full 250-case run and holdout were still
in progress when these deployment scripts were recorded.
