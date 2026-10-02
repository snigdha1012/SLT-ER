# Two learned tool-use rules can jointly disrupt diagnosis

**Deleting both suspect rules raises accuracy from 57.750% to 77.750%, while
unfinished sessions fall from 172/800 to 11/800.** Deleting either rule alone helps
much less. This isolates a substantial joint contribution to execution failure,
but does not repair the whole skill library. All eight evaluations passed audits.

This experiment tests a concrete failure in the
[publication-policy comparison](publication-policy-results.md): the agent repeatedly
loads skills and tries to call skill names as executable tools. We freeze the
final unrestricted library, delete two suspect documents separately and together,
and evaluate each condition with fresh controls. No retraining or budget increase
occurs.

[Fixed protocol and reproduction commands](tool-interface-factorial-protocol.md) ·
[Exact intervention snapshots](skills/tool-interface-probe/README.md) ·
[Audited aggregate data](tool-interface-factorial-results.json)

## What was removed?

| Document | Origin | Problematic instruction |
| --- | --- | --- |
| [tool-invoke-protocol](skills/publication-all-cases/v78/skills/tool-invoke-protocol/SKILL.md) | Added at training case 250 after an unfinished diagnosis | Reload a skill if a tool remains unknown; never proceed with diagnosis while a tool is unregistered. |
| [skill-usage-clarification](skills/publication-all-cases/v78/skills/skill-usage-clarification/SKILL.md) | Added at case 33 after a correct diagnosis; last revised at case 242, also correct | Load relevant skills before every tool call regardless of earlier loading; incorrectly implies loading makes skill names executable. |

The second document contains a real contradiction. It says “Never use a skill's
tool name as a direct tool call,” but also says “The system treats the skill name
as a command only after being loaded through `skill`.” Reading a Markdown file
does not register another executable tool. A correct diagnosis therefore does not
guarantee that the resulting procedural explanation is sound.

## Four fixed conditions

![Accuracy and unfinished sessions in the four fixed conditions](../figures/tool-interface-probe.png)

| Library | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seeds 0 / 1 |
| --- | ---: | ---: | ---: | ---: |
| [Intact](skills/publication-all-cases/v78) | 59.500% | 56.000% | 57.750% | 72 / 100 |
| [Remove tool protocol](skills/tool-interface-probe/remove-tool-protocol) | 62.000% | 60.750% | 61.375% | 82 / 88 |
| [Remove loading rule](skills/tool-interface-probe/remove-loading-rule) | 64.250% | 62.000% | 63.125% | 49 / 59 |
| [Remove both](skills/tool-interface-probe/remove-both) | 76.000% | 79.500% | 77.750% | 7 / 4 |

Every row evaluates the same 400 patients with inference seeds 0 and 1. Unfinished
answers count as incorrect. These are new intact-control evaluations; their mean
happens to equal the historical 57.750%, but their individual outcomes and failure
counts differ. They are not reused historical scores.

Both single deletions leave substantial problems. Removing both raises accuracy
by 20.000 percentage points and reduces unfinished sessions from 172 to 11 across
800 attempts. The combined accuracy gain exceeds the sum of the single-deletion
gains by 11.000 points.

| Paired accuracy contrast | Difference, percentage points | Patient bootstrap 95% interval |
| --- | ---: | ---: |
| Remove tool protocol − intact | +3.625 | 0.000 to +7.125 |
| Remove loading rule − intact | +5.375 | +1.750 to +9.000 |
| Remove both − intact (primary) | **+20.000** | **+16.625 to +23.375** |
| Combined gain beyond the sum of single gains | +11.000 | +6.375 to +15.500 |

The last row is `both − remove-tool − remove-loading + intact`, an interaction
on the accuracy scale. We use 5,000 disease-stratified patient bootstrap samples,
keeping both seeds and all conditions for each patient together. Secondary
contrasts are exploratory, without multiple-testing correction. The intervals
describe these libraries on these patients, not learning-run variability.

## Execution improves, but diagnosis remains imperfect

| Across both seeds | Intact | Remove tool protocol | Remove loading rule | Remove both |
| --- | ---: | ---: | ---: | ---: |
| Step-budget failures | 172 | 168 | 79 | 11 |
| Unfinished with `max-tokens` finish reason | 0 | 2 | 29 | 0 |
| Unknown-tool error results | 1,704 | 1,342 | 1,732 | 746 |
| Calls using a skill name as a tool name | 1,037 | 864 | 1,463 | 598 |
| Repeat reads of the same skill within a case | 1,256 | 1,436 | 1,859 | 1,000 |

These are deduplicated tool-event counts, not patient counts. A repeat is each
successful read after the first read of that file in a case. Removing the loading
rule alone actually increases repeated reads and invalid calls, despite reducing
unfinished sessions. The behavior cannot be explained as simply obeying one
sentence less often. Removing both reduces the observed confusion substantially,
but does not eliminate it.

Of the net 160 extra correct answers with both removed, 137 involve changes in
completion status: 142 unfinished answers become correct, while five correct
answers become unfinished. Another 23 net gains occur between completed answers
(49 wrong→correct minus 26 correct→wrong). This describes paired outcomes; it
does not causally decompose the gain into execution and clinical reasoning.

| True diagnosis | Correct with intact library | Correct with both removed | Net change |
| --- | ---: | ---: | ---: |
| Appendicitis | 234/356 | 339/356 | +105 |
| Cholecystitis | 133/162 | 144/162 | +11 |
| Diverticulitis | 34/92 | 67/92 | +33 |
| Pancreatitis | 61/190 | 72/190 | +11 |

Each denominator counts two attempts per patient. Pancreatitis remains poor even
after execution largely recovers. The gain therefore does not mean all remaining
clinical guidance is useful.

| Condition | Total input + output tokens, both seeds | Evaluation minutes, seed 0 / seed 1 |
| --- | ---: | ---: |
| Intact | 57,615,348 | 18.75 / 19.21 |
| Remove tool protocol | 56,272,974 | 19.05 / 18.63 |
| Remove loading rule | 53,989,079 | 20.13 / 19.60 |
| Remove both | 34,102,580 | 16.73 / 15.36 |

Timing covers each evaluation process through its summary, excluding model
startup, audit and later file synchronization. Actual GPU assignment and timing
records are retained in the aggregate JSON; tasks ran on three A100 replicas.

## What this can establish

This is a controlled test of removing these documents from this fixed library.
It can establish their contribution in this setting, but cannot assign the entire
historical learning-curve decline to them. The remaining ten documents are
unchanged; their diagnostic guidance can still be wrong.

Whole-document deletion also reduces text and skill count (12 → 11 → 10). It does
not isolate wording from shorter prompts, nor test a replacement with correct
tool-use instructions. The patients were evaluated previously, and the suspect
documents were selected after inspecting failures. Two inference seeds do not
measure variation across independent learning trajectories.

The practical next question is whether a prospective publication check can stop
this kind of tool-interface misconception before it enters a library. That check
must be defined on training evidence and evaluated as a new learning setting;
this post-hoc repair is not evidence that such a gate already works.

## Reproduction and records

Qwen3-30B-A3B-Instruct-2507-FP8 remains the diagnosis model, with thinking off,
16K diagnosis context, 4,096 output tokens and 20 model steps. The serving engine
has 32K capacity and four concurrent cases per replica. Every condition uses a
fresh seed-specific engine. The protocol fixes model revision, original patient
split, deletion hashes, comparison order and analysis before evaluation.
Runtime source was `66c85b0ab4f2669b2564d9803f79ab97ffa4312e`; aggregation verifies
identical runtime source hashes, split, model revision, prompt and diagnosis
settings across all eight runs, plus hashes of every prediction and tool-event
file used in the analysis.

Expanded records remain at `runs/tool_interface_<condition>_seed<seed>`, with
condition hyphens replaced by underscores. Every directory retains
`cases/0000`–`0399`, traces, tool events, predictions, manifests and audit records
on scratch. No expanded logs were replaced with archives.
