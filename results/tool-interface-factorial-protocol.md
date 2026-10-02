# Do learned tool-interface instructions cause execution failure?

Status: fixed before running this probe; [results are complete and audited](tool-interface-factorial-results.md). This is a post-hoc
mechanism study motivated by the completed [publication-policy comparison](publication-policy-results.md),
not a new learning trajectory or independent confirmation cohort.

## Question and four conditions

The unrestricted 250-case library v78 produces 98 step-budget failures per seed.
Its instructions confuse loading Markdown guidance with registering executable
tools. A traced failure loads a skill, calls its name as a tool, receives an
unknown-tool error, and repeats. We test two candidate documents separately and
together, using **fresh intact controls** rather than substituting the historical
57.750% mean.

| Condition | tool-invoke-protocol | skill-usage-clarification |
| --- | --- | --- |
| Intact | Retain | Retain |
| Remove tool protocol | Delete | Retain |
| Remove loading rule | Retain | Delete |
| Remove both | Delete | Delete |

Source: [publication all-case v78](skills/publication-all-cases/v78), tree hash
`f749206c4bb884771e41d88495777c6a9195cada2777525c4f8ca4b2ff6f9b20`.
The tool protocol was introduced after training case 250, whose diagnosis did not
finish. The loading rule originated at case 33 after a correct answer and was
last revised at case 242, also after a correct answer. This separates plausible
harm from an error-derived update from a rule that correct-case publication
would not necessarily prevent.

Delete the named whole directories only. Preserve every other file byte-for-byte;
do not replace rules, restore an older clinical skill, add corrected tool names,
or fill freed slots. No reflection or learning occurs. Deletion changes available
text and skill count as well as content, so it cannot isolate semantic effects
from shorter prompts. Two-document deletion tests their joint contribution;
it does not assign the whole training-curve decline to them.

## Fixed evaluation

- Qwen3-30B-A3B-Instruct-2507-FP8, revision
  `5a5a776300a41aaa681dd7ff0106608ef2bc90db`, thinking off.
- Same original 400 holdouts and split, diagnosis prompt and clinical tools.
  Each of four conditions runs seeds 0 and 1: eight runs, 3,200 attempts on 400
  patients. No holdout feedback, checkpoint selection or skill revision.
- Agent context 16,384; output cap 4,096; 20 steps; 900-second timeout.
  Server capacity 32,768; four workers; TP=1; fresh engine for each condition/seed.
- Queue order: the four table conditions with seed 0, then the same order with
  seed 1. Three GPU workers take the next task; record actual assignment and timing.
- Keep all expanded case logs and immutable skill snapshots on scratch. Failures
  stay incorrect in the 400-case denominator. Audit each completed run before
  aggregation. Never restart a completed run because its score is low.

Primary contrast: remove both minus fresh intact, two-seed mean accuracy.
Secondary contrasts: each single deletion minus intact; the interaction
`both − remove-tool − remove-loading + intact`. Report per-seed results,
step-budget/context/other failures, per-disease correct counts, tokens and elapsed
time. For each contrast use 5,000 disease-stratified patient bootstrap samples,
keeping all condition/seed observations for a patient together, seed 20261002.
Intervals describe these fixed libraries on reused patients, not learning-run
variability; secondary analyses are exploratory and not multiplicity-adjusted.

Execution diagnostics must come from tool events: count unknown-tool results,
loads of the candidate documents, repeated loads of the same document, and
attempts to invoke non-executable skill names. Do not equate skill loads with
clinical benefit, or count duplicated request/result representations as two calls.

If removing both repairs execution but not diagnosis, other learned rules remain
suspect. If one deletion accounts for the effect, it identifies a more focused
prospective publication check. If neither helps, reject this proposed explanation
rather than changing the probe's budgets until it improves.

## Reproduce the intervention

```bash
.venv-harness/bin/python -m scripts.experiments.prepare_tool_interface_probe \
  --source results/skills/publication-all-cases/v78 \
  --output /scratch/path/tool-interface-probe/libraries
```

The builder rejects another source hash, existing output directories and any
change to retained files. Use each output directory as the baseline runner's
`--skills-snapshot`, with `configs/learning.toml`, `--partition holdout`, a fresh
seed-specific serving manifest and `--workers-per-endpoint 4`. Run
`scripts/evaluation/audit.py` on all eight results. Preserve the source revision,
serving/model manifests, preparation provenance and aggregate script with results.

Name the eight evaluation directories
`tool_interface_<condition>_seed<seed>`, replacing hyphens in the table's condition
identifiers with underscores. For example, use
`tool_interface_remove_loading_rule_seed1`. The four identifiers are `intact`,
`remove-tool-protocol`, `remove-loading-rule` and `remove-both`. The collector
rejects mismatched libraries, patient orders, prompts, budgets, model revisions
and serving settings; it also verifies the hashes of the tool events it counts.

After all eight audits pass:

```bash
.venv-harness/bin/python -m scripts.evaluation.collect_tool_interface_probe \
  --runs /scratch/path/runs \
  --libraries /scratch/path/tool-interface-probe/libraries \
  --output /scratch/path/tool-interface-probe/comparison.json
.venv-harness/bin/python -m scripts.evaluation.plot_tool_interface_probe \
  --source /scratch/path/tool-interface-probe/comparison.json \
  --output-prefix /scratch/path/tool-interface-probe/figure
```

The plot additionally requires Matplotlib. Aggregation refuses to overwrite an
existing output. Figure provenance records the aggregate and plotting-script
hashes; the underlying expanded case records remain the audit source.
