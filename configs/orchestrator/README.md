# MAI-DxO-style orchestrator

An inference condition after the MAI Diagnostic Orchestrator
([Nori et al., 2025](https://arxiv.org/abs/2506.22405)). The diagnosis model works each case
in rounds inside one DeepSeek Harness session. Each round ends with a
`DECISION: {"action", "leading_diagnosis", "confidence"}` line; the orchestrator then either
runs another round or asks for the usual final JSON, so scoring is unchanged. After
`max_rounds` rounds, it forces a final answer.

## Versions

Pass the `solve-*.toml` file as `--config` (model, prompt, 32K context) and the matching
`panel-*.toml` file as `--orchestrator` (round rules).

| Version | Files | Prompt | What changes |
| --- | --- | --- | --- |
| v1 | `solve.toml`, `panel.toml` | [panel.md](../../src/clinical_skill_loop/orchestrator/prompts/panel.md) | Five personas role-played by one model; at least 2 evidence rounds; one Challenger review before a diagnosis |
| v1 ablation | `solve.toml`, `panel-no-challenger.toml` | panel.md | v1 without the Challenger review |
| v2 | `solve-v2.toml`, `panel-v2.toml` | [panel-v2.md](../../src/clinical_skill_loop/orchestrator/prompts/panel-v2.md) | No Challenger review; 1 evidence round; up to 4 observations per round; a workup gate that names missing core evidence |
| v3 | `solve-v3.toml`, `panel-v3.toml` | [panel-v3.md](../../src/clinical_skill_loop/orchestrator/prompts/panel-v3.md) | One diagnostic agent, no personas, for the hidden history. Actions: `ask_questions`, `request_tests`, `diagnose`. The gate also requires a history question, a `list_imaging` call, and reading each listed abdominal CT, ultrasound, MRCP or MRI |
| MAI-DxO | `solve-mai-dxo.toml`, `panel-mai-dxo.toml` | [panel-mai-dxo.md](../../src/clinical_skill_loop/orchestrator/prompts/panel-mai-dxo.md) | The paper's personas verbatim; at most 5 questions and 3 tests per round; a diagnosis once confidence reaches the threshold. None of our gates. Meant for `--benchmark sdbench` |

## Round settings

| Setting | Meaning |
| --- | --- |
| `max_rounds` | Rounds before a final answer is forced |
| `min_evidence_rounds` | Rounds with ordered observations before `diagnose` is accepted (0 allowed) |
| `confidence_threshold` | Minimum confidence for `diagnose` |
| `max_tests_per_round` | Observations the agent may order per round |
| `challenger_review` | Hold one Challenger review before accepting `diagnose` |
| `workup_check`, `max_workup_nudges` | Send the agent back for missing core evidence, at most this many times |
| `history_check`, `imaging_list_check` | v3 gate: require a history question and a `list_imaging` call (both need `workup_check`) |
| `budget_usd` | Optional spending limit, using the rough cost table in [costs.py](../../src/clinical_skill_loop/orchestrator/costs.py) |

Each round that asks questions also adds a $300 visit. In SDBench mode, test prices come from
the benchmark's CPT table instead.

## Run

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config configs/orchestrator/solve-v3.toml --orchestrator configs/orchestrator/panel-v3.toml \
  --split splits/train1000-holdout400-seed42.json --partition holdout \
  --serving-manifest serving.json --workers-per-endpoint 16 --output runs/orchestrator-v3-seed0
.venv-harness/bin/python scripts/evaluation/report_orchestrator.py runs/
```

Serve the model with `MAX_MODEL_LEN>=32768`. `max_steps` applies per round. Each case records
its rounds, stop reason, ledger and estimated cost under `orchestrator` in `prediction.json`.
Harness sessions start 2 seconds apart, and each may take up to 180 seconds to initialize.
Before these limits, 32 sessions starting together often failed at start-up.
