# Does an instruction to stop after a tool-name error harm diagnosis?

**Completed: the stop instruction suppresses lab-tool use; at 32K, removing it
improves accuracy from 82.375% to 87.000%.** At 16K the same edit restores tool use
but also increases unfinished sessions, leaving little net accuracy gain.
All eight evaluations passed artifact audits. [Four-condition comparison](#results-context-and-deletion-together).
This is a post-hoc mechanism test on the original 400 holdouts. It does not
change the completed confirmation experiment or its frozen final libraries.

## Observed failure and provenance

Qwen3.8-27B-FP8's second correctness-only trajectory falls from 88.250% at
50 cases to 82.125% at 100. Pancreatitis accounts for 46 of the 49 fewer correct
answers across two seeds. The 100-case library also has 11 unfinished sessions.

At training case 85 (step `0084`, v26→v27), the updater describes a
“non-existent 'laboratory_tests' tool” and adds this sentence to
`abdominal-pain-workup`:

> If a tool call returns "unknown tool" or a similar availability error, the tool does not exist in this environment—do not retry it.

The actual tool is `mcp__clinical__laboratory_tests`. An unrecognized abbreviated
name does not establish that the clinical operation is unavailable. The sentence
remains in the [100-case v31 library](skills/qwen38-editor-correctness-only-run2/v31/skills/abdominal-pain-workup/SKILL.md).
At case 142 (v37→v38), the updater adds the full prefixed names; the
[150-case v39 library](skills/qwen38-editor-correctness-only-run2/v39/skills/abdominal-pain-workup/SKILL.md)
retains that repair.

The following counts come from hash-verified tool events, each out of 400 sessions
per seed. “Recognized lab tool” means a result from the correctly named lab tool
without a tool-dispatch error; it does not guarantee that every requested test
returned a clinical value. “No corrected-name retry” means an abbreviated lab
name was rejected and no subsequent call used the correct full name.

| Frozen checkpoint | Recognized lab tool, seed 0 / 1 | No corrected-name retry after lab-name error, seed 0 / 1 |
| ---: | ---: | ---: |
| 50 | 400 / 400 | 0 / 0 |
| 100 | 231 / 215 | 168 / 184 |
| 150 | 397 / 400 | 3 / 0 |
| 250 | 399 / 400 | 1 / 0 |

This is an association, not an isolated effect: other skill instructions also
change between checkpoints. [Aggregate evidence](tool-recovery-observations.json).

## Frozen intervention

Use the original v31 library as the **fresh intact control**. The second condition
removes exactly the quoted sentence and its trailing space (134 UTF-8 bytes).
The two skill files remain present; no other byte changes. In particular, keep
the surrounding history-use instructions, the next sentence, all clinical rules,
and the separate biliary skill. Do not add corrected tool names or repair any
other guidance. [Intervention hashes and provenance](tool-recovery-intervention.json).

| Condition | Library tree SHA-256 |
| --- | --- |
| Intact v31 | `908048a046123a725b7e04e27c293394a38c6022156c053ddc47c11e0ee1187c` |
| Delete stop instruction | `782995413ab4dccd29d2ade9077e0160f725e23629bbad60b0c005b408f9e445` |

Both conditions use the same MoE diagnosis model, prompt, clinical tools,
original 400 holdouts, 16K agent context, 4,096 output cap, 20 steps and 900-second
session limit. Serve one replica per GPU, four workers, 32K server capacity,
with a fresh server for every condition/seed. Run seeds 0 and 1 for each condition.
The fixed task order is intact seed 0, deletion seed 0, intact seed 1, deletion
seed 1, assigned round-robin to GPUs 0/1/2/0. Historical 82.125% is descriptive
context, not a substitute for the new intact control.

Run only after all 18 confirmation evaluations pass their audits. Require
`1.25 × ceil(4 / 3) × (p90 + 120 seconds) + 30 minutes` of allocation time,
using completed confirmation timings for p90. Otherwise defer the whole probe.
Keep expanded case logs and both snapshot variants on scratch.

## Outcomes and interpretation

Report every condition and seed, diagnosis accuracy, failures and their reasons,
per-class correct counts, tool-name errors and corrected-name retries, input/output
usage, and elapsed time. Compare deletion against the fresh intact control with
paired patient outcomes; keep both inference seeds together in the same
pathology-stratified, 5,000-resample bootstrap used by the confirmation report.
Intervals describe these frozen libraries on these patients, not learning-run
variability. Failed sessions remain incorrect in the fixed denominator.

The primary outcome is the two-seed mean accuracy difference. Tool recovery and
pancreatitis counts test the proposed execution pathway. Deletion also shortens
the prompt, so report failures alongside accuracy. This targeted intervention
can test this sentence's contribution; it cannot assign the entire historical
50→100 decline to that sentence or establish generalization to new patients.

## Results at 16K

Only the 134-byte sentence above is removed; all other skill bytes remain
identical. Both conditions have fresh controls on the original 400 holdouts.
The historical intact mean of 82.125% is not substituted for the new control.

| Condition | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seed 0 / 1 |
| --- | ---: | ---: | ---: | ---: |
| Intact v31 | 83.00% | 82.00% | **82.500%** | 5 / 6 |
| [Delete stop sentence](skills/interventions/qwen38-correctness-only-run2-v31-delete-stop) | 83.25% | 83.50% | **83.375%** | 17 / 19 |

The primary deletion effect is **+0.875 percentage points**, with a paired
patient-bootstrap 95% interval of **[−2.375, +4.250]**. This does not establish a
clear overall accuracy gain. All 47 unfinished sessions end with `max-tokens`
and remain incorrect in the fixed denominators.

The execution effect is much larger than the accuracy effect:

| Measure, across both seeds | Intact | Delete sentence |
| --- | ---: | ---: |
| Sessions with a recognized lab-tool result / 800 | 424 | 793 |
| Lab-name error without a later corrected-name call / 800 | 373 | 4 |
| Correct pancreatitis answers / 190 | 121 | 137 |
| Unfinished sessions / 800 | 11 | 36 |

Per seed, recognized lab results rise **205/219 → 398/395**; pancreatitis correct
answers rise **61/60 → 67/70**. Other diseases offset part of this gain:
appendicitis has no net change, cholecystitis loses six correct answers and
diverticulitis loses three, leaving seven additional correct answers overall.
Paired outcomes include **25 previously correct sessions becoming unfinished**.
The two seeds repeat the same 400 patients, not 800 independent patients.

Mean input usage rises **48,071 → 60,321 tokens per session** (summed over
model calls), and mean steps rise **7.54 → 8.45**. More tool evidence also means
more interaction and input. The edit shortens the static skill text, but the
resulting conversations are longer on average. This motivates testing context
headroom; it does not by itself prove that context explains the residual errors.
Per-seed output usage, timings, class counts, error counts and paired transitions
are retained in the [aggregate](tool-recovery-probe.json).

The controlled deletion supports a contribution of this sentence to suppressed
lab-tool use. It does **not** explain the entire historical 50→100 accuracy
decline: other instructions differ between checkpoints, and this intervention
still leaves several clinical rules untouched. The follow-up below tests the
context explanation with the same fixed skill variants.

## Predeclared 32K follow-up (2026-09-27)

After observing the completed 16K probe, evaluate the **same intact and deletion
libraries at 32K agent context**, seeds 0 and 1, on all 400 original holdouts.
This is a post-hoc extension declared before any 32K predictions. Do not learn,
edit another sentence, select cases, or change the output cap, steps or timeout.
Use `configs/diagnosis-32k-probe.toml`; only its agent context differs from the
16K configuration. Keep the same 32K server, model revision, prompt, clinical
tools, four workers and fresh server per library/seed.

Fixed task order: intact seed 0, deletion seed 0, intact seed 1, deletion seed 1;
GPU assignment 0/1/2/0. Use new run directories and retain the complete 16K
experiment. Launch only if `1.25 × ceil(4/3) × (p90 + 120 seconds) + 30 minutes`
fits the remaining allocation, using the completed 16K probe's wall times.
Report all four cells of the context × deletion comparison, including both
seeds, unfinished sessions and lab-tool use. The primary new contrast is deletion
minus intact **at 32K**; also report each variant's 32K-minus-16K contrast with
paired patients and both seeds kept together. These separate sessions and their
stochastic variation must remain visible. This follow-up can test the context
explanation; it cannot establish generalization beyond the reused holdout.

## Results: context and deletion together

The 32K follow-up changes only agent context. It uses exactly the same two
frozen libraries, output cap, steps, timeout, model and original holdouts as
the 16K probe. Each row contains 400 patients evaluated with seeds 0 and 1.

| Context | Library | Seed 0 | Seed 1 | Mean | Unfinished, seed 0 / 1 | Recognized lab result / 800 | Correct pancreatitis / 190 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 16K | Intact | 83.00% | 82.00% | 82.500% | 5 / 6 | 424 | 121 |
| 16K | [Delete sentence](skills/interventions/qwen38-correctness-only-run2-v31-delete-stop) | 83.25% | 83.50% | 83.375% | 17 / 19 | 793 | 137 |
| 32K | Intact | 82.25% | 82.50% | 82.375% | 0 / 0 | 435 | 127 |
| 32K | [Delete sentence](skills/interventions/qwen38-correctness-only-run2-v31-delete-stop) | 87.00% | 87.00% | **87.000%** | 0 / 1 | 790 | 154 |

At 32K, **deletion improves accuracy by 4.625 points**, with a paired 95% interval
of **[+1.875, +7.500]**. Both seeds improve: +4.75 and +4.50 points. Pancreatitis
accounts for 27 of 37 additional correct answers across both seeds; cholecystitis
adds six and diverticulitis four, with no net appendicitis change.

| Paired contrast | Mean change (points) | 95% patient-bootstrap interval |
| --- | ---: | ---: |
| Delete minus intact, 16K | +0.875 | [−2.375, +4.250] |
| Delete minus intact, 32K | +4.625 | [+1.875, +7.500] |
| 32K minus 16K, intact | −0.125 | [−2.625, +2.375] |
| 32K minus 16K, deletion | +3.625 | [+1.125, +6.125] |

Intervals use 5,000 pathology-stratified patient resamples, with both seeds kept
together. They are conditional on these fixed libraries and reused patients,
not on repeated learning trajectories, and are not adjusted for multiple contrasts.

**The two changes address different problems.** Increasing context alone leaves
the stop instruction in place: recognized lab-result counts and accuracy barely
change. Removing the instruction restores lab-tool use at either context, but
at 16K the additional interaction coincides with 36 unfinished sessions. At 32K,
only one deletion session is unfinished (a step-budget failure); no 32K session
ends with `max-tokens`. Of the deletion version's 36 unfinished 16K sessions,
**33 become correct at 32K** and three become completed wrong answers. One
previously correct session becomes unfinished. Context headroom therefore
resolves concrete failures after the edit, rather than merely producing a
higher headline score.

This controlled comparison supports a harmful contribution from this particular
sentence under the tested conditions, with its accuracy cost clearer at 32K.
It does not prove that all stopping rules are harmful, that the sentence explains
the entire historical 50→100 decline, or that the repaired library generalizes
to new patients. The edit also shortens the prompt by 134 bytes. The 32K extension
was chosen after seeing the 16K results; it is a post-hoc mechanism experiment,
not a replacement for any original learning-curve point or new-patient result.

[Complete eight-run aggregate](tool-recovery-context32k.json) includes the
reaudited 16K reference, per-seed classes, tool events, failures, input/output
usage, wall times, all paired transitions and artifact hashes. Scientific source
remains `5b627d8e5106eb1c5452cc8327431af8a1a30c1e`; collection uses
`ac0743ac6085163990893988b546d58f325efb83`. All 3,200 case records remain expanded
under `runs/three-a100-resume-20260927-browsable/evaluations/` on scratch, with
separate backup archives. The [collector](../scripts/evaluation/collect_tool_recovery_probe.py)
checks the exact single-sentence deletion and allows only the declared context
change across the two configurations.
