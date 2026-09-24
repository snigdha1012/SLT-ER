# Why the GT and correctness-only learning curves diverge

[Main results](../README.md#feedback-comparison) ·
[Skill snapshots](skills/README.md) ·
[Agent's update reasons](reflection-reasons.json) ·
[Paired checkpoint changes](checkpoint-changes.json)

**Updates can help one diagnostic pattern while damaging another.** The first
learning run mainly shows changes in diagnostic decisions; the second also
shows a late execution problem caused by costly skill use. Neither “all later
skills are harmful” nor “the context is simply too small” explains both runs.

![GT and correctness-only feedback compared within each independent learning run.](../figures/feedback-repetitions.png)

**Figure 1.** Teal is GT; orange is correctness-only. Each panel starts both
conditions from empty skills on the same ordered training patients. Points are
means of inference seeds 0 and 1 on the same 400 holdouts. Model weights remain
fixed: MoE diagnoses and edits skills, with 16K diagnosis context and 64K reflection
context. Only the skill library carries between cases. Full settings are in the
[main comparison](../README.md#feedback-comparison).

Below, “correct answers across both seeds” counts 800 diagnosis attempts on
400 patients. Unfinished attempts count as incorrect. Quoted justifications are
**what the agent wrote when updating skills**, not verified clinical reasoning.
The selected proposals, archive hashes and actual published edits are preserved
in [reflection-reasons.json](reflection-reasons.json).

## 1. First learning run: GT rises; correctness-only loses diagnostic behavior

### GT: a pancreatitis priority rule becomes more explicit

The largest gain is at **100→150 cases: 85.875%→91.500%**. Correct pancreatitis
answers rise from **116 to 162** across both seeds, accounting for 46 gains
against an overall gain of 45. The library still contains 12 skills; only three
files change. This is a change in instructions, not simply more stored knowledge.

The [earlier lipase rule](skills/self-update-gold/v35/skills/rule-out-pancreatitis-with-lipase/SKILL.md)
becomes a [more explicit pancreatitis-priority rule](skills/self-update-gold/v44/skills/rule-out-pancreatitis-with-lipase/SKILL.md),
including use of lipase reported in the patient history without waiting for a
new tool confirmation. At training case **101 (v35→v36)**, the agent's justification says:

> “The case demonstrates that the skill exists but was not invoked.”

The update tries to make existing guidance easier to discover and apply. In
holdout position 79, the 100-case library answers cholecystitis; the 150-case
library reads the lipase rule and answers pancreatitis, matching the gold label.
The recorded lipase is 3,123 IU/L, with an upper reference of 60.

**There is intervention evidence for this candidate:** a fresh intact 150-case
library scores **91.25%**; deleting only the lipase-priority document scores
**86.75%**. Pancreatitis correct answers fall **83/95→60/95**, while both runs
have one unfinished case. This supports a useful contribution from that document,
though it does not assign the entire historical gain to one of the three edits.

Improved accuracy does not make the reflection's reasoning sound. At training
case 124, it writes that **147 IU/L is “>8× ULN (ULN = 60 IU/L)”**. In fact,
147/60 = **2.45**. It then strengthens the priority instruction. The gold label
can steer the agent toward a benchmark diagnosis while its explanation contains
an arithmetic error. The rule is an experiment artifact, not a validated guideline.

### Correctness-only, 100→150: the pancreatitis rule becomes restrictive

Accuracy falls **86.375%→81.500%**. Pancreatitis correct answers fall **172→133**;
other diseases contribute zero net change. Of the earlier correct attempts,
**76 become completed wrong answers and only two become unfinished**. This is
primarily a diagnostic regression. Mean input consumption also falls from
38,457 to 30,329 tokens, rather than growing toward the context limit.

At training case **130 (v42→v43)**, after an incorrect pancreatitis answer, the agent writes:

> “The skill should be revised to emphasize that lipase elevation must be confirmed, and the absence of such elevation precludes the diagnosis regardless of symptoms.”

The [resulting rule](skills/self-update-correctness-only/v48/skills/diagnose-pancreatitis/SKILL.md)
says to diagnose pancreatitis **only** with elevated lipase and compatible
symptoms, and not to use imaging as a replacement for laboratory confirmation.
A [new lab-request skill](skills/self-update-correctness-only/v48/skills/request-lab-for-pancreatitis/SKILL.md)
reinforces this requirement. The feedback establishes that the submitted answer
was wrong; the agent supplies its own explanation and generalizes it into a gate.

This is a concrete candidate for the lost pancreatitis behavior, not a completed
causal attribution. The older rule also required elevated lipase, and this
interval includes two additions, two removals and six edited files. We have not
yet tested whether restoring the old rule recovers those lost patients.

### Correctness-only, 150→250: useful guidance is removed to make room

Accuracy falls again, **81.500% (v48)→79.125% (v85)**. This time the loss is concentrated in
**appendicitis: −48 correct answers**, partly offset by +29 across other diseases.
There are 76 correct-to-completed-wrong transitions and four correct-to-unfinished
transitions. Context failure again accounts for little of the regression.

At training case **154 (v48→v49)**, the library is full. The agent wants a new skill for
distinguishing perforation from abscess and chooses to delete the appendix CT
skill. Its stated justification is:

> “Its retention does not provide unique value beyond what is already available.”

It treats the appendix guidance as redundant with other imaging rules.
The published proposal actually deletes `interpret-negative-appendix-ct` and
adds `differentiate-perforation-abscess`.

In holdout position 170, both 100-case seeds answer appendicitis correctly;
both 250-case seeds answer diverticulitis. The seed-0 traces receive the same CT
findings: a dilated 12-mm appendix with surrounding stranding, without an
organized collection. The earlier agent reads
[the appendix rule](skills/self-update-correctness-only/v35/skills/interpret-negative-appendix-ct/SKILL.md);
the later agent reads
[a sigmoid-diverticulitis rule](skills/self-update-correctness-only/v85/skills/avoid-epiploic-sigmoid/SKILL.md)
and answers sigmoid diverticulitis with abscess, despite the absent sigmoid
findings in the returned CT.

**The candidate mechanism is loss of useful specialization under the capacity
limit**, not just addition of a harmful skill. Seven files are removed and seven
added over 150→250, so restoring the appendix rule is still needed to measure
its individual contribution. That test has not been run.

## 2. Second learning run: early diagnostic bias, recovery, then execution losses

### At 50 cases: an early diagnostic preference survives attempted repair

The correctness-only library is already **5.250 points below baseline at 50
cases (75.500% versus 80.750%)**. This is not mainly unfinished execution:
even fixing all eight unfinished attempts would reach only 76.500%.

![Disease-specific losses at the three below-baseline checkpoints.](../figures/skill-mechanisms/below-baseline.png)

**Below-baseline comparison.** Each bar is the net change in correct answers
versus **empty skills**, across both inference seeds on 400 patients. First-run
250 loses mostly appendicitis; second-run 50 loses appendicitis and pancreatitis;
second-run 100 loses pancreatitis and diverticulitis. Even the optimistic bound
that fixes every unfinished attempt remains below baseline at all three points.
These bounds do not rule out context affecting completed answers, but they do
rule out unfinished attempts alone explaining the deficits.

One early preference can now be traced from its creation through its attempted
repair to a repeated holdout error:

| Source in learning run 2, correctness-only | Exact instruction or agent justification | What it establishes |
| --- | --- | --- |
| Training case **27**, **v10→[v11](skill-history/learning-run-2-correctness-only-v11-classic-imaging.md)**, creates `classic-imaging-interpretation` | After an incorrect epiploic-appendagitis answer: “This suggests a possible misalignment between the system's diagnostic criteria and the radiology report.” | The agent disputes the score and preserves its preferred diagnosis in a new skill, rather than discovering the true label. |
| Training case **29**, **v12→[v13](skill-history/learning-run-2-correctness-only-v13-classic-imaging.md)**, revises that skill | “The current skill lacks specificity about location and definitive signs, leading to a false positive diagnosis.” | It recognizes an inappropriate application and narrows the rule. |
| **50-case library v20**, [full skill](skills/self-update-correctness-only-r02/v20/skills/classic-imaging-interpretation/SKILL.md) | “If imaging shows no such lesion, do not make the diagnosis.” | The published rule has an explicit safeguard; the harmful behavior is not simply an unconditional instruction. |
| Holdout **position 16**, both inference seeds | Empty skills: correct pancreatitis. **v20: epiploic appendagitis**, after successfully reading this skill. | The error recurs despite the safeguard. CT describes heterogeneous pancreatic-head enhancement, but no required encapsulated-fat lesion with surrounding stranding. |

[Original v11/v13 proposed skill bodies and accepted-update provenance](reflection-reasons.json)
and [both holdout traces' selected evidence](below-baseline-examples.json) make
this chain inspectable. Another v20
[integration skill](skills/self-update-correctness-only-r02/v20/skills/imaging-interpretation-integration/SKILL.md)
also says to avoid unrelated rules. **A plausible early bias is a salient
diagnostic template being applied outside its conditions, despite added
warnings.** Deleting this skill has not been tested; this selected patient does
not explain all 42 net lost correct answers at 50.

### At 100 cases: inferred labels and competing diagnostic templates

At 100 cases, **v40 scores 78.000%**. Relative to empty skills it gains seven
appendicitis and 19 cholecystitis answers, but loses 21 diverticulitis and 27
pancreatitis answers. Thus the partial overall recovery still hides new losses.

In holdout **position 166**, both baseline seeds correctly diagnose diverticulitis;
both v40 seeds read
[`appendicitis-early-ct-interpretation`](skills/self-update-correctness-only-r02/v40/skills/appendicitis-early-ct-interpretation/SKILL.md)
and answer appendicitis. Its instruction says **“Do not delay diagnosis based on
lack of definitive signs”**, but requires a fluid-filled 7–8 mm appendix and RLQ
tenderness. The returned CT instead describes distal descending-colon wall
thickening with adjacent fat stranding; it does not report that appendix finding.
This is another concrete instance consistent with overapplying a diagnostic
template ([paired evidence](below-baseline-examples.json)), not proof of the
document's isolated effect.

A separate rule helps explain the pancreatitis losses. It was created **after**
the 50-case checkpoint, so cannot explain that earlier deficit.

At case **72 (v32→v33)**, the preceding diagnosis attempt is incomplete and submits no answer.
Reflection receives `correct: false` without GT. Nevertheless, it asserts:

> “The correct diagnosis is cholestatic liver disease, likely drug-induced (Ciprofloxacin).”

It creates
[`cholestatic-liver-pattern-interpretation`](skills/self-update-correctness-only-r02/v40/skills/cholestatic-liver-pattern-interpretation/SKILL.md),
prioritizing that diagnosis despite elevated pancreatic enzymes when imaging
is normal. **An execution failure has been interpreted as evidence for a new
diagnostic answer that the feedback never supplied.**

### The recovery shifts the preferred diagnosis; it is not uniform improvement

At **100→150**, accuracy rises **78.000% (v40)→88.250% (v55)**. The cholestatic rule is removed
at training case **135 (v50→v51)** to make room for a CT cholecystitis skill. The agent writes:

> “To maintain the library size, the least directly applicable skill must be replaced.”

Its justification judges relevance against the current case. Meanwhile,
replacement pancreatitis rules are present. In holdout position 3, both seeds
change from the incorrect “cholestatic liver disease” to an accepted pancreatitis
diagnosis after reading the newer rules.

The aggregate tradeoff is revealing: pancreatitis correct answers increase
**79→175 out of 190**; total correct answers increase by only 82, so other diseases
lose 14 net. Pancreatitis **recall rises 41.58%→92.11%, while precision falls
90.80%→76.42%**. The later library labels 54 non-pancreatitis attempts as
pancreatitis, versus eight earlier. It has become more willing to choose that
diagnosis—recovering true positives and creating false positives.

![Changes in accuracy by disease across both learning runs.](../figures/skill-mechanisms/classes.png)

**Figure 2.** Class-specific accuracy, averaged over two seeds. Each seed has
178 appendicitis, 81 cholecystitis, 46 diverticulitis and 95 pancreatitis patients.
This explains why an overall curve can rise while another disease gets worse.

### Late correctness-only updates add procedural demands—even after correct answers

At **150→250**, accuracy falls **88.250% (v55)→84.125% (v91)**. The paired accounting is:
**36 correct→unfinished, 51 correct→completed wrong, and 54 wrong→correct**,
for 33 net lost correct answers. Diagnostic changes remain substantial, but
unfinished attempts now explain much of the net decline.

The late procedural rules are introduced or reinforced after correctly scored
training answers. At case **242**, the agent creates the [skill-use protocol](skills/self-update-correctness-only-r02/v91/skills/skill-usage-protocol/SKILL.md) to
“clarify the distinction between skill-based guidance and tool calls.” At case
**249 (v90→v91)**, its reason for strengthening [lab validation](skills/self-update-correctness-only-r02/v91/skills/lab-value-validation-for-etiologic-diagnosis/SKILL.md) is:

> “A reusable skill should mandate explicit validation of abnormal CBC values when diagnosing inflammatory conditions, even if the values are clearly abnormal.”

The goal is reliability; the resulting instructions demand more work. From
150 to 250, average skill reads grow **3.20→8.86 per diagnosis attempt**, repeated
reading of the same file grows **12.875%→56.625%**, and cumulative input grows
**25,584→50,004 tokens**. Unfinished attempts grow **0→38 out of 800**.

![Skill reading and execution cost across the learning curves.](../figures/skill-mechanisms/usage.png)

**Figure 3.** **Teal = GT; orange = correctness-only. Solid/circles = learning
run 1; dashed/squares = learning run 2.** Each point summarizes 800 attempts
on the same 400 patients. “Per case” means per diagnosis attempt, including failures.

- **Read at least one skill:** successfully receive a skill file's contents.
- **Read the same skill repeatedly:** receive the same file at least twice
  within one case; reading two different files once each does not count.
- **Skill-file reads:** count every successful read, including repeats.
- **Model turns:** model steps, each allowing multiple tool calls. **Total input
  tokens** sum all calls, not one prompt's length.
- **Invalid tool-name calls:** attempts containing an `UNKNOWN_TOOL` error,
  such as calling a skill filename as a clinical tool.

In a traced unfinished case, the agent repeatedly calls nonexistent tools,
reads skills to recover, and requests imaging again after using the available
report. It makes 16 skill reads and stops without a diagnosis. Across 37
`max-tokens` terminations at this checkpoint, the last call has 12,065–13,487
input tokens and a median of one output token. The adapter's 4,096-token safety
reserve can exhaust output allowance before the nominal 16K context is full
([runtime evidence](skill-mechanisms-runtime.json)).

**The deletion experiment tests this mechanism:** removing the three procedural
skills reduces unfinished cases **10→0** and input by **40.2%**, but accuracy
changes **88.000%→87.750%** against a fresh intact control. Nine failed answers
are rescued and four completed errors corrected, but 14 correct answers become
wrong. Fixing execution does not necessarily preserve diagnostic choices.

The fresh intact control itself improves over the original seed-0 score,
82.500%→88.000%, despite matching recorded model, prompt and skill settings.
Scheduling and agent-visible paths may contribute. Therefore, use the fresh
control for the deletion contrast; do not present deletion as a gain over 82.500%.
Removing only the skill-use protocol also fails to improve accuracy (86.000%).

### GT also regresses when a competing diagnostic rule gains priority

The GT curve declines **89.625%→87.000%** at 150→250, with no unfinished attempts
at either checkpoint. At training case **211 (v38→v39)**, the agent explicitly strengthens
an impacted-gallstone rule so that:

> “neck obstruction overrides pancreatitis diagnoses, even with elevated LFTs.”

In holdout position 21, both seeds change from correct gallstone pancreatitis
to incorrect cholecystitis. The later agent reads the
[impacted-stone rule](skills/self-update-gold-r02/v47/skills/diagnose-cholecystitis-with-impacted-stone/SKILL.md),
but the returned ultrasound does not describe an impacted neck stone. This is
consistent with applying the new priority outside its stated condition.
Other rules also change; the individual effect is not isolated.

## What the curves teach us—and what remains untested

| Observed pattern | Supported interpretation | Remaining attribution gap |
| --- | --- | --- |
| First GT curve improves | A more explicit diagnostic priority can help; deleting the lipase document lowers accuracy in a fresh-control test. | It is not the sole proven cause of the full historical gain. |
| First correctness-only curve declines | Completed diagnoses are lost; candidate changes include a stricter gate and deletion of useful guidance to free capacity. | Restore the earlier pancreatitis rule and the removed appendix rule in separate tests. |
| Second correctness-only curve starts low, then rises | Early losses are mostly diagnostic; later recovery changes which disease is favored, trading precision for recall. | Early template misapplication is traced, but its share of the total deficit is not isolated. |
| Second correctness-only curve falls again | Procedural demands increase reading and unfinished cases; deletion reduces cost but does not improve overall accuracy. | Separate context allowance from document content and diagnostic tradeoffs. |
| Second GT curve falls | GT can also strengthen a competing rule that is misapplied; every case still finishes. | Test the suspect priority rule rather than attributing the drop to context. |

The common failure is **a locally plausible repair becoming a general instruction
without checking what earlier behavior it displaces**. The quoted proposals show
how that can happen: inferred labels, stronger “must” requirements, and deletion
of supposedly redundant skills. This is a synthesis of the selected evidence,
not proof that every update follows the same mechanism.

The analysis uses all 12 adjacent checkpoint comparisons and five deletion/control
runs; quoted cases and justifications are selected examples. Two learning runs,
reused holdouts, differing evaluation batching and one seed per deletion condition
limit effect-size and generalization claims. The first run's 50/150 checkpoints
were retrospective. All quoted clinical statements are model-generated and can
be wrong, even when the diagnosis score improves.

<details>
<summary>Evidence, definitions and reproduction</summary>

- [All checkpoint metrics](skill-mechanisms-data.json) and
  [paired changes and file diffs](checkpoint-changes.json).
- [Below-baseline paired examples](below-baseline-examples.json),
  [holdout trace excerpts](skill-mechanisms-examples.json) and
  [accepted update justifications](reflection-reasons.json). These retain hashes;
  full clinical traces remain local. The latter extractor checks archive bytes,
  the selected candidate and the published proposal before selecting exact quotes.
- [Deletion/control results](skill-mechanisms-probes.json): five seed-0 runs,
  400 holdouts each. Every retained skill file is unchanged; literal removal also
  changes descriptions, prompt length and sometimes leaves missing references.
  GT probes use neutral equal-length paths; procedural probes do not. All five
  passed artifact and durable-copy audits. The lipase probe has individual
  reversals too: holdout position 79 is wrong with the fresh intact control and
  correct after deletion, despite the aggregate loss.
- [Original evaluation provenance](feedback-replications.md),
  [runtime inspection](skill-mechanisms-runtime.json), and
  [predeclared follow-up experiments](three-a100-followup-protocol.md).

![Fresh-control deletion experiments: accuracy, unfinished cases and input cost.](../figures/skill-mechanisms/probes.png)

**Deletion experiments.** Removing the GT lipase rule hurts accuracy; removing
procedural rules reduces cost without improving accuracy. These are separate
questions from whether an entire later library performs worse.

A successful read requires returned file content; descriptions are also visible
before reading. Exposure does not establish faithful application. Unfinished
means status other than `completed`; all attempts remain in score denominators.
The ongoing Qwen3.8-editor experiment is separate from these MoE curves.

```bash
# From published checkpoint data and skill snapshots; no GPU needed.
python scripts/evaluation/summarize_checkpoint_changes.py
# Requires original compressed training runs; extracts selected exact quotes.
python scripts/evaluation/extract_reflection_reasons.py \
  --runs-root /path/to/runs --output /path/to/reflection-reasons.json
# In a plotting environment with matplotlib 3.10.1 and numpy 2.2.6:
python scripts/evaluation/plot_skill_mechanisms.py
python scripts/evaluation/extract_below_baseline_examples.py --runs-root /path/to/runs
```

</details>
