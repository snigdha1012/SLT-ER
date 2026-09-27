# MAI-DxO-style panel orchestrator

An inference condition after the MAI Diagnostic Orchestrator
([Nori et al., 2025](https://arxiv.org/abs/2506.22405)). The diagnosis model works
each case as a virtual panel in rounds inside one DeepSeek Harness session:

- **Dr. Hypothesis** keeps a top-3 differential with probabilities.
- **Dr. Test-Chooser** orders at most `max_tests_per_round` observations per round.
- **Dr. Challenger** names contradicting evidence and a falsifying observation.
- **Dr. Stewardship** avoids redundant or low-yield requests. A rough cost table
  is in [costs.py](../../src/clinical_skill_loop/orchestrator/costs.py). The optional
  `budget_usd` enforces a spending limit.
- **Dr. Checklist** checks test names and consistency. The orchestrator gives it a
  ledger of observations already obtained and of observations not recorded for this patient.

Each round ends with a `DECISION: {"action", "leading_diagnosis", "confidence"}`
line. The orchestrator accepts `diagnose` only when all of these hold:

- at least `min_evidence_rounds` rounds have ordered observations;
- confidence is at least `confidence_threshold`;
- one Challenger review has been held.

It then asks for the usual final JSON, so scoring is unchanged. After `max_rounds`
rounds, it forces a final answer.

Unlike SDBench, MIMIC-CDM gives the full history up front and has no gatekeeper.
The paper's "ask questions" action therefore has no counterpart here. The
observation tools are the same three used by the baseline.

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config configs/orchestrator/solve.toml --orchestrator configs/orchestrator/panel.toml \
  --split splits/train1000-holdout400-seed42.json --partition holdout \
  --serving-manifest serving.json --workers-per-endpoint 16 --output runs/orchestrator-seed0
.venv-harness/bin/python scripts/evaluation/report_orchestrator.py runs/
```

`solve.toml` uses a 32K context because sessions span several rounds. Serve the
model with `MAX_MODEL_LEN>=32768`. `max_steps` applies per round. Each case records
its rounds, stop reason, ledger and estimated cost under `orchestrator` in
`prediction.json`. Keep the number of concurrent Harness sessions per node at or below
about 16; beyond that, runtime startup can exceed the 60-second initialization limit.
