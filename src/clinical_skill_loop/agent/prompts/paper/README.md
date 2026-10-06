# Prompt text from the MAI-DxO / SDBench paper

Verbatim copies from Nori et al., "Sequential Diagnosis with Language Models",
[arXiv:2506.22405v1](https://arxiv.org/html/2506.22405v1). They are references and are not
loaded by any run.

| File | Source in the paper |
| --- | --- |
| `sdbench-baseline-figure4.txt` | Figure 4, "Prompt used for baseline performance estimation" (the only prompt the paper publishes) |
| `mai-dxo-personas.txt` | Section 3.2, the five panel roles and the consensus rule, word for word |

The MAI-DxO orchestrator prompt itself is not published. Our runnable adaptations:

- `agent/prompts/sdbench-baseline.md`: Figure 4 with the XML tags replaced by the SDBench-mode tools
  (`ask_question`, `order_test`; run with `--benchmark sdbench`) and the
  final answer in the JSON our scorer reads (`diagnosis` plus `treatment`). "Turn" becomes
  "step", because each model step makes one tool call here.
- `orchestrator/prompts/panel-mai-dxo.md` (SDBench mode): the persona definitions verbatim, plus the paper's
  rules: one model role-plays the panel, at most 5 questions and 3 tests per turn, and a diagnosis
  only when certainty exceeds the threshold. It adds our DECISION line and final JSON, which the
  orchestrator and scorer need. Run it with `configs/orchestrator/panel-mai-dxo.toml`, which turns
  off our additions (checklist gate, separate Challenger round).
