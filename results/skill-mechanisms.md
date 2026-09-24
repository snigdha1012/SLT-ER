# What the learned skills actually change

**A trace-based analysis of two independent MoE learning repetitions.**
[Main results](../README.md#feedback-comparison) · [Exact checkpoint libraries](skills/README.md) ·
[Aggregate evidence](skill-mechanisms-data.json) · [Case excerpts](skill-mechanisms-examples.json)

Read Sections 1–4 for what was learned and loaded, Sections 5–6 for diagnostic
and execution failures, Section 7 for the five frozen-library probe runs, and
Section 8 for conclusions and follow-up. This report covers MoE self-update;
the ongoing Qwen3.8-editor experiment has no results in this report.

The agent really loads the learned Markdown instructions. What it learns changes
both **which diagnosis it chooses** and **how it spends its limited actions and
context before answering**. Those effects can move in opposite directions.
A larger library, more revisions, or more skill calls is not by itself evidence
of better learning.

The clearest repeated result is that gold-diagnosis feedback outperforms
correctness-only feedback at 150 and 250 training cases in both repetitions.
At 250, the GT advantage is **12.500 percentage points in Learning run 1**
(91.625% versus 79.125%) and **2.875 points in Learning run 2** (87.000% versus 84.125%).
The direction repeats; its magnitude does not. Both GT trajectories exceed the
empty-library baseline at every measured checkpoint, but Learning run 2 GT also regresses
from 150 to 250. More training is therefore not a guarantee even with labels.
The mechanisms are less uniform: one weak library steers completed answers toward
incorrect diagnoses; another induces repeated skill loading and unfinished
sessions. A single explanation such as “the weaker feedback teaches nothing”
does not fit these records. The advantage size is not established as stable:
a fresh intact-library evaluation in Section 7 also reveals substantial
evaluation sensitivity, even before any document is removed.

This report distinguishes three levels of evidence:

| Evidence | What it establishes | What it does not establish |
| --- | --- | --- |
| A matching `skill` call and successful returned skill content | The instructions entered the model's session | That the model followed every instruction, or needed that skill to answer correctly |
| Same patient and inference seed, different saved library | Which answers and execution outcomes changed alongside a library update | The isolated effect of one edited rule |
| Frozen-library removal experiment | Sensitivity to a specified intervention under the recorded evaluation setup | A generally better skill library, or generalization to new patients |

All clinical rules quoted here are **model-generated experiment artifacts**, not
validated guidelines. The metric scores the primary diagnosis; it does not
validate treatment recommendations, causal explanations, or every detail of a
correctly scored answer.

## 1. What is being compared?

Here “MoE” is Qwen3-30B-A3B-Instruct-2507-FP8, with thinking off. Its weights
never change; only the Markdown library carries information between fresh case
sessions. Four learning runs start with empty libraries. In Learning run 1 the training engine seed
is 1; in Learning run 2 it is 2. Each run processes the same ordered 250 training patients.
GT receives score, correct diagnosis and trajectory; correctness-only receives
score and trajectory, without the explicit answer label. A correct score can
still confirm the agent's proposed diagnosis. Both conditions use the same MoE
for diagnosis and reflection, with fixed weights, 16K diagnosis context, 64K
reflection context from case one, and a capacity of 12 skills / 32,000 UTF-8 bytes.

Each frozen 50/100/150/250-case library is tested on the same 400 held-out
patients with inference seeds 0 and 1. A checkpoint therefore has **800 sessions,
not 800 independent patients**. The primary checkpoint analysis covers 1,000
training steps and 12,800 holdout sessions across four training trajectories.
The five probes in Section 7 add 2,000 sessions on the same holdouts; all these
evaluations use only 400 distinct holdout patients. Learning run 1's 50/150 checkpoints were added retrospectively; all four
were specified before Learning run 2. Learning run 2 changed evaluation batching after its first run;
[the recorded amendment](feedback-replications.md#evaluation-deployment-amendment-2026-09-24)
prevents attributing all between-repetition variation exclusively to training seed.

![Correct, completed-but-incorrect, and failed sessions across both repetitions.](../figures/skill-mechanisms/outcomes.png)

**Figure 1.** Each bar pools the two inference seeds with the original fixed
denominator. Purple indicates failed/incomplete sessions; gray indicates a
completed session with an incorrect scored answer. The dashed line is the
[current empty-library baseline](baselines.md), 80.750%. It is the overall
baseline, not a class-specific baseline or an uncertainty interval.

## 2. Skill count saturates; learning continues through replacement and rewriting

![Skill count, text size, and cumulative published changes over all 250 training cases.](../figures/skill-mechanisms/growth.png)

**Figure 2.** Every training step is included, not just evaluated checkpoints.
A new version means an actual content change. Rejected proposals and validated
no-change decisions do not increment the version. Text size is bytes, not tokens.
The 12-skill ceiling does not imply that the 32,000-byte ceiling has been reached.
Version numbers are local to each run: two libraries called `v35` need not share
any content. Use the run name and manifest hash to identify a library.

| Learning run | Skills at 50 / 100 / 150 / 250 | First reaches 12 | Published updates through 250 | Text bytes at 250 |
| --- | --- | ---: | ---: | ---: |
| Learning run 1 GT | 10 / 12 / 12 / 12 | Case 55 | 67 | 19,740 |
| Learning run 2 GT | 7 / 11 / 12 / 12 | Case 124 | 47 | 19,108 |
| Learning run 1 correctness-only | 12 / 12 / 12 / 12 | Case 45 | 85 | 16,292 |
| Learning run 2 correctness-only | 12 / 12 / 12 / 12 | Case 49 | 91 | 19,426 |

Across the 1,000 training steps there are **290 published changes, 689 validated
no-change decisions, and 21 rejected updates**. GT accounts for three rejections
across its 500 steps; correctness-only accounts for 18. The trajectories include
substantial successful publication even where later holdout performance is weak.

The correctness-only runs fill their libraries earlier and publish more changes.
That does not translate into higher late-checkpoint accuracy. Most evaluated
libraries already contain 12 skills, yet their accuracies range widely. The
important changes are **what a rule says, when it applies, what it overrides,
and whether it can cause a loop**.

For example, Learning run 1 GT's 100→150 improvement occurred with **the same 12 skill
names**. Only three files differed: `rule-out-pancreatitis-with-lipase`,
`diagnose-cholecystitis-ct-stranding`, and `standardize-lab-test-names`.
Conversely, between Learning run 2 correctness-only v55 and v91, six skill names were
replaced and all six retained files were edited. Calling that change simply
“six additional skills” would be incorrect: the total remained 12.

## 3. What is inside the libraries?

The files mix disease interpretation with instructions about how to operate the
agent. These are illustrative content groups, not an automated medical taxonomy.
The linked files preserve the exact evaluated bytes.

| Type of instruction | Concrete example | Potential effect on the agent |
| --- | --- | --- |
| Prioritize one diagnosis over another | Learning run 1 GT [lipase rule at 150](skills/self-update-gold/v44/skills/rule-out-pancreatitis-with-lipase/SKILL.md): prioritize pancreatitis with epigastric pain and reported lipase >8× the reference upper limit, even with competing biliary findings | Changes the diagnosis selected from the same evidence |
| Interpret incomplete or subtle imaging | Learning run 2 correctness-only [cholecystitis CT rule](skills/self-update-correctness-only-r02/v55/skills/cholecystitis-ct-diagnosis/SKILL.md) accepts wall edema and stranding without a visible stone | Changes the threshold for a disease label |
| Override a competing rule | Learning run 2 GT [impacted-stone rule](skills/self-update-gold-r02/v47/skills/diagnose-cholecystitis-with-impacted-stone/SKILL.md) explicitly gives cholecystitis precedence over pancreatitis | Can help a matching case or dominate an inappropriate one |
| Specify a different primary diagnosis | Learning run 2 correctness-only [cholestatic rule](skills/self-update-correctness-only-r02/v40/skills/cholestatic-liver-pattern-interpretation/SKILL.md) prioritizes cholestatic liver disease despite elevated pancreatic enzymes | Can divert an answer away from the benchmark gold label |
| Gate further reasoning on tool results | Learning run 2 correctness-only [imaging availability](skills/self-update-correctness-only-r02/v91/skills/imaging-availability-validation/SKILL.md): request imaging again or use alternatives; do not proceed until a valid report is confirmed | Can increase repeated requests when the archive has no more reports |
| Govern skill/tool use itself | Learning run 2 correctness-only [skill-use protocol](skills/self-update-correctness-only-r02/v91/skills/skill-usage-protocol/SKILL.md): load a skill and follow its logic; do not invoke its name as a tool | Intended to repair tool misuse; actual behavior needs verification |

Updates are not restricted to wrong answers. In Learning run 2 correctness-only, **53 of
91** published updates follow a correct diagnosis, 35 follow a completed wrong
answer, and three follow incomplete/error sessions. The corresponding GT counts
are 24, 23 and zero. A positive diagnosis score confirms the label, not every
reasoning step or newly proposed workflow instruction. The loop still needs to
decide which part of the trajectory deserves credit.

These are not a curated, mutually consistent textbook. Some rules have narrow
conditions, absolute precedence language, overlapping scope, or different
conditions in their description and body. A file passing format and load tests
does not establish clinical correctness. There is also no guarantee that an
instruction introduced to fix the latest training error will preserve earlier
capabilities.

## 4. Does the LLM actually use the skills?

**Yes, in the observable sense of receiving their content.** At each checkpoint,
82.0–100.0% of holdout sessions successfully load at least one skill (pooling the
two seeds). We count a load only when a `skill` call has a matching tool result
containing the returned `<skill_content ...>` block. Merely naming a skill does
not count.

Two routes expose skill information:

1. The runtime inserts the available names and descriptions into the session.
2. The agent calls `skill({"name": "..."})` to retrieve a file's instructions.

A skill is **a document**, not a new executable clinical tool. A call such as
`skill-usage-protocol({})` is invalid: the tool catalog contains `skill`, not an
executable tool for every Markdown filename. Clinical examination, laboratory,
and imaging tools remain separate. See the [plugin configuration](../src/clinical_skill_loop/agent/patch.py).

Descriptions themselves can influence a diagnosis even without a successful
body load. Accordingly, “no skill call” does not prove no exposure; “loaded”
does not prove faithful application. A removal intervention removes both the
catalog description and the retrievable body.

![Actual successful skill loads, repeated loads, model steps, input tokens and unknown-tool errors.](../figures/skill-mechanisms/usage.png)

**Figure 3.** Means or proportions over both seeds; input tokens are cumulative
across model calls. A 50,000-token cumulative input total does **not** mean a
single prompt exceeded 16K. Unknown-tool errors include all invalid tool names,
not only skill names. The code also records the individual names for inspection.

Learning run 2 correctness-only changes particularly strongly from 150 to 250:

| Observed behavior | 150-case library v55 | 250-case library v91 |
| --- | ---: | ---: |
| Successful skill loads per session | 3.20 | 8.86 |
| Sessions loading the same skill repeatedly | 12.875% | 56.625% |
| Sessions loading all 12 skills in model step 1 | 6.750% | 37.375% |
| Mean model steps | 6.42 | 7.76 |
| Mean cumulative input tokens | 25,584 | 50,004 |
| Failed/incomplete sessions across both seeds | 0 / 800 | 38 / 800 |

The library text grows only **11.5%** over this interval (17,415→19,426 bytes),
but mean cumulative input grows **95.5%**. Changes in retrieval and repetition
amplify the cost of a modest increase in stored text.

A model step can contain several tool calls: loading all 12 documents can
consume a substantial context margin in one step. The step budget alone therefore
does not describe the operational cost of skill use.

All 38 failed 250-case sessions contained repeated skill loads, but another
415 sessions with repeated loads still completed. Repetition is an observed
risk pattern, not a sufficient explanation on its own.

There is no universal “bad tool call ⇒ failed case” rule. Learning run 1 GT at 150 had
unknown-tool errors in 85.375% of sessions yet completed every session and
scored 91.500%. Many errors are recoverable. The relevant issue is the sequence
of recovery, repeated content loading, evidence gathering, and final submission.

## 5. Why can correctness-only fall below the empty baseline?

At the three checkpoints below baseline, **execution failure alone is
insufficient to explain the deficit**:

| Checkpoint | Observed accuracy | Failed sessions / 800 | Upper bound if every failed session became correct |
| --- | ---: | ---: | ---: |
| Learning run 1 correctness-only, 250 | 79.125% | 5 | 79.750% |
| Learning run 2 correctness-only, 50 | 75.500% | 8 | 76.500% |
| Learning run 2 correctness-only, 100 | 78.000% | 9 | 79.125% |

All three optimistic upper bounds remain below 80.750%. These are arithmetic
bounds that hold completed answers fixed, not simulated budget interventions.
A larger budget might also change completed answers; that possibility is not
tested by this calculation. Most of the deficit is in completed
answers. “We only need to allow more tokens” is therefore not supported as a
complete explanation.

Correctness-only feedback can reveal that an answer was wrong without specifying
which diagnosis should replace it. Reflection must infer a repair from the same
observations. The learned cholestatic rule below is a concrete example of an
incorrectly directed repair. This is a plausible mechanism supported by file
content and traces, not proof that missing GT is the sole cause of every error.

![Disease-specific accuracy over training checkpoints in both repetitions.](../figures/skill-mechanisms/classes.png)

**Figure 4.** Percent correct within each fixed diagnosis class, averaged over
inference seeds. These are class accuracies; the top row repeats the same
empty-library reference in both panels. The four classes have different sample sizes.

The below-baseline checkpoints fail in different classes. The table shows net
correct-answer changes against the two-seed empty baseline (800 sessions total):

| Below-baseline checkpoint | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Learning run 1 correctness-only, 250 | −50 | −9 | +11 | +35 | −13 |
| Learning run 2 correctness-only, 50 | −18 | −6 | +1 | −19 | −42 |
| Learning run 2 correctness-only, 100 | +7 | +19 | −21 | −27 | −22 |

For example, the first row is below baseline **despite improved pancreatitis
answers**. Its losses concentrate in appendicitis. The diagnostic effect is a
redistribution of decisions, not a uniform reduction in model capability.

Learning run 2 correctness-only improves from 78.000% at 100 to 88.250% at 150. Pancreatitis
answers rise from **40/39 to 84/91** correct (95 patients per seed): +96 across
both seeds, while total correct answers increase by only +82. Other classes
therefore partly offset this gain. The apparent recovery is not a uniform
improvement across all clinical tasks.

The recovery also changes which disease the library tends to favor. At 150,
40 cholecystitis sessions are predicted as pancreatitis. The pancreatitis
tradeoff is:

| Learning run 2 correctness-only | Correct pancreatitis answers / 190 | Other cases labeled pancreatitis | Recall: fraction of pancreatitis found | Precision: fraction of pancreatitis predictions correct |
| --- | ---: | ---: | ---: | ---: |
| 50 cases | 87 | 1 | 45.79% | 98.86% |
| 100 cases | 79 | 8 | 41.58% | 90.80% |
| 150 cases | 175 | 54 | 92.11% | 76.42% |
| 250 cases | 131 | 8 | 68.95% | 94.24% |

![Precision and recall of pancreatitis diagnoses across the four Learning run 2 correctness-only libraries.](../figures/skill-mechanisms/precision-recall.png)

**Figure 5.** Arrows indicate training chronology, not a threshold sweep or
performance between measured checkpoints. Axes zoom in on the observed range.
All four points use the same 95 pancreatitis patients and all other holdouts
with two inference seeds.

Thus, the 150-case library finds many more pancreatitis cases, but also calls
pancreatitis more often on other patients. A priority rule can be useful for
missed cases while creating new false positives. “Helpful” and “harmful” need to
be attached to a particular use and outcome, rather than assigned permanently
to a skill filename. These metrics use the scorer's disease mapping, pool both
inference seeds, and retain failures in the recall denominator. The 250-case
point also reflects execution failures, so this is not an isolated measurement
of diagnostic thresholds.

### Example A: a candidate helpful diagnostic update

**Learning run 1 GT, holdout position 79, seed 0:** the 100-case library returns acute
cholecystitis; the 150- and 250-case libraries return acute pancreatitis, the
gold diagnosis. The recorded tests include lipase 3,123 IU/L (upper reference
60) and amylase 933 IU/L (upper reference 100).

At 150, the agent successfully loads `rule-out-pancreatitis-with-lipase`, along
with two cholecystitis skills. Compared with its
[100-case form](skills/self-update-gold/v35/skills/rule-out-pancreatitis-with-lipase/SKILL.md),
the [150-case form](skills/self-update-gold/v44/skills/rule-out-pancreatitis-with-lipase/SKILL.md)
makes the pancreatitis priority explicit in the description and allows use of
lipase reported in the history, rather than waiting for another tool confirmation.
Across both seeds in that interval, correct pancreatitis answers rise by
46 (116→162), while total correct answers rise by 45 (687→732). This gives a
concrete, trace-supported candidate for a useful change in the 100→150 interval. It does not isolate that rule from the other two changed files.

The later `rule-out-pancreatitis-severe-lipase` is first created at training case
223 and revised at 227. It is loaded in the 250-case trace, but **cannot explain
the earlier 150-case gain**. Version chronology matters when assigning credit.

### Example B: an apparently harmful rule is removed, and the answer changes

**Learning run 2 correctness-only, holdout position 3, seed 0:** at 100 cases, the agent
loads `cholestatic-liver-pattern-interpretation` and `imaging-first-rule`, then
answers **“cholestatic liver disease.”** This is a completed, incorrectly scored
answer, not a timeout or a missing JSON response.

The cholestatic file explicitly tells the agent to favor that diagnosis over
pancreatitis when imaging is normal, even if lipase is elevated. It was created
at training case 72, revised at 121, and removed at 135. At its creation, the
preceding solve had submitted **no answer**: the reflection received
`status: incomplete`, an empty final response, and `correct: false`, with no gold
diagnosis. Nevertheless, it published a new diagnostic-priority rule. The zero
score did not identify a specific wrong diagnosis to replace. By the 150-case library,
`pancreatitis-clinical-diagnosis-pending-imaging` and
`obstructive-pancreatitis-clinical-bridge` are present. The same patient's agent
loads both and answers **“Obstructive pancreatitis,”** which the scorer accepts.
Both inference seeds change from incorrect to correct for this patient.

This is strong evidence that the library contains instructions capable of
steering the observed answer in opposite directions. It is **not a clinical
validation of the replacement rule**: the bridge file contains additional
conditions and treatment instructions that this diagnosis-only score does not
test. Several files changed between v40 and v55, so neither the +10.25-point
aggregate recovery nor this individual correction can be assigned solely to
removing the cholestatic rule.

### Example C: GT also learns rules that can interfere with a correct diagnosis

**Learning run 2 GT, holdout position 21, seed 0:** at 100 cases the answer is **“Gallstone
pancreatitis”** (correct). At 250 it is **“Acute cholecystitis due to impacted
gallstone”** (incorrect). The same reversal occurs with seed 1.

The 250-case trace obtains lipase **491 IU/L** (upper reference 60), loads the
mild-lipase and impacted-stone rules, and returns the latter diagnosis. The
returned ultrasound describes gallstones without wall thickening or
pericholecystic fluid; it does not describe an impacted neck stone. The
[impacted-stone skill](skills/self-update-gold-r02/v47/skills/diagnose-cholecystitis-with-impacted-stone/SKILL.md)
was introduced at case 206 and revised at 211, and explicitly gives
cholecystitis precedence over pancreatitis. The trace is consistent with applying
that rule outside its stated imaging condition.

Meanwhile, the [mild-lipase rule at 100](skills/self-update-gold-r02/v21/skills/assess-pancreatitis-mild-lipase/SKILL.md)
explicitly includes lipase >100 and <1,000, whereas its
[250-case form](skills/self-update-gold-r02/v47/skills/assess-pancreatitis-mild-lipase/SKILL.md)
emphasizes transaminases or duct dilation, even with normal lipase. The relative
salience and scope of the competing rules changed. This is an example of
**diagnostic regression despite successful task completion**, not evidence that
GT prevents harmful updates.

### Example D: the first repetition also loses a correct diagnostic behavior

**Learning run 1 correctness-only, holdout position 170:** both empty-library seeds correctly
answer appendicitis. Both 100-case seeds also receive credit for appendicitis;
both 250-case seeds instead answer diverticulitis.

The seed-0 100- and 250-case sessions receive the same CT text: stranding around
the appendix, heterogeneous enhancement, and dilation to **12 mm**. The report
states that no organized fluid collection is seen. At 100, the agent loads
[interpret-negative-appendix-ct](skills/self-update-correctness-only/v35/skills/interpret-negative-appendix-ct/SKILL.md),
whose description explicitly treats dilation or fluid as positive evidence for
appendicitis. That file is removed at training case **154**. At 250 the agent
loads [avoid-epiploic-sigmoid](skills/self-update-correctness-only/v85/skills/avoid-epiploic-sigmoid/SKILL.md),
which prioritizes diverticulitis for *sigmoid* abnormalities, and returns
“Acute sigmoid diverticulitis with abscess formation.” The returned CT does not
describe those sigmoid findings or an organized collection.

This is a concrete completed-answer regression in the class responsible for
most of Learning run 1's late losses. Eight of the 12 skill names are replaced between
100 and 250, and three retained files are edited, so removal of the appendix
rule cannot be singled out as the proven cause. Also, the earlier answer added
“with perforation”: the scorer's credit for appendicitis does not validate that
qualifier. A correct primary-diagnosis score is a narrower claim than a fully
supported clinical answer.

All example numbers are zero-based positions in the fixed holdout split, not
patient identifiers. [The extracted evidence](skill-mechanisms-examples.json)
records final diagnoses, actual tool calls, successful skill returns, laboratory
values, event sequence numbers and source-file hashes. Examples were selected
post hoc to illustrate mechanisms; they are not a random sample.

## 6. What does “diagnosis quality and execution ability” mean?

For these runs, the scored outcome can be separated as:

**Overall accuracy = completion rate × accuracy among completed sessions.**

This is an accounting identity because failed sessions receive zero. It does
not mean the two factors are independent: the same skill can affect both, and
conditioning on completed sessions can change which patients remain.

![Paired outcome transitions for Learning run 2 correctness-only from 150 to 250 training cases.](../figures/skill-mechanisms/transitions.png)

**Figure 6.** Pairing is by patient position and inference seed. The 800 entries
are repeated evaluations of 400 patients. “Wrong” means completed but scored
incorrect; “failed” includes incomplete sessions.

Learning run 2 correctness-only drops from 706 to 673 correct sessions (−33, or −4.125
percentage points). The exact transition accounting is:

- **36** previously correct sessions become failed/incomplete.
- **51** previously correct sessions finish with an incorrect answer.
- **54** previously incorrect sessions become correct.
- Therefore **−36 −51 +54 = −33**.

There are 38 failed sessions at 250; 36 had previously been correct and two
previously wrong. Among the sessions that complete at 250, gains and diagnostic
regressions almost balance (+3 net). Accuracy conditional on completion is 88.250% at 150 and 88.320% at
250, but reporting only that quantity would hide the failed sessions and change
the evaluated population. The official 250-case score remains 84.125%. This does **not** mean there were no harmful
diagnostic changes: 51 previously correct answers still became completed errors.

### Example E: a protocol meant to prevent tool misuse participates in a loop

**Learning run 2 correctness-only, holdout position 24, seed 0:** the 250-case library does not submit a final diagnosis. Its gold label is
appendicitis. The earlier 150-case session completed but was also scored
incorrect; this example illustrates the execution loop, not one of the 36
correct-to-failed transitions.

| Model step | Recorded action with the 250-case library |
| ---: | --- |
| 1 | Loads all 12 skills, including the procedural rules |
| 2–4 | Requests examination, laboratories and CT |
| 5 | Calls `lab-value-validation-for-etiologic-diagnosis` as a tool → `UNKNOWN_TOOL` |
| 6 | Loads that document correctly through `skill` |
| 7 | Calls `skill-usage-protocol` as a tool → `UNKNOWN_TOOL` |
| 8 | Loads the protocol through `skill` |
| 9–10 | Repeats the invalid lab-validation call and reloads the same document |
| 11–12 | Calls the appendicitis skill as a tool, gets an error, then loads it |
| 13 | Requests CT again → “No further report available for this region and modality.” |
| 14 | Stops with `max-tokens`; no final diagnosis |

The three procedural files entered or changed late: imaging availability at
case 232; skill-use protocol at 242/243; lab validation revised at 249. All four
of those training cases had correctly scored diagnoses. Correct answers can
still trigger changes to workflow instructions; a positive diagnosis score does
not validate the generality of that new workflow. The final
lab-validation description demands proactive validation and says “Do not proceed
without validation.” These instructions can add operational work without adding
new clinical observations.

This particular session records **16 successful skill loads**, four invalid
skill-name calls and 14 model steps. Its last model call reports 12,293 input
and seven output tokens with provider stop reason `length`; cumulative output
across the session is only 648 tokens. The recorded `max-tokens` termination is
therefore **not evidence that it generated a 4,096-token final answer**. We retain
the runtime's termination label rather than treating cumulative tokens as a
single context length.

Inspection of the installed runtime supplies an important explanation: its
OpenAI-compatible adapter reduces the requested generation allowance to
`min(4096, max(1, 16384 - estimated_context_tokens - 4096))`. The second 4,096 is
a safety reserve. Thus, available output can approach zero around an estimated
12K input even with a nominal 16K model context. Repeated skill bodies can consume
that margin. The seven-token terminal response is consistent with this mechanism;
the original trace does not retain the actual HTTP `max_tokens` value, so we do
not claim to have measured that final request allowance directly. The
[runtime inspection record](skill-mechanisms-runtime.json) identifies the binary
and formula. Across **all 37** `max-tokens` terminations at this checkpoint,
the last model call has 12,065–13,487 input tokens and a median of **one output
token** (maximum 93); 34/37 have at most 32 output tokens. These recorded
terminal usages, exported in the aggregate data, support the same interpretation
beyond the illustrative case. The [inspection script](../scripts/evaluation/inspect_runtime_budget.py)
rechecks the embedded implementation without modifying it. The adapter's output
clamp was not changed for these probes.

## 7. Frozen-library interventions

The trace analysis motivated two narrowly defined, post-hoc tests. Neither test
updates skills or changes the original experiment scores. The same reused
400-patient holdout is used to investigate mechanisms, **not to select a new
production library or claim new generalization**.

The first test starts from Learning run 2 correctness-only v91 and compares the intact
library with removal of (a) the three procedural documents and (b) the skill-use
protocol alone. The removed trio is `skill-usage-protocol`,
`lab-value-validation-for-etiologic-diagnosis`, and
`imaging-availability-validation`. All remaining file bytes are unchanged. One retained rule,
`obstructive-pancreatitis-first`, still asks for the removed lab-validation skill;
another explicitly permits direct validation when it is unavailable. We do not
repair these references, because that would be a different intervention. The
trio test therefore measures literal document removal, including reduced prompt
size and any resulting missing references; it does not isolate semantics from
length or identify which of the three documents is responsible.

The second test starts from Learning run 1 GT v44
and compares its intact library with removal of
`rule-out-pancreatitis-with-lipase`. This tests a candidate useful rule from
Example A. A new intact control is needed because the original Learning run 1 evaluation
used different batching and an earlier source revision (`09029da`; these probes
use `4511824`). The model revision, packages and patient split match. Before
either GT probe began, its output directories
were changed to neutral, equal-length names (`mechanism-g01` / `mechanism-g02`)
to reduce the directory-name confound exposed by the first intact repetition.
The earlier procedural cohort was left unchanged. Both intervention sets use fresh seed-0 services,
four concurrent independent holdout sessions, the same model revision, system prompt,
tools and 16K/4,096-output/20-step/900-second budgets. Within a session, cases
still use frozen skills; there is no learning or cross-patient conversation.

The fresh intact v91 control scores **352/400 (88.000%)**, with ten incomplete
sessions, whereas the original seed-0 evaluation scored **330/400 (82.500%)**,
with 26 failed/incomplete sessions. Model/server arguments, recorded server
environment, agent source hashes, packages, settings, system-prompt hash and
skill manifest match. A fixed engine seed therefore does not guarantee identical
multi-session results across these separately stored runs. Of the net +22 correct
answers, +16 come from exchanges with failed sessions (21 failed→correct versus
five correct→failed), and +6 from completed-answer exchanges (13 wrong→correct
versus seven correct→wrong). Concurrent request scheduling and the different runtime
paths embedded in skill responses are possible contributors; we have not
isolated them. The intact repetition was predeclared and is not a replacement
for the original score.

**All ablation differences must be measured against the new intact control,
not against 82.500%.** Even then, one run per condition cannot separate all
intervention effects from execution variability. A deletion changes descriptions,
body content and prompt length together. These are sensitivity probes, not a
precise causal estimate of a rule's clinical value.

### Procedural-rule removals: lower execution cost does not guarantee a better diagnosis

| Frozen v91 intervention | Correct / 400 | Accuracy | Failed / incomplete | Mean cumulative input | Mean model steps |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Intact library](skills/self-update-correctness-only-r02/v91) | 352 | 88.000% | 10 | 45,791 | 7.44 |
| [Remove the procedural trio](skills/mechanism-probes/without-procedural-trio) | 351 | 87.750% | 0 | 27,396 | 5.87 |
| [Remove only the skill-use protocol](skills/mechanism-probes/without-skill-usage-protocol) | 344 | 86.000% | 3 | 44,433 | 7.81 |

The trio removal reduces mean cumulative input by **40.2%** and completes all
400 sessions. Yet it loses one net correct answer. Of the ten previously failed
sessions, nine become correct and one becomes a completed wrong answer. Among
previously completed sessions, four wrong answers become correct but **14
correct answers become wrong**: +9 +4 −14 = −1. Completion improves while changes
in diagnostic choices offset that benefit.

Pancreatitis correct answers fall from 70 to 64, whereas appendicitis rises from
169 to 176. In the already selected holdout example **79**, the intact probe
returns pancreatitis in 14 steps; the trio-removal probe returns cholecystitis
in four. Both request lipase and receive 3,123 IU/L, and both load
`pancreatitis-clinical-diagnosis-override`. The faster run is wrong despite
receiving the relevant test and skill. That is another reason not to equate
loading with applying a rule successfully.

Removing just the protocol also reduces failures, but does not improve accuracy.
Sessions with unknown-tool errors actually rise from **107 to 183**. The
protocol may help some interactions even though it participates in the failed
trace in Example E. A document appearing in a bad trace is not sufficient
reason to classify it as globally harmful. These exploratory results do not
support deleting either set as an accuracy improvement.

All three runs passed full artifact and durable-copy audits. The
[probe data](skill-mechanisms-probes.json) include paired transitions, class
counts, selected call traces, unchanged-file hashes and audited manifests.
The original 32 evaluations remain the primary results.

### A candidate beneficial rule: aggregate support, individual reversals

| Frozen Learning run 1 GT v44 intervention | Correct / 400 | Accuracy | Failed / incomplete | Mean cumulative input | Mean model steps |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Intact library](skills/self-update-gold/v44) | 365 | 91.250% | 1 | 33,110 | 8.59 |
| [Remove the lipase-priority rule](skills/mechanism-probes/gt-v44-without-lipase-rule) | 347 | 86.750% | 1 | 34,485 | 8.71 |

Removing only `rule-out-pancreatitis-with-lipase` lowers measured accuracy by
**4.500 percentage points**. Pancreatitis correct answers fall from **83/95 to
60/95**, a loss of 23; the other three classes contribute a net gain of five
(appendicitis −2, cholecystitis +5, diverticulitis +2). Equal failure counts cannot
explain this gap. Both failed sessions exhaust the step budget, on different
patients. The paired transitions are 30 correct→completed wrong versus 12
completed wrong→correct; one correct→failed and one failed→correct cancel.
The net change is therefore **−30 +12 −1 +1 = −18** correct answers.

This supports a useful contribution from the lipase-priority document in this
library and evaluation setup. It does not establish a stable 4.5-point causal
effect: there is one run per condition, request scheduling can vary, and deletion
changes both descriptions and retrievable text. Nor does it assign all of the
historical 100→150 improvement to this file. Removing a document also does not
guarantee cheaper execution: mean cumulative input rises by about 4.2% here.

The preselected **Example A, position 79**, illustrates the limit of individual
attribution. The new intact run answers cholecystitis with perforation
(incorrect) and loads three other rules, **without loading the lipase rule's
body**. The deletion run answers pancreatitis (correct), loading the
severe-amylase rule twice instead. The original 150-case session had loaded the
lipase rule and answered correctly. All three observations are retained: the
same patient can take different skill-selection paths, and an aggregate benefit
does not imply that every patient benefits or that the rule is necessary for
every correct answer.

Both GT probes also passed artifact and durable-copy audits. Across the five
probe runs, all 2,000 case records were verified. These interventions strengthen
the distinction between diagnostic priorities and execution overhead while
preserving the limitations of reused holdouts and single-run comparisons.

![Accuracy, unfinished sessions and cumulative input cost for the frozen-library interventions.](../figures/skill-mechanisms/probes.png)

**Figure 7.** Each row is a separate intervention set with its own fresh intact
control. Accuracy includes every one of the 400 holdouts. Input tokens sum all
model calls in a session. Each bar is one seed-0 run, with no uncertainty interval;
these are post-hoc sensitivity measurements, not additional learning repetitions.

## 8. What can a PI conclude, and what should change next?

The evidence supports **learning instructions that change diagnoses and tool use**, with consequences
for both diagnostic choice and execution. It does not support interpreting the
Markdown files as a monotonically improving, clinically validated knowledge base.

| Question | Supported answer |
| --- | --- |
| Does the agent access learned skills? | Yes: actual body loads are visible in most sessions, and descriptions are exposed before loading. |
| Does correctness-only learn anything useful? | Yes: it produces above-baseline libraries and a strong 100→150 recovery in Learning run 2. Its checkpoint rankings and learning curves vary across the two repetitions; two runs do not establish a general stability difference. |
| Are there potentially harmful skills? | Yes: concrete diagnosis-priority and procedural rules align with observed wrong answers and loops. Individual-rule attribution requires interventions, not inspection alone. |
| Are there useful candidates with intervention evidence? | Yes: removing the Learning run 1 GT v44 lipase-priority document reduces accuracy from 91.250% to 86.750%, chiefly through pancreatitis losses, with equal failure counts. A single post-hoc pair does not establish a stable effect size. |
| Does GT prevent regressions? | No: Learning run 2 GT loses pancreatitis accuracy while all 250-case evaluation sessions complete. |
| Does more training or more skill use guarantee improvement? | No: all four libraries reach the same count ceiling, and extra calls can add cost without new evidence. |
| Can unfinished sessions alone explain the below-baseline scores? | No: even correcting every failed session, while retaining completed answers, leaves all three below-baseline checkpoints below the empty baseline. |

The [fixed follow-up program](three-a100-followup-protocol.md) first fills the
missing Qwen3.8-editor / correctness-only cell and tests diagnosis context
(16K versus 32K) × procedural-trio removal with frozen skills. These experiments
have no new holdout results yet. A [new-patient confirmation](confirmation-protocol.md)
is separately planned if time permits.

Beyond that program, candidate changes addressing the observed failure modes are:
distinguish the repair warranted by a diagnostic error from that warranted by
incomplete execution (the status is already visible, but both receive a zero
diagnosis score); test whether
new rules preserve earlier behavior on a **training-only** regression set;
and verify that an unavailable observation cannot trap the agent in repeated
requests. A successful diagnosis should not be treated as evidence that all
associated treatment or workflow statements are valid. Stable evaluation also requires controlling agent-visible runtime paths and
request-level randomness, rather than assuming an engine seed alone makes a
concurrent run identical. These are proposed future experiments, not
modifications applied to the scored runs here.

There are only two learning repetitions, a fixed patient order, and repeatedly
used holdouts. We cannot estimate the full distribution of learning outcomes,
identify a universally best checkpoint, or transfer a post-hoc ablation gain to
new patients without further evaluation. The feedback comparison also does not
by itself establish whether a stronger skill editor is better: that is a
separate experiment.

## Reproduce and inspect

The [analysis script](../scripts/evaluation/analyze_skill_mechanisms.py) reads
saved steps, skill manifests and full evaluation event streams. It exports
counts, hashes, per-checkpoint skill-use frequencies and paired outcome
transitions. The [example extractor](../scripts/evaluation/extract_skill_examples.py)
exports selected trace excerpts without patient identifiers or treatment text.
The [plot script](../scripts/evaluation/plot_skill_mechanisms.py) generates all
figures from the published aggregate JSON; both PNG and editable SVG files are
in [the figure directory](../figures/skill-mechanisms).

```bash
# Requires the original expanded run directories; does not modify them.
python scripts/evaluation/analyze_skill_mechanisms.py \
  --runs-root /path/to/expanded/runs \
  --output results/skill-mechanisms-data.json
python scripts/evaluation/extract_skill_examples.py \
  --runs-root /path/to/expanded/runs \
  --output results/skill-mechanisms-examples.json

# Figure-only reproduction requires no clinical archive, model, or GPU.
# Install these in a separate plotting environment if needed.
python -m pip install matplotlib==3.10.1 numpy==2.2.6
python scripts/evaluation/plot_skill_mechanisms.py
```

The [probe collector](../scripts/evaluation/collect_skill_probes.py) accepts
`--controls /path/to/procedural-control /path/to/gt-control`, with an optional
`--runs-root /path/to/expanded/runs` after relocation. It requires completed
controllers, checks the audited manifests and unchanged retained files, and
exports the probe JSON and deletion snapshots. These control records and full
traces remain local; the published JSON records their audited results and
effective settings. The runtime inspector accepts `--runtime-bin` and `--output`
and fails if its expected embedded implementation signatures are absent.

Definitions: a repeated skill load is a second or later successful load of the
same name within one session. Repeated imaging counts identical serialized
request arguments within a session; different arguments are not counted as the
same request. An unknown-tool error requires the recorded `UNKNOWN_TOOL` code.
Failure means any final status other than `completed`. A completed but
incorrect session includes a wrong disease label or an answer rejected by the
scorer. Successful loads show exposure; all load–outcome associations remain
subject to case difficulty and the model's own choice of what to load.

The underlying experiments passed [the published artifact audits](feedback-replications.md).
This analysis preserves their denominators, hashes and frozen libraries. Its
examples and ablations were selected after seeing outcomes and must be read with
that limitation.
