# When learned skills help—and when updates make the agent worse

[Main comparison](../README.md#feedback-comparison) ·
[Exact skill libraries](skills/README.md) ·
[Checkpoint changes](checkpoint-changes.json) ·
[Trace evidence](skill-mechanisms-examples.json) ·
[Deletion experiments](skill-mechanisms-probes.json)

**Later skill libraries sometimes produce worse diagnoses.** This report asks
where that regression occurs, which changed instructions might explain it,
and what actual deletion experiments establish. There are two distinct problems:
updates can change a correct diagnostic decision into a wrong one, or make the
agent spend its budget reading instructions without finishing the case.

The strongest individual-document result is positive: deleting a lipase-priority
rule lowers accuracy from 91.25% to 86.75%. By contrast, deleting three procedural
rules eliminates ten unfinished cases but does not improve overall accuracy.
Those findings do not explain every downward segment of the learning curves.
In particular, the first learning run's diagnostic regressions still lack
targeted rollback experiments.

## What data answer these questions?

Both feedback conditions use Qwen3-30B-A3B-Instruct-2507-FP8 (MoE) for diagnosis
and reflection, with fixed weights. **GT** supplies score, gold diagnosis and
trajectory; **correctness-only** supplies score and trajectory without the
explicit gold label. A positive score still confirms the submitted diagnosis.

Each condition starts from empty skills twice: **learning run 1** uses training
seed 1; **learning run 2** uses training seed 2. All four trajectories use the
same ordered 250 training patients, 16K diagnosis context, 64K reflection context
from case one, 4,096 output tokens per call, 20 steps, 900 seconds, and at most
12 skills / 32,000 bytes. Only Markdown instructions carry between cases.

Each saved 50/100/150/250-case library is evaluated on the same 400 holdout
patients with inference seeds 0 and 1: **800 diagnosis attempts, not 800 different
patients**. The evidence comprises 1,000 training steps, 32 checkpoint evaluations
(12,800 attempts), and five additional deletion/control evaluations (2,000
attempts). Failed or incomplete attempts count as incorrect. The metric scores
primary diagnosis, not treatment or the validity of every clinical statement.

This report concerns MoE self-update. The ongoing Qwen3.8-editor experiment is
separate and has no new holdout results here.

## 1. Do later updates actually hurt performance?

**Yes, in the recorded evaluations.** Across the two correctness-only learning
runs, three of six adjacent checkpoint intervals improve and three decline.
Every declining interval declines in **both inference seeds**.

| Correctness-only interval | Mean accuracy before → after | Correct → completed wrong | Correct → unfinished | Wrong or unfinished → correct | Net correct change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Learning run 1, 100→150 cases | 86.375% → 81.500% | 76 | 2 | 39 | −39 |
| Learning run 1, 150→250 cases | 81.500% → 79.125% | 76 | 4 | 61 | −19 |
| Learning run 2, 150→250 cases | 88.250% → 84.125% | 51 | 36 | 54 | −33 |

Each row pairs the same patient and inference seed. Net change equals gains
minus the two loss columns. The first learning run mainly loses **completed,
correct diagnoses**. The second also loses the ability to finish cases.
Uncertainty about which individual rule caused a regression does not erase
the observed regression of the whole library.

![Correct, completed-wrong and unfinished diagnosis attempts.](../figures/skill-mechanisms/outcomes.png)

**Figure 1.** Each bar averages two seeds on 400 patients. Teal/orange is correct,
gray is completed but wrong, and purple is unfinished. The dashed reference is
the empty-skill accuracy, 80.750%. More purple explains only part of the losses.

Nor can unfinished cases alone explain the three checkpoints below baseline.
Even making **every unfinished answer correct**, while retaining completed
answers, would raise them only to 79.750% (first run, 250 cases), 76.500%
(second run, 50 cases), and 79.125% (second run, 100 cases). All remain below
80.750%. This is an arithmetic bound, not a simulated larger-context experiment.

GT performs better at 150 and 250 cases in both learning runs, but it also
regresses: in the second run, GT falls from 89.625% to 87.000% at 150→250 while
all evaluation attempts at both checkpoints finish. Supplying the answer during
reflection does not guarantee preservation of previously correct behavior.

## 2. Which diagnoses are lost, and what changed in the skills?

The three correctness-only declines affect different diseases:

| Interval | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Learning run 1, 100→150 | +4 | −7 | +3 | −39 | −39 |
| Learning run 1, 150→250 | −48 | +18 | +3 | +8 | −19 |
| Learning run 2, 150→250 | −27 | +34 | +4 | −44 | −33 |

Values are net changes in correct answers across both seeds. In the first
learning run, the first decline is concentrated in pancreatitis and the next
in appendicitis. Other diagnoses partly offset those losses. “The library got
larger” does not identify what went wrong.

![Accuracy by diagnosis and checkpoint in each learning run.](../figures/skill-mechanisms/classes.png)

**Figure 2.** Each cell averages the two inference seeds within a diagnosis.
Each seed contains 178 appendicitis, 81 cholecystitis, 46 diverticulitis and 95
pancreatitis patients. The baseline row uses the same class-specific reference
in both panels. Failures remain in each class denominator.

### A stricter pancreatitis rule is a candidate for the first decline

Between 100 and 150 cases in learning run 1, `diagnose-pancreatitis` changes
from a [biliary-evidence rule](skills/self-update-correctness-only/v35/skills/diagnose-pancreatitis/SKILL.md)
to a [mandatory laboratory-confirmation rule](skills/self-update-correctness-only/v48/skills/diagnose-pancreatitis/SKILL.md).
The newer text explicitly forbids imaging from replacing laboratory confirmation;
a newly added [lab-request rule](skills/self-update-correctness-only/v48/skills/request-lab-for-pancreatitis/SKILL.md)
reinforces that gate. Pancreatitis correct answers fall from 172 to 133 out of
190 attempts. Mean cumulative input falls from 38,457 to 30,329 tokens, so this
regression is not accompanied by greater input consumption.

**What is established:** the diagnostic instructions and outcomes changed.
**What remains unverified:** whether the new gate explains the lost patients.
The earlier rule also required elevated lipase; we have not traced every lost
case to this edit or tested restoring the old rule. Two skills were added,
two removed and six retained skills edited in this interval.

### Removing an appendix rule accompanies a concrete diagnostic regression

During the next interval, the appendix CT skill is removed at training case
154. In holdout case position 170, both 100-case evaluations correctly answer
appendicitis; both 250-case evaluations answer diverticulitis instead.

The seed-0 traces receive the same CT description: appendix dilation to 12 mm,
heterogeneous enhancement and surrounding stranding, without an organized
collection. The earlier agent reads
[the appendix CT rule](skills/self-update-correctness-only/v35/skills/interpret-negative-appendix-ct/SKILL.md).
The later agent reads
[a sigmoid-diverticulitis rule](skills/self-update-correctness-only/v85/skills/avoid-epiploic-sigmoid/SKILL.md)
and answers “Acute sigmoid diverticulitis with abscess formation,” despite the
absence of those sigmoid findings in the returned CT. This is an observed
completed-answer regression, not a timeout.

A damaging update may therefore be **removal of useful guidance**, not just
addition of a bad instruction. Across 150→250, seven skills are removed, seven
added and two retained files edited. Restoring the appendix rule alone has not
yet been tested, so this example does not isolate its contribution to the
48 lost appendicitis answers.

### Correctness-only can repair errors, but trade one diagnosis for another

In learning run 2, a `cholestatic-liver-pattern-interpretation` rule is created
at case 72 after a solve that submitted **no answer**. Reflection receives an
incomplete status and `correct: false`, without GT, yet publishes a diagnostic
priority rule. The file is removed at case 135. In holdout position 3, the
100-case library reads that rule and answers “cholestatic liver disease”; the
150-case library reads replacement pancreatitis rules and answers a diagnosis
accepted as pancreatitis. Both seeds change from wrong to correct.

The aggregate recovery also has a cost: pancreatitis recall rises from 41.58%
to 92.11%, while precision falls from 90.80% to 76.42%. The 150-case library
correctly identifies 175/190 pancreatitis attempts but also labels 54 other
attempts pancreatitis. Its 88.250% overall accuracy reflects this tradeoff,
not improvement in every disease. Multiple files change, so removal of the
cholestatic rule alone is not a proven explanation of the recovery.

### GT can also introduce or overapply a competing rule

In learning run 2, holdout position 21 changes from correct gallstone
pancreatitis at 100 cases to incorrect cholecystitis at 250, in both seeds.
The later trace reads the
[impacted-stone rule](skills/self-update-gold-r02/v47/skills/diagnose-cholecystitis-with-impacted-stone/SKILL.md),
which prioritizes cholecystitis over pancreatitis. The returned ultrasound
describes gallstones, but not an impacted neck stone, wall thickening or
pericholecystic fluid; lipase is 491 IU/L with an upper reference of 60.
The trace is consistent with applying the rule outside its stated condition.
A competing [lipase rule](skills/self-update-gold-r02/v47/skills/assess-pancreatitis-mild-lipase/SKILL.md)
also changed. The diagnosis score cannot validate every inference or rule learned
from a previously successful case.

These are selected trace examples, not a random sample. Positions refer to the
fixed holdout order. [Extracted evidence](skill-mechanisms-examples.json) preserves
the calls, returned content and source hashes. The
[complete interval comparison](checkpoint-changes.json) covers all 12 adjacent
intervals across both feedback conditions, including improvements, and lists
exact added, removed and edited files.

## 3. Why does the second learning run stop finishing some cases?

The late correctness-only library changes how the agent spends its budget:

| Behavior per diagnosis attempt | 150-case library | 250-case library |
| --- | ---: | ---: |
| Successful skill-file reads | 3.20 | 8.86 |
| Attempts reading the same skill more than once | 12.875% | 56.625% |
| Attempts reading all 12 skills on the first model turn | 6.750% | 37.375% |
| Total input tokens, summed across model calls | 25,584 | 50,004 |
| Unfinished attempts | 0/800 | 38/800 |

The stored library grows only 11.5%, but cumulative input grows 95.5%.
Repeated reading amplifies the cost of the instructions. All 38 unfinished
attempts contain repeated reads; 415 other attempts with repeated reads still
finish, so repetition is not sufficient by itself to cause failure.

![Skill reads, repeated reads, model turns, input consumption and invalid tool calls.](../figures/skill-mechanisms/usage.png)

**Figure 3.** Color denotes feedback: **teal = GT; orange = correctness-only**.
Line style denotes independent learning: **solid/circles = learning run 1;
dashed/squares = learning run 2**. Each point summarizes the same 400 patients
with two inference seeds, including unfinished attempts.

- **Read at least one skill:** the agent successfully receives a skill file's
  contents while diagnosing the case. The percentage uses all 800 attempts.
- **Read the same skill repeatedly:** it receives the same file at least twice
  within that case. Reading two different files once each does not count.
- **Skill-file reads per case:** average number of successful reads, including
  repeats. “Per case” here means one diagnosis attempt, not a unique patient.
- **Model turns:** model steps, each of which can request several tools.
  **Total input tokens** sum all model-call inputs; 50,000 total does not mean
  that a single prompt exceeded 16K.
- **Invalid tool-name calls:** attempts with at least one `UNKNOWN_TOOL` error,
  such as calling a skill's filename as a tool instead of reading it through
  `skill`. Such errors can be recovered from and do not always cause failure.

Skill descriptions are also shown before any file is read. Successful reading
establishes exposure to the instructions, not faithful application.

One unfinished case, position 24 with seed 0, reads all 12 skills immediately,
then repeatedly calls skill names as nonexistent tools, recovers by reading the
files, and requests CT again after the available report has already been used.
It stops after 14 model turns, 16 successful skill reads and four invalid
skill-name calls, without a diagnosis. The final model response contains only
seven tokens, despite the nominal 4,096-token output limit.

The installed adapter explains why this can happen: it requests at most
`min(4096, max(1, 16384 - estimated_context_tokens - 4096))` output tokens.
Its safety reserve can leave almost no output allowance around an estimated
12K input. Across the 37 `max-tokens` terminations at this checkpoint, the last
call has 12,065–13,487 input tokens and a median of one output token. The
[runtime inspection](skill-mechanisms-runtime.json) records the formula; original
HTTP request allowances were not retained, so the mechanism is supported rather
than directly measured for each request.

This execution problem explains much of the second run's net decline, but not
an absence of diagnostic regression: 36 formerly correct attempts become
unfinished, 51 become completed wrong answers, and 54 previously wrong attempts
become correct. **−36 −51 +54 = −33.**

## 4. What happens when we actually remove suspected skills?

Five seed-0 evaluations test frozen libraries on all 400 holdouts. No learning
occurs. Each intervention set has a fresh intact control; every retained file
is byte-identical. All runs retain the original diagnosis budgets and use four
concurrent cases. All 2,000 records passed artifact and durable-copy audits.

### Procedural removal fixes execution failures, not overall accuracy

| Second learning run, correctness-only, 250-case library | Accuracy | Unfinished / 400 | Mean total input tokens |
| --- | ---: | ---: | ---: |
| [Fresh intact control](skills/self-update-correctness-only-r02/v91) | 88.000% | 10 | 45,791 |
| [Remove three procedural skills](skills/mechanism-probes/without-procedural-trio) | 87.750% | 0 | 27,396 |
| [Remove only the skill-use protocol](skills/mechanism-probes/without-skill-usage-protocol) | 86.000% | 3 | 44,433 |

The trio consists of the skill-use protocol, lab-value validation and imaging
availability instructions. Removing it reduces input by **40.2%** and finishes
every case. Nine previously unfinished answers become correct, and four
completed wrong answers become correct, but 14 correct answers become wrong:
**+9 +4 −14 = −1 net correct answer**. These documents impose execution costs,
yet their removal does not produce a more accurate library in this test.

Removing only the protocol also fails to improve accuracy. Attempts with
invalid tool names rise from 107 to 183. Appearing in a failed trace does not
make a document uniformly harmful; it may help other interactions.

**Why the fresh control matters:** the same intact library originally scored
82.500% with seed 0 and 26 unfinished attempts, versus 88.000% and ten in the
fresh evaluation. Recorded model settings, packages, source hashes, prompt and
skills match; request scheduling and agent-visible runtime paths may differ.
Of the net 22 extra correct answers, 16 come from exchanges with unfinished
attempts and six from exchanges between completed answers. We have not isolated
these contributors. The original score remains the primary result, and deletion
effects must be compared with **88.000%, not 82.500%**.

The trio deletion also removes descriptions and reduces prompt length; retained
references to deleted files are not repaired. It does not isolate the semantics
of one procedural rule from those other changes.

### Removing a diagnostic rule causes a substantial loss in this test

| First learning run, GT, 150-case library | Accuracy | Unfinished / 400 | Pancreatitis correct / 95 |
| --- | ---: | ---: | ---: |
| [Fresh intact control](skills/self-update-gold/v44) | 91.250% | 1 | 83 |
| [Remove the lipase-priority rule](skills/mechanism-probes/gt-v44-without-lipase-rule) | 86.750% | 1 | 60 |

Deleting `rule-out-pancreatitis-with-lipase` loses **18 net correct answers**:
23 pancreatitis losses, partially offset by five gains across other diseases.
There are 30 correct-to-completed-wrong transitions and 12 reverse transitions;
one correct-to-unfinished and one unfinished-to-correct transition cancel.
Equal failure counts cannot explain the accuracy gap.

This supports a useful contribution from the document **in this library and
evaluation setup**. It does not prove that the document explains the full
historical 100→150 improvement. In that earlier interval, three files changed
and pancreatitis correct answers rose by 46 across both seeds, accounting for
almost all of the 45-answer total gain. The lipase document was a candidate
because it made pancreatitis priority more explicit and allowed lipase reported
in the history without waiting for another tool confirmation.

Even this candidate has individual reversals: the selected case at holdout
position 79 is wrong in the fresh intact control and correct after deletion.
The intact case does not read the rule's body; the deletion case takes another
skill-selection path. Aggregate benefit does not imply benefit on every patient.
The separate severe-lipase skill appears only at training case 223, so it cannot
explain the earlier 150-case improvement.

![Accuracy, unfinished cases and input cost of the two deletion experiments.](../figures/skill-mechanisms/probes.png)

**Figure 4.** Each row uses its own fresh intact control. Each bar is one seed-0
evaluation of the same 400 patients, not an independent learning repetition.
The GT probes use neutral, equal-length runtime directory names; the earlier
procedural probes do not. Full settings and retained-file hashes are in the
[probe records](skill-mechanisms-probes.json).

## 5. What is established, and what is still missing?

| Question | Answer from the current evidence |
| --- | --- |
| Can updating skills make the agent worse? | Yes: all three downward correctness-only intervals decline in both inference seeds; many previously correct diagnoses become completed wrong answers. |
| Is every decline an execution-budget problem? | No: the first learning run primarily loses completed diagnoses, and its 100→150 decline occurs while input consumption falls. |
| Can a skill help? | Yes: removing the lipase-priority document reduces accuracy by 4.5 points in a matched fresh-control probe, principally through pancreatitis losses. |
| Can procedural skills impose harmful overhead? | Yes: removing the trio eliminates ten unfinished attempts and cuts input by 40.2%, but concurrent diagnostic changes offset the benefit. |
| Have we identified the exact cause of every downward interval? | No: the first learning run's pancreatitis-rule rewrite and appendix-rule removal have not had matched rollback/add-back tests. |

The next targeted attribution tests would restore the earlier pancreatitis
rule in the first run's 150-case library, and restore the removed appendix CT
rule in its 250-case library, each against a fresh intact control. They should
report both recovered answers and newly introduced errors. These are proposed
post-hoc probes, **not completed experiments or changes to the running plan**.

The [already scheduled program](three-a100-followup-protocol.md) instead tests
Qwen3.8 editing without GT and the interaction between diagnosis context
(16K/32K) and procedural-trio removal. It addresses editor capability and
execution budget; it will not by itself identify the cause of the first run's
diagnostic regressions. [New-patient confirmation](confirmation-protocol.md)
is separately planned if time permits.

The evidence has limits that affect interpretation: there are only two learning
runs per feedback condition, fixed patient order, reused holdouts and one seed
per deletion condition. The first run's 50/150 checkpoints were retrospective;
the second run's evaluation batching changed after its first evaluation
([record](feedback-replications.md#evaluation-deployment-amendment-2026-09-24)).
Thus, observed library regressions are clear, but their precise sizes and
individual-rule effects are not established as stable or generalizable.
All quoted clinical rules are model-generated artifacts, not validated guidance.

## Evidence and reproduction

- [All checkpoint metrics](skill-mechanisms-data.json): scores, failures, skill
  reads, class results and paired outcome transitions.
- [All 12 adjacent intervals](checkpoint-changes.json): score accounting, disease
  changes and exact file additions, removals and edits. The
  [summary script](../scripts/evaluation/summarize_checkpoint_changes.py) verifies
  transition margins, class totals and the hashes of compared skill files.
- [Selected traces](skill-mechanisms-examples.json): diagnostic examples and
  training origins; [extractor](../scripts/evaluation/extract_skill_examples.py).
- [Five deletion/control runs](skill-mechanisms-probes.json): settings, audits,
  paired changes and source hashes; [collector](../scripts/evaluation/collect_skill_probes.py).
- [Runtime budget record](skill-mechanisms-runtime.json) and
  [inspection script](../scripts/evaluation/inspect_runtime_budget.py).

The [primary analysis](../scripts/evaluation/analyze_skill_mechanisms.py) requires
original expanded run directories. Clinical traces remain local. The following
checks and figure generation use only published data and no GPU:

```bash
python scripts/evaluation/summarize_checkpoint_changes.py
# In a separate plotting environment:
python -m pip install matplotlib==3.10.1 numpy==2.2.6
python scripts/evaluation/plot_skill_mechanisms.py
```

Reading a file is counted only after its contents are successfully returned.
A repeated read means the same filename returned at least twice within one
attempt. Unfinished means a final status other than `completed`; completed-wrong
includes scorer-rejected answers. These definitions preserve all original
patients and failure denominators.
