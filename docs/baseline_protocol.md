# Frozen baseline protocol

This milestone runs the saved 400 holdouts with the unmodified student and an
empty skill library. It precedes skill learning, as explicitly requested. No
feedback, reflection, skill edits, or training updates occur in this run.

## Agent and data

Each case starts a new DeepSeek Harness SDK runtime, a new session UUID, a new
Harness home, and a new empty skill directory. The runtime's minimal profile is
patched to remove shell tools, the default provider, session-title generation,
and DeepSeek session-log uploads. It uses the local pi-ai provider route and a
case-specific stdio MCP server. Personal and bundled skill roots are disabled.

The four exposed tools are `mcp__clinical__physical_examination`,
`mcp__clinical__laboratory_tests`, `mcp__clinical__imaging`, and Harness's `skill`
loader. The empty library provides no skills to load. There are no filesystem,
shell, web, patient-lookup, history, or answer tools. Every request's tool catalog
is checked against this allowlist; an unexpected catalog fails the case.

The initial prompt contains only the history of present illness. Tools return
the current case's physical examination, requested lab results, and selected
radiology reports. Patient and admission identifiers are stripped from observation
objects. Hidden cohort labels remain in the controller's split/scoring records.
The observation reader never reads discharge diagnoses, ICD diagnoses, or
discharge procedures. MCP accepts no arbitrary paths or case identifiers.

The [original framework](https://github.com/paulhager/MIMIC-Clinical-Decision-Making-Framework/tree/e1b4a5228531ef9fa77bf57189fc5828d27acdcb)
supplies the reference tool behavior and static panel/modality mappings. We use
structured function calls, deterministic lab names/abbreviations, and explicit
missing-data responses. Imaging returns the next matching report in archive
order on repeated requests, following the reference retrieval behavior. The
derived archive omits timestamps, so we do not assert reconstructed chronology.
Microbiology is not separately exposed, consistent with the reference laboratory
retrieval function's laboratory-table lookup. No diagnostic-guideline tool is
enabled for this baseline.

## Model and budgets

- Official `Qwen/Qwen3.8-27B-FP8`, revision
  `017b9c7af6b5689d5dd426a76e0bc077eb5ca20a`.
- vLLM `0.29.0+cu129`, PyTorch `2.13.0+cu129`; A6000 FP8 Marlin weight-only path,
  BF16 activations, automatic KV dtype, text-only loading.
- 16,384-token context; at most 4,096 generated tokens per model step;
  `reasoning_effort=low`, with reasoning replay preserved across tool calls.
- Model generation defaults: temperature 1.0, top-p 0.95, top-k 20. The synthetic
  server checks use temperature zero and thinking disabled; those checks are
  distinct from the actual baseline's thinking-enabled generation settings.
- At most 20 model steps and a 900-second case wall-time budget. Truncated,
  timed-out, or infrastructure-failed cases remain in the denominator and are
  reported separately. There is no silent clinical retry or best-of-N selection.
- Up to six single-GPU servers and four independent case workers per server.
  CUDA graphs are enabled after the batched serving smoke test. GPU IDs, effective
  arguments, package locks, and model file hashes are retained in run provenance.

Sampling is stochastic. The saved split seed fixes membership and order; it is
not a claim of bitwise deterministic GPU generation. A single baseline run
estimates performance under this fixed protocol. Future comparisons must retain
these settings and preferably include repeated generation seeds/runs.

## Metric

The final answer must be one JSON object with nonempty string fields `diagnosis`
and `treatment`. The primary endpoint is the single primary diagnosis. Scoring
checks only the diagnosis field for one unambiguous cohort name: appendicitis,
cholecystitis, diverticulitis, or pancreatitis. Negated or multiple cohort names
receive no credit. Non-cohort diagnoses are incorrect; malformed JSON is also
reported as a format failure. A surrounding Markdown JSON fence is accepted.
Training-side tests showed that the model sometimes prefixes the JSON with
explanatory prose. The frozen extractor accepts exactly one final answer object
with such a prefix and reports non-strict formatting separately. It rejects
multiple answer objects or commentary after the object. Only the final object's
diagnosis field is scored; diagnoses mentioned in preceding prose earn no credit.

This is a clearly defined **interactive primary-diagnosis baseline**, not a
claim to reproduce the paper's entire evaluator. The upstream evaluator uses
fuzzy/alternative diagnosis matching and additional treatment, test-selection,
and timing scores. Treatment text and full trajectories are retained for later
analysis, but are not assigned a clinical quality score here. We do not reveal
the four candidate cohort names in the agent prompt.

Report accuracy over all 400 cases, Wilson 95% interval, per-cohort and macro
accuracy, completion/format failures, tool counts, model steps, token usage,
latency, and skill-hash invariance. Freeze the scoring code before holdout
execution; do not alter it in response to observed accuracy.

## Reproduction

```bash
uv venv .venv-harness
uv pip install --python .venv-harness/bin/python -r requirements/harness.lock.txt
uv venv .venv-serving
uv pip install --python .venv-serving/bin/python \
  --extra-index-url https://download.pytorch.org/whl/cu129 \
  -r requirements/serving.lock.txt
```

For each selected GPU, start a separate server with its own port:

```bash
CUDA_HOME="${CUDA_HOME:?Set CUDA_HOME to your compatible CUDA toolkit}" \
  GPU_IDS=0 PORT=8000 \
  EAGER_MODE=0 MAX_NUM_SEQS=4 \
  VLLM_BIN="$PWD/.venv-serving/bin/vllm" \
  MODEL_PATH="$PWD/models/Qwen3.8-27B-FP8" \
  bash scripts/serve_vllm.sh
```

The explicit CUDA compiler path matters: this machine's `/usr/bin/nvcc` is too
old for the installed FlashInfer build. Package executables such as `ninja` are
resolved from the serving environment by the launch script. No driver or shared
Python installation was modified.

```bash
.venv-harness/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/check_inference.py \
  --endpoint http://127.0.0.1:8000/v1 --output artifacts/stability.json
.venv-harness/bin/python -m clinical_skill_loop.baseline "$CDM_ARCHIVE" \
  --partition holdout --workers-per-endpoint 4 \
  --endpoints http://127.0.0.1:8000/v1 http://127.0.0.1:8001/v1 \
    http://127.0.0.1:8002/v1 http://127.0.0.1:8003/v1 \
    http://127.0.0.1:8004/v1 http://127.0.0.1:8005/v1 \
  --serving-manifest artifacts/serving-manifest.json \
  --output runs/baseline-400
```

The controller writes its immutable configuration manifest before any case.
Case directories retain input observations, the effective Harness patch, a
durable JSONL event trace, before/after skill snapshots, raw runtime result, and
scored prediction. All remain Git-ignored. A rerun with the same source and
configuration reuses completed prediction files. A partially written case without
a prediction requires explicit inspection before recovery; it is never silently
overwritten. Progress messages omit clinical answers and accuracy until the run
finishes.
