# How learned skills change diagnoses

[Main results](../README.md#feedback-comparison) ·
[All learning curves](#learning-curves-across-feedback-and-update-models) ·
[Skill snapshots](skills/README.md) ·
[Agent's update reasons](reflection-reasons.json) ·
[Paired checkpoint changes](checkpoint-changes.json)

Related follow-up: [fixed wording with GT self-update](library-appraisal.md).
In two learning runs per condition, negative evaluations of the library produce
more published edits, while stronger praise does not consistently improve
diagnosis. That report separates unfinished sessions from completed wrong
answers; it has not isolated the responsible skill edits.

## Executive summary

> [!IMPORTANT]
> **What the agent learns matters more than how many skills it accumulates.**
> Feedback and the update model shape the rules it writes. Those rules can improve
> later diagnoses, preserve a mistaken explanation, or discard useful guidance.
> Two controlled examples make this concrete: [restoring a discarded appendix
> guide](#a-full-library-trades-away-an-appendix-rule) helps on both patient cohorts,
> including a [replacement that keeps 12 skills](#restoring-the-guidance-without-adding-a-skill-slot);
> [removing selected instructions rather than a whole skill](#stronger-updater-a-restrictive-document-shifts-the-diagnosis)
> preserves useful guidance while reducing errors on the original cohort.

**Gold-diagnosis feedback (GT) and correctness-only feedback produced different learning
curves for the same diagnosis agent.** Both see the case, their actions, test results,
answer and whether it was correct; GT also supplies the correct diagnosis. We trace the
skill changes and the agent's reasons, then test selected explanations by removing or
restoring instructions. A later comparison removes both the score and gold diagnosis,
while still allowing reflection and skill updates.

- **Feedback changes the learning trajectory; GT does not guarantee steady
  improvement.** In the first self-update run, GT and correctness-only are nearly tied
  at 100 cases (**85.875% versus 86.375%**), but separate sharply by 250 (**91.625%
  versus 79.125%**). GT also leads at 150 and 250 cases in the second run, although the
  curve shapes differ and GT itself later declines. At 100→150 in the first run, GT
  gains pancreatitis answers while correctness-only loses them. [The two
  curves](#the-two-self-update-learning-runs) · [Rules behind that
  divergence](#1-first-learning-run-gt-rises-correctness-only-loses-diagnostic-behavior).

- **Different updaters extract different lessons from the same training case.** For the
  same patient, under GT feedback, Qwen3.8-27B-FP8 writes a guide to reassess prior
  surgical complications; Qwen3-30B-A3B-Instruct-2507-FP8 writes a focused instruction
  to check pancreatic enzymes. Another pair differs in how to select an alternative lab
  request. The models write different guidance for future decisions; clearer formatting
  alone does not establish better guidance. [Same-patient skill
  pair](#second-example-the-same-training-patient-the-same-gt-feedback-condition) ·
  [Complete tool-use examples](#stronger-updater-example-a-clearer-tool-use-guide).
  Without scores or gold diagnoses, both self-update runs deteriorate severely; the
  stronger-updater runs do not. These examples do not yet explain that performance gap.
  [Updater comparison figure](#without-evaluator-feedback-the-update-model-matters).

- **Knowing an answer was wrong does not tell the updater what to learn.** A
  correctness-only update turns its own explanation of an error into a restrictive
  pancreatitis rule. In another case, an unfinished answer marked incorrect becomes a
  new diagnostic rule even though the feedback supplied no diagnosis. The logs show what
  the agent inferred. Removing selected rules changes its answers, but correcting one
  mistake need not repair the whole library. [Restrictive
  rule](#correctness-only-100150-the-pancreatitis-rule-becomes-restrictive) · [Invented
  diagnosis](#at-100-cases-inferred-labels-and-competing-diagnostic-templates) ·
  [Early-rule deletion and its
  limits](#at-50-cases-an-early-diagnostic-preference-survives-attempted-repair).

- **Updates can discard useful guidance, and one skill can mix useful and harmful
  instructions.** Restoring a discarded appendix guide improves accuracy on both sets of
  patients, including a test that replaces another guide to stay within 12 skills.
  In a stronger-updater library, selectively removing a restrictive rule
  improves **78.250%→84.250%** on the original 400 patients; removing the whole document
  scores **80.500%**. Keeping the other content preserves pancreatitis answers. The
  overall gain on the other 400 patients remains uncertain. [Appendix
  restoration](#a-full-library-trades-away-an-appendix-rule) · [Selective versus
  whole-document
  deletion](#stronger-updater-a-restrictive-document-shifts-the-diagnosis).

- **Skill content and execution budgets jointly affect the score.** Some procedural
  instructions create longer interactions and unfinished diagnoses. More diagnosis
  context fixes part of this loss; a separate stop-rule test shows a clear benefit from
  combining instruction removal with more context. Conversely, increasing reflection
  output from 4K to 16K sharply reduces rejected updates without consistently improving
  diagnosis. Completing more updates does not guarantee better skills. [Context × skill
  test](context-factorial.md) · [Stop rule and
  context](#a-stop-rule-and-context-headroom-have-different-effects) ·
  [Reflection-output study](reflection-output-budget.md).
  A later frozen-library test identifies two misleading tool-use documents:
  deleting both improves **57.750%→77.750%**, while unfinished sessions fall
  **172/800→11/800**. Neither single deletion repairs execution to the same extent.
  [Four-condition intervention](#two-tool-use-rules-can-jointly-disrupt-execution).

The controlled edits test specific explanations while holding the rest of each library
fixed. They do not explain every historical rise or fall, and the patients were
evaluated previously. [Separate-patient evaluation](new-patient-confirmation.md) and the
[subsequent 32K comparison](uniform-32k-results.md) also show that feedback rankings
depend on the setting; neither GT nor the stronger updater wins universally.

## Learning curves across feedback and update models

The original GT-versus-correctness-only comparison sits within a broader set
of experiments. **The diagnosis model stays the same in every panel; the
feedback and the model writing skills change.** Model weights stay fixed.

![GT and correctness-only across two skill-update models and two independent learning runs, with a shared 70–95 percent scale.](../figures/feedback-updaters-focused.png)

**How to read the overview.** Top row: Qwen3-30B-A3B-Instruct-2507-FP8 updates
its own skills. Bottom row: Qwen3.8-27B-FP8 updates skills for that same diagnosis
agent. Left and right columns are independent learning runs. **Teal = GT;
orange = correctness-only.** The dashed horizontal line is the empty-skill
baseline with no learning. The shared **70–95% vertical scale** makes the
differences between these two feedback conditions visible.

Each point averages inference seeds 0 and 1 on the original 400 patients;
unfinished answers count as incorrect. All panels use 16K
diagnosis context and 64K reflection context. Lines connect measured points,
not confidence intervals. Stronger-updater GT run 1 has no 50/150 measurements.
Deployment differences and
GT's additional evaluator metadata are documented in the linked reports.
[SVG](../figures/feedback-updaters-focused.svg) ·
[Plotted values and provenance](../figures/feedback-updaters-focused.json) ·
[Plot code](../scripts/evaluation/plot_feedback_updaters.py).

<details>
<summary>Full-range comparison including learning without scores or gold diagnoses</summary>

![All three feedback conditions on a shared 0–100 percent scale.](../figures/feedback-updaters-original400.png)

This original overview retains all three conditions on a **0–100% scale**.
Gray means learning from the case history, actions, test results and answer,
without receiving a score or gold diagnosis; it is not the no-learning baseline.
Qwen3.8-27B-FP8's gray curve in learning run 2 uses identical skills at 100 and
150 cases; those scores come from separate evaluations, not a skill edit.
[SVG](../figures/feedback-updaters-original400.svg) ·
[All plotted values and provenance](../figures/feedback-updaters-original400.json).

</details>

Three patterns deserve attention:

- **Learning without scores or gold diagnoses behaves very differently across
  updaters.** At 250 cases, self-update scores **14.000% and 35.375%**, versus
  **84.500% and 85.375%** with Qwen3.8 updates. Deleting one learned stop rule
  substantially improves a self-update library, but does not explain the entire
  model difference. [Stop-rule test](trajectory-stop-rule-results.md) ·
  [Both updater results](stronger-trajectory-only-results.md#what-this-adds).

- **The GT advantage in self-update does not extend unchanged to the stronger
  updater.** At 250 cases on these patients, GT leads in both self-update runs,
  while correctness-only is numerically higher in both stronger-updater runs.
  That latter ranking reverses on the separate patient set. Also, the low
  stronger-updater GT score at 100 cases in run 2 includes **109/800 unfinished
  attempts**; it is not purely evidence of worse clinical guidance.
  [Separate-patient comparison](new-patient-confirmation.md) ·
  [Failure counts and context test](qwen38-diagnosis-context.md).

- **Stronger updates can still produce a decline and recovery.** Without scores or gold diagnoses,
  the first stronger-updater run goes **84.375%→77.750%→84.500%** at 50→150→250
  cases. A restrictive cholecystitis rule is traced and tested at 150 cases;
  the full decline and later recovery are not yet explained.
  [Rule, update reason and deletion evidence](#stronger-updater-a-restrictive-document-shifts-the-diagnosis).

The skill examples below show what the two updaters actually write. The
[original GT-versus-correctness-only plots](#the-two-self-update-learning-runs)
then show the smaller differences near baseline on a closer scale, followed
by the detailed case and intervention evidence.

### Without evaluator feedback, the update model matters

![Without correctness or gold diagnoses, self-updated libraries deteriorate severely while stronger-updater libraries finish near or above the empty-skill baseline in both learning runs.](../figures/updater-without-feedback.png)

**The diagnosis model stays fixed; the model writing skills changes.** Both
conditions learn from their own case trajectories without seeing correctness
or gold diagnoses. At 250 cases, self-update scores **14.000% / 35.375%**;
Qwen3.8-27B-FP8 updates score **84.500% / 85.375%** in learning runs 1 / 2.
The separate figure uses a full 0–100% scale so the severe decline remains visible
without compressing the GT-versus-correctness-only comparison above.

This contrast concerns learning without evaluator feedback; it does not show
that the stronger updater wins under every feedback condition. The
[same-patient GT examples](#second-example-the-same-training-patient-the-same-gt-feedback-condition)
below show different lessons extracted from one patient, but come from a
**different feedback condition** and do not explain this performance gap.
Better formatting alone is not an established cause.
[Complete results and limits](stronger-trajectory-only-results.md) ·
[SVG](../figures/updater-without-feedback.svg) ·
[Plotted values](../figures/updater-without-feedback.json) ·
[Plot code](../scripts/evaluation/plot_updater_without_feedback.py).

### Reading the case and skill evidence

| Term | Meaning in this report |
| --- | --- |
| Learning run / inference seed | A learning run starts from empty skills. Inference seeds control sampling when evaluating an already saved library. Two inference seeds mean 800 attempts on the same 400 patients, not 800 different patients. |
| Version / checkpoint | `vN` numbers accepted library changes within one learning run; it is not a case number or a quality rank. A 150-case checkpoint contains the library retained after 150 training cases, possibly created earlier. |
| Training case / holdout position | Training cases are where skills can change; holdout positions identify separate evaluation patients. For example, training case 14 is stored at `steps/0013`. |
| Fresh intact control | Re-evaluate the unchanged library alongside an edited copy. Sampling and execution differences can change its score; edit effects use this fresh control, not an older curve score. |

A trace shows what a model read and answered; reading a skill does not prove it
followed every instruction. Controlled edits provide stronger evidence about
a particular document or passage. “Correct” always means accepted by the fixed
primary-diagnosis scorer; treatment quality is not scored. Overall accuracy
counts correct answers across all four diseases; disease-specific accuracy
counts only patients with that disease. A higher pancreatitis score can therefore
coexist with a lower overall score if other diagnoses suffer. Reported changes
are percentage points; a paired interval spanning zero leaves the direction of
the overall effect uncertain.

## Stronger-updater example: a clearer tool-use guide

The two original skills below address failed clinical-tool requests.
**Qwen3.8-27B-FP8 separates naming, retries and stopping into clear sections;
Qwen3-30B-A3B-Instruct-2507-FP8 repeats its fallback rule in a paragraph.**
Both limit retries, but the former asks for a plausible alternative while the
latter requires the first suggestion. These are examples of instruction design;
their different feedback and training checkpoints prevent an isolated comparison
of updater ability.

### Qwen3.8-27B-FP8: complete original skill

> **Name:** `clinical-tool-usage`
>
> **Description:** Load when calling any clinical tool (physical exam, labs, imaging)
> to use correct naming and avoid wasted retries on unavailable tests.
>
> **Clinical Tool Naming**
>
> All clinical tools use the prefix `mcp__clinical__`. Always call them with the full name:
>
> - `mcp__clinical__physical_examination`
> - `mcp__clinical__laboratory_tests`
> - `mcp__clinical__imaging`
>
> Do not call them without the prefix (e.g., `physical_examination` will error).
>
> **Lab Test Name Fallback Strategy**
>
> When a requested lab test returns "Not available or name not recognized":
>
> 1. Check the returned `catalog_suggestions` for a plausible alternative name.
> 2. Try at most one alternative from the suggestions.
> 3. If that also fails, stop retrying that test and proceed to the next diagnostic step (e.g., imaging). Do not loop through multiple suggestions.
>
> This avoids wasting steps on tests that may simply not be available in the current environment.
>
> **General Efficiency**
>
> - Batch related lab tests in a single `mcp__clinical__laboratory_tests` call (e.g., `["CBC", "CMP", "Lipase"]`).
> - If the clinical picture strongly suggests a specific diagnosis and imaging is available, do not delay imaging to exhaust unavailable lab tests.
> - CRP may not be available; rely on WBC count and clinical findings when it cannot be obtained.

[Exact original file](skill-history/qwen38-v1-clinical-tool-usage.md) ·
[Identical file in evaluated v23](skills/qwen38-editor/v23/skills/clinical-tool-usage/SKILL.md).
Created at training case 1; unchanged through the 100-case checkpoint.
Quoted blocks contain original skill text; headings and spacing are adjusted for display.


### Qwen3-30B-A3B-Instruct-2507-FP8: complete original comparison skill

> **Name:** `lab-test-name-correction`
>
> **Source:** Learning run 2, correctness-only, 50-case library v20.
> [Exact file](skills/self-update-correctness-only-r02/v20/skills/lab-test-name-correction/SKILL.md).
>
> When a laboratory test request fails with 'Not available or name not recognized,' examine the 'catalog_suggestions' field in the response. Use the first exact suggested name from the list to resubmit the test request immediately. Do not make additional failed attempts with variations unless explicitly required. If the first suggested name has already been tried once and failed, do not re-submit it. Instead, proceed to the next diagnostic step (e.g., imaging) without further lab attempts. This ensures efficient and reliable test processing while avoiding redundant tool calls. Use the exact string from the first suggestion without modification or rephrasing, even if the name appears redundant or partially matching. This rule applies to all lab test requests, including CRP, LFTs, and others. Never retry the test with a different variant after the first suggestion has been tried once. If the first suggestion fails, do not attempt any other variant—proceed immediately to the next diagnostic step.

The companion
[`lab-test-name-correction-improvement`](skills/self-update-correctness-only-r02/v20/skills/lab-test-name-correction-improvement/SKILL.md)
has the same instruction body, so this library stores the rule twice.

**The structural difference also appears beyond this example.** At 100 training
cases, comparing libraries that all received **GT feedback**:

| Skill updater and library | Skills | With Markdown headings | With numbered lists |
| --- | ---: | ---: | ---: |
| [Qwen3.8-27B-FP8, v23](skills/qwen38-editor/v23) | 7 | 7 | 6 |
| [Qwen3-30B-A3B-Instruct-2507-FP8, learning run 1, v35](skills/self-update-gold/v35) | 12 | 0 | 0 |
| [Qwen3-30B-A3B-Instruct-2507-FP8, learning run 2, v21](skills/self-update-gold-r02/v21) | 11 | 0 | 0 |

For example, Qwen3.8's
[`post-surgical-abdominal-pain`](skills/qwen38-editor/v23/skills/post-surgical-abdominal-pain/SKILL.md)
organizes its guidance into three decision steps and a common-error example;
[`rlq-pain-differential`](skills/qwen38-editor/v23/skills/rlq-pain-differential/SKILL.md)
separates imaging findings, unavailable-imaging cases and a differential table.
These are observable organization differences, not scores of clinical quality
or evidence that formatting caused the accuracy difference.

Clear writing does not establish that every generated rule is sound. The same
Qwen3.8 v23 [lipase document](skills/qwen38-editor/v23/skills/elevated-lipase-abdominal-pain/SKILL.md)
makes elevated lipase mandatory despite listing a “2 of 3” diagnostic rule.

## Second example: the same training patient, the same GT feedback condition

**Selection rule:** compare skills first published after **training case 14
(position 0013)** in both GT runs. We verified that this is the same patient
and gold diagnosis, both diagnosis attempts completed and were scored incorrect,
and both resulting skills remain unchanged in the 100-case libraries.
The pair was selected for its shared training origin, not for holdout performance.
[Verified provenance and full update reasons](matched-skill-example.json).

The two updaters draw different lessons. Qwen3.8-27B-FP8 writes a three-step
guide to reassess prior surgical complications using current evidence.
Qwen3-30B-A3B-Instruct-2507-FP8 writes a shorter instruction to check pancreatic
enzymes after gastrectomy, even when another diagnosis has been made.
**The first is more structured and general; the second is more concise and
focused.** This example does not make length or formatting a measure of quality.

### Qwen3.8-27B-FP8: post-surgical abdominal pain

**Skill:** [post-surgical-abdominal-pain](skills/qwen38-editor/v23/skills/post-surgical-abdominal-pain/SKILL.md) · Created at case 14, v4; unchanged at 100 cases.

> **Post-Surgical Abdominal Pain: Avoiding History Anchoring**
>
> When a patient with prior abdominal surgery presents with new abdominal pain, do not anchor on the historical surgical complication as the current diagnosis. Current objective data must drive the diagnosis.
>
> **Key Decision Steps**
>
> 1. **Check whether current imaging EXCLUDES the historical condition.**
>    - No free air + no extraluminal contrast on CT → effectively excludes anastomotic or stump leak.
>    - No free fluid + no new collection → argues against active leak or abscess.
>    If imaging explicitly excludes the prior complication, do not diagnose it regardless of how prominent it is in the history.
>
> 2. **Let markedly abnormal labs redirect the differential.**
>    - Lipase >3× upper limit of normal with typical epigastric pain meets criteria for acute pancreatitis (Atlanta criteria require 2 of 3: characteristic pain, lipase >3× ULN, imaging). CT can be normal or near-normal early in the course.
>    - A pancreas described as "unremarkable" on CT does NOT exclude early or mild pancreatitis; enzyme elevation plus typical pain is sufficient for diagnosis.
>
> 3. **Integrate all current data before concluding.**
>    - A soft abdomen without peritonitis argues against an active leak or perforation.
>    - Normal WBC argues against an active surgical-site infection or abscess.
>    - Match the diagnosis to the strongest objective evidence, not the most prominent historical detail.
>
> **Common Error**
>
> Anchoring on a dramatic historical complication (e.g., prior duodenal stump leak) and diagnosing it again despite current imaging excluding it and current labs pointing to a different diagnosis. The diagnosis must follow current objective evidence, not the most memorable item in the history.

### Qwen3-30B-A3B-Instruct-2507-FP8: pancreatitis after gastrectomy

**Skill:** [rule-out-pancreatitis-post-gastrectomy](skills/self-update-gold/v35/skills/rule-out-pancreatitis-post-gastrectomy/SKILL.md) · Created at case 14, v5; unchanged at 100 cases.

> In a patient with a history of gastrectomy presenting with epigastric pain, order serum lipase and amylase tests to evaluate for pancreatitis, even if another diagnosis (e.g., duodenal diverticulitis) is identified. Review CT imaging for signs of acute pancreatitis: pancreatic enlargement, heterogeneous enhancement, peripancreatic fluid, or ductal dilation. Perform this evaluation as a parallel step after initial diagnosis to avoid missing a coexisting or alternative diagnosis. A prior history of pancreatic disease or obstruction increases risk and justifies this step. Use this skill when epigastric pain is present post-gastrectomy and no definitive lab or imaging evidence for pancreatitis exists.

**What is matched—and what is not:** patient, GT feedback condition, training
position and the 100-case review point match. Earlier libraries, thinking settings, requested
observations and diagnosis trajectories differ, so the reflection inputs are
not identical. The contrast supports a difference in how the lesson is
formulated; neither skill has an isolated holdout-effect estimate. Both contain
strong clinical assertions that this text comparison does not validate.

## The two self-update learning runs

The two pairs above show what skills look like. The following curves ask
whether changing these instructions improves diagnosis on unseen patients.
**Both curves in each panel use Qwen3-30B-A3B-Instruct-2507-FP8 for diagnosis
and skill updates; the Qwen3.8 example is a separate experiment.**

![GT and correctness-only feedback compared within each independent learning run.](../figures/feedback-repetitions.png)

**Figure 1.** Teal = feedback with the gold diagnosis (GT); orange =
correct/incorrect feedback without the gold diagnosis. Both include the case
trajectory during reflection. Each panel starts both
conditions from empty skills on the same ordered training patients. Points are
means of inference seeds 0 and 1 on the same 400 holdouts. Model weights remain
fixed: Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses and edits skills, with 16K diagnosis context and 64K reflection
context. Only the skill library carries between cases. Full settings are in the
[main comparison](../README.md#feedback-comparison).

Below, “correct answers across both seeds” counts 800 diagnosis attempts on
400 patients. Unfinished attempts count as incorrect. Quoted justifications are
**what the agent wrote when updating skills**, not verified clinical reasoning.
The selected proposals, archive hashes and actual published edits are preserved
in [reflection-reasons.json](reflection-reasons.json).

## The library fills up; subsequent learning mostly changes existing content

![Skill count, text size and published versions across both learning runs.](../figures/skill-mechanisms/growth.png)

**Figure 2 — Library evolution.** Teal = GT; orange = correctness-only. **Solid = learning
run 1; dashed = learning run 2.** Left: active skill count, capped at 12.
Middle: total skill-file bytes, not tokens or prompt length. Right: cumulative
published library versions, including additions, edits and removals; unchanged
decisions do not increment the version.

The correctness-only libraries first reach 12 skills at cases **45 and 49**;
GT reaches that limit at **55 and 124**. At case 250, correctness-only has
published **85 and 91** versions, versus GT's **67 and 47**. More revisions have
not produced higher final accuracy. The count ceiling hides substantial
replacement: learning run 1's correctness-only library stays at 12 skills at
both 150 and 250, but **seven files are removed and seven added** between them.
This is why the content changes below matter more than the number of files.
[Source metrics](skill-mechanisms-data.json) · [Exact file changes](checkpoint-changes.json).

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

**A single-inference-seed intervention supports this candidate:** a fresh intact
150-case library scores **91.25%**; deleting only the lipase-priority document scores
**86.75%**. Pancreatitis correct answers fall **83/95→60/95**, while both runs
have one unfinished case. This supports a useful contribution from that document,
though it does not assign the entire historical gain to one of the three edits.

### Correctness-only, 100→150: the pancreatitis rule becomes restrictive

Accuracy falls **86.375%→81.500%**. Pancreatitis correct answers fall **172→133**;
other diseases contribute zero net change. Of the earlier correct attempts,
**76 become completed wrong answers and only two become unfinished**. This is
primarily a diagnostic regression. Cumulative input also falls from 38,457 to 30,329 tokens per attempt;
that is total usage, not the length of an individual context.

At training case **130 (v42→v43)**, after an incorrect pancreatitis answer, the agent writes:

> “The skill should be revised to emphasize that lipase elevation must be confirmed, and the absence of such elevation precludes the diagnosis regardless of symptoms.”

The [resulting rule](skills/self-update-correctness-only/v48/skills/diagnose-pancreatitis/SKILL.md)
says to diagnose pancreatitis **only** with elevated lipase and compatible
symptoms, and not to use imaging as a replacement for laboratory confirmation.
A [new lab-request skill](skills/self-update-correctness-only/v48/skills/request-lab-for-pancreatitis/SKILL.md)
reinforces this requirement. The feedback establishes that the submitted answer
was wrong; the agent supplies its own explanation and turns it into a mandatory
diagnostic requirement.

**A subsequent frozen-library intervention recovers pancreatitis, with a tradeoff.**
The new intact control scores **80.500%**. Replacing only the diagnostic document
with its exact v35 predecessor scores **83.375%**; deleting only the new
lab-request document scores **81.500%**; doing both scores **84.125%**.
The combined gain is **3.625 points [paired 95% interval: 0.625, 6.750]**.

| Across both seeds | Intact v48 | Earlier diagnostic document only | Delete lab-request document only | Both edits |
| --- | ---: | ---: | ---: | ---: |
| Correct pancreatitis answers / 190 | 131 | 174 | 120 | 179 |
| Correct cholecystitis answers / 162 | 100 | 75 | 113 | 76 |
| Cholecystitis answered as pancreatitis / 162 | 7 | 62 | 3 | 60 |
| Unfinished sessions / 800 | 3 | 3 | 2 | 0 |

The earlier document does more than soften wording: it prioritizes **biliary
pancreatitis** and explicitly rejects cholecystitis without specified imaging
signs. Both versions still require elevated lipase. Restoring it shifts decisions
toward pancreatitis, rescuing that class while creating more pancreatitis answers
on cholecystitis patients. **Mandatory lab requesting is not independently shown
harmful**: its deletion alone loses 11 pancreatitis answers. This tests whole
documents, not the contribution of one sentence or every historical edit.
[All seven conditions, per-seed results, exact files and intervals](clinical-rule-interventions.md).

### A full library trades away an appendix rule

**After another 100 training cases, the agent answers fewer holdout questions correctly.**
In correctness-only Learning run 1, the 150-case library (v48) gets **652/800**
answers right; the 250-case library (v85) gets **633/800** right. Accuracy falls
from **81.500% to 79.125%**.

![Accuracy falls because 48 fewer correct appendicitis answers outweigh 29 additional correct answers on other diseases.](../figures/appendix-regression.png)

**Where the loss comes from.** Appendicitis has **48 fewer correct answers**.
The other three diseases together have **29 more**. They partly compensate,
but leave **19 fewer correct answers overall: −48 + 29 = −19**.
These are net changes on the same 400 patients evaluated with two seeds,
not 800 different patients or 48 individual correct-to-wrong transitions.
[SVG](../figures/appendix-regression.svg) ·
[Plotted counts](../figures/appendix-regression.json) ·
[Plot code](../scripts/evaluation/plot_appendix_regression.py).

This is mainly a change in diagnosis, rather than completion: among previously
correct attempts, 76 become completed wrong answers and four become unfinished.
The chart locates the decline; the restoration test below asks whether one
discarded skill can recover some of it.

At **training case 154 (v48→v49)**, the agent needs space for a new distinction
between perforation with peritonitis and perforation with abscess. It deletes
`interpret-negative-appendix-ct`, explaining:

> “Its retention does not provide unique value beyond what is already available.”

The accepted proposal replaces that document with
`differentiate-perforation-abscess`. The new lesson concerns a different
decision; the agent's redundancy judgment discards the appendix-specific cue.
The replacement document is revised again at cases **193 (v58)** and **212 (v66)**,
then remains unchanged through the final v85 library.
[Original and revised texts, with creation-case hashes](appendix-capacity-history.json).

| Before / change / after | Inspectable evidence |
| --- | --- |
| **Before: v48, 12 skills** | The [appendix document](skills/self-update-correctness-only/v48/skills/interpret-negative-appendix-ct/SKILL.md) says: “Do not apply exclusion-based logic in such cases.” It directs the agent to prioritize positive appendix CT findings. |
| **Change: case 154, v48→v49** | [Accepted proposal and justification](reflection-reasons.json): delete the appendix document; add the perforation-versus-abscess distinction. |
| **Later: holdout position 170** | Both **100-case v35** seeds correctly answer appendicitis; both **250-case v85** seeds answer diverticulitis. The seed-0 traces receive the **same CT: a 12-mm appendix with surrounding stranding and no organized collection**. |
| **Different guidance read** | Earlier: [appendix rule](skills/self-update-correctness-only/v35/skills/interpret-negative-appendix-ct/SKILL.md). Later: [sigmoid-diverticulitis rule](skills/self-update-correctness-only/v85/skills/avoid-epiploic-sigmoid/SKILL.md), followed by “sigmoid diverticulitis with abscess,” unsupported by those CT findings. [Trace excerpts](skill-mechanisms-examples.json). |

> [!IMPORTANT]
> **Restoring discarded guidance improves accuracy on both patient cohorts.**
> Original patients: **79.500% → 85.500%**. Separate patients: **75.500% → 80.750%**.
> Both use fresh two-seed controls; both paired gain intervals exclude zero.
> The test adds back the exact appendix document, creating a 13-skill frozen library.
> It supports that document's value, not an explanation of the entire historical decline.

**The restoration test now supports a useful contribution from this document.**
With fresh two-seed controls, adding the exact v48 appendix document to the
250-case library improves **79.500%→85.500%**, a **6.000-point gain [paired 95%
interval: 3.250, 8.750]**. Correct appendicitis answers rise **299→336**;
appendicitis patients answered as diverticulitis fall **33→6**. Unfinished
sessions increase **5→7**, so fewer failures do not explain the improvement.

The reverse test at 150 cases—delete the document—scores **80.500%→78.625%**
and loses 21 appendicitis answers, but its overall interval includes zero.
Restoration at 250 supplies the stronger evidence. It uses **13 frozen skills**
so that no other document must be removed; learning itself remains capped at 12.
This does not test whether a larger learning capacity would prevent regressions.

The traced patient above compares **100 versus 250**, while the historical
class-level loss compares **150 versus 250**. Seven removals, seven additions
and two edits occur in the latter interval. The intervention supports the
restored document's value in the later library, not attribution of the entire
historical decline to its deletion. [Exact libraries and complete results](clinical-rule-interventions.md).

**The gain also transfers to the separate 400-patient cohort:** fresh controls
score **75.500%→80.750%** after the same restoration (**+5.250 points; paired
95% interval 2.500, 8.000**). Appendicitis contributes **41 of 42** additional
correct answers; unfinished attempts increase 8→9. This cohort was already used
for whole-library evaluation, and this follow-up was selected after the original
restoration result. It supports the edit on another patient cohort, not a
never-used-test-set claim. [Transfer protocol and full results](appendix-transfer.md).

The old document is not uniformly sound: it also overstates when perforation
is confirmed. Its observed use in a correct primary diagnosis does not validate
every instruction it contains.

### Restoring the guidance without adding a skill slot

**The benefit does not require a 13th skill in this test.** A follow-up restores
the exact appendix guide and removes the final perforation/abscess guide that
originally displaced it. All other skill bytes remain unchanged. This keeps
12 skills and is slightly smaller than the original library.

![Fresh controls compare adding the appendix guide as a 13th skill with replacing another guide while retaining 12.](../figures/appendix-capacity.png)

With fresh two-seed controls, the 12-skill replacement improves **81.125%→85.625%**
on the original patients (**+4.500 points; paired 95% interval 1.750–7.250**) and
**75.375%→80.375%** on the separate patients (**+5.000; 2.500–7.625**).
Both cohorts use 16K diagnosis context; all 12 evaluations passed audits.
Adding a 13th skill scores 85.875% and 79.875%, respectively. The differences
between the two restoration methods remain uncertain; this is not evidence of
equivalence.

The replacement gains **46 and 48 correct appendicitis answers** across two
seeds on the respective cohorts, while the other diseases lose ten and eight
net. Unfinished attempts change 7→8 and 9→3, so completion recovery alone cannot
explain the gains. This supports retaining useful content within the existing
capacity, with a tradeoff between diseases. It does not reverse the full case-154
update, establish a general retention policy, or explain the whole historical
decline. [Exact libraries, all comparisons, failures and cost](appendix-capacity-results.md)
· [SVG](../figures/appendix-capacity.svg).

## 2. Second learning run: early diagnostic bias, recovery, then execution losses

### At 50 cases: an early diagnostic preference survives attempted repair

The correctness-only library is already **5.250 points below baseline at 50
cases (75.500% versus 80.750%)**. This is not mainly unfinished execution:
even fixing all eight unfinished attempts would reach only 76.500%.

![Disease-specific losses at the three below-baseline checkpoints.](../figures/skill-mechanisms/below-baseline.png)

**Figure 3 — Below-baseline comparison.** Each bar is the net change in correct answers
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
also says to avoid unrelated rules. The diagnostic template is applied outside
its conditions despite those warnings.

**The deletion test removes that specific behavior, but does not rescue the
whole library.** In fresh evaluations, epiploic-appendagitis answers fall
**22→0**, and the previously selected patient at position 16 becomes correct
in **both seeds**. However, mean accuracy changes **72.250%→74.750%** with a
paired 95% interval for the gain of **−0.750 to +5.750 points**; both conditions
have 15 unfinished sessions. The intact document was successfully loaded in
434/800 sessions.

The net gain comes mainly from cholecystitis (**+22 correct answers**), while
pancreatitis falls **77→73**. Eliminating one wrong diagnostic preference can
fix a concrete patient without improving that disease overall. The new intact
score also differs from the historical 75.500%; the fresh control is used for
the intervention, and the original curve is not overwritten. **This does not
establish the document as the explanation for the whole 50-case deficit.**
[Exact deletion, full results and the audited patient comparison](early-imaging-intervention.md).

### At 100 cases: inferred labels and competing diagnostic templates

At 100 cases, **v40 scores 78.000%**. Relative to empty skills it gains seven
appendicitis and 19 cholecystitis answers, but loses 21 diverticulitis and 27
pancreatitis answers. Thus the partial overall recovery still hides new losses.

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

**Better pancreatitis accuracy comes with more errors on other diseases.**
The following results are from **learning run 2, correctness-only**; links open
the exact evaluated libraries.

| Training cases | Pancreatitis accuracy (correct / actual cases) | Other diseases misdiagnosed as pancreatitis (count) | Overall accuracy across all four diseases |
| ---: | ---: | ---: | ---: |
| 50 | 87/190 = 45.79% | 1 | [75.500%](skills/self-update-correctness-only-r02/v20) |
| 100 | 79/190 = 41.58% | 8 | [78.000%](skills/self-update-correctness-only-r02/v40) |
| 150 | 175/190 = 92.11% | 54 | [88.250%](skills/self-update-correctness-only-r02/v55) |
| 250 | 131/190 = 68.95% | 8 | [84.125%](skills/self-update-correctness-only-r02/v91) |

*Counts combine two inference seeds on the same 400 patients: 800 attempts,
including 190 on actual pancreatitis patients and 610 on other diseases.
Unfinished attempts remain incorrect in the accuracy denominators.*

**100→150: pancreatitis gains 96 correct answers, while misdiagnoses of other
diseases as pancreatitis increase by 46.** Overall correct answers still rise
by 82 (78.000%→88.250%), so gains exceed losses. The other three diseases lose
**14 correct answers net**, not 46: some of their other errors are corrected
at the same time. The improvement is therefore not shared across all diseases.

At 250, misdiagnoses as pancreatitis fall back to eight, but correct pancreatitis
answers also fall to 131 and overall accuracy drops to 84.125%. The changing
skills alter which diagnosis the agent favors; a more restrictive rule can
reduce one kind of error while increasing another.
[Source counts](skill-mechanisms-data.json).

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

The [execution plots](#supporting-figures) show how reading, repeated reading
and model turns change across all checkpoints.

In a traced unfinished case, the agent repeatedly calls nonexistent tools,
reads skills to recover, and requests imaging again after using the available
report. It makes 16 skill reads and stops without a diagnosis. Across 37
`max-tokens` terminations at this checkpoint, the last call has 12,065–13,487
input tokens and a median of one output token. The adapter's 4,096-token safety
reserve can exhaust output allowance before the nominal 16K context is full
([runtime evidence](skill-mechanisms-runtime.json)).

**The initial single-seed deletion experiment:** removing the three procedural
skills reduces unfinished cases **10→0** and input by **40.2%**, but accuracy
changes **88.000%→87.750%** against a fresh intact control. Nine failed answers
are rescued and four completed errors corrected, but 14 correct answers become
wrong. Fixing execution does not necessarily preserve diagnostic choices.

The fresh intact control itself improves over the original seed-0 score,
82.500%→88.000%, despite matching recorded model, prompt and skill settings.
Scheduling and agent-visible paths may contribute. Therefore, use the fresh
control for the deletion contrast; do not present deletion as a gain over 82.500%.
Removing only the skill-use protocol also fails to improve accuracy (86.000%).

![Fresh-control deletion experiments: accuracy, unfinished cases and input cost.](../figures/skill-mechanisms/probes.png)

**Figure 4 — Initial single-seed deletion experiments.** Removing the GT lipase rule hurts accuracy; removing
procedural rules reduces cost without improving accuracy in this initial probe. These are separate
questions from whether an entire later library performs worse.

**The completed three-seed follow-up separates context from deletion.** With the
intact v91 library, 16K→32K raises mean accuracy **84.917%→88.083%** and reduces
unfinished sessions **39→11**. Deletion at 16K raises accuracy to **87.167%**,
reduces unfinished sessions to one, and cuts cumulative input by **40.1%**.
At 32K, deletion instead changes accuracy **88.083%→87.333%** with mixed effects
across seeds, even though no unfinished sessions remain. The 4,096-token output
cap stays fixed. Thus, procedural demands can contribute to execution losses;
removing them is not a universally better diagnostic policy. See the
[complete four-condition table, failure counts and paired changes](context-factorial.md).

### GT also regresses when a competing diagnostic rule gains priority

The GT curve declines **89.625%→87.000%** at 150→250, with no unfinished attempts
at either checkpoint. At training case **211 (v38→v39)**, the agent explicitly strengthens
an impacted-gallstone rule so that:

> “neck obstruction overrides pancreatitis diagnoses, even with elevated LFTs.”

The [v38 description](skill-history/gt-learning2-v38-impacted-stone.md) already
prioritizes cholecystitis in neck obstruction. The [v39 edit](skill-history/gt-learning2-v39-impacted-stone.md)
reinforces that priority in the description and adds an explicit override at the
end of the body; the document then remains byte-identical through final v47.
[Version and case provenance](gt-priority-history.json).

In holdout position 21, both seeds change from correct gallstone pancreatitis
to incorrect cholecystitis. The later agent reads the
[impacted-stone rule](skills/self-update-gold-r02/v47/skills/diagnose-cholecystitis-with-impacted-stone/SKILL.md),
but the returned ultrasound does not describe an impacted neck stone. This is
consistent with applying the priority instruction outside its stated condition.

**The completed test supports an effect of the explicit priority passages.**
All 12 fresh evaluations passed audits and all 4,800 attempts finished:

| Two-seed mean | Intact v47 | Remove two priority passages | Remove whole document |
| --- | ---: | ---: | ---: |
| Original 400 / 16K | 88.000% | 90.125% | 89.250% |
| Separate 400 / 32K | 85.125% | 86.125% | 85.375% |

On the original patients, selective removal gains **2.125 points [95% paired
interval: 0.250, 4.125]**: 22 more pancreatitis answers offset five lost
cholecystitis answers. No unfinished sessions are rescued. Removing the whole
document shifts further toward pancreatitis but loses more cholecystitis
answers. The separate-cohort selective gain is **1.000 point [−1.000, 3.000]**,
so transfer of the overall benefit remains uncertain.

This edit removes priority wording from the description and body; other claims
and safeguards remain. It also shortens the text and reduces document reads.
It does not isolate the case-211 revision, explain the whole historical decline,
or establish that selective removal beats whole-document removal. The original
87.000% curve point remains unchanged; 88.000% is the fresh intact control.
[Exact passages, versions, all six comparisons and limits](gt-priority-results.md).

## Two tool-use rules can jointly disrupt execution

A separate correctness-only [publication-policy experiment](publication-policy-results.md)
produces a library that confuses reading skills with registering executable tools.
One document tells the agent to reload skills when a tool is unknown and never
proceed while it remains unregistered; another demands loading before every tool
call, regardless of earlier loading. The latter was created and revised after
correct diagnoses: successful answers do not validate explanations of tool behavior.

![Two-document deletion improves diagnosis and completion](../figures/tool-interface-probe.png)

Using fresh controls, deleting both improves **57.750%→77.750%** and reduces
unfinished sessions **172/800→11/800**. The accuracy gain exceeds the sum of the
single-deletion gains by **11.000 points** (paired 95% interval **6.375–15.500**).
The two rules jointly contribute to the problem under fixed diagnosis budgets.
This is not a complete repair: unknown-tool errors fall **1,704→746**, and
pancreatitis correct answers remain **72/190** across both seeds. Removing only
the loading rule actually increases repeated skill reads, so the result is more
complex than simply doing less loading.

All eight evaluations passed audits. The same 400 previously evaluated patients
are used twice per condition; deletion also reduces text and skill count. See
the [exact documents, paired outcomes and reproduction commands](tool-interface-factorial-results.md).
These results are separate from the original two self-update learning curves.

## A stop rule and context headroom have different effects

Qwen3.8-27B-FP8's second correctness-only learning run adds this instruction
at **case 85 (v26→v27)**, retained in the [100-case v31 library](skills/qwen38-editor-correctness-only-run2/v31/skills/abdominal-pain-workup/SKILL.md):

> If a tool call returns "unknown tool" or a similar availability error, the tool does not exist in this environment—do not retry it.

But `laboratory_tests` is merely the wrong name for the available
`mcp__clinical__laboratory_tests` tool. A controlled test removes only that
sentence, keeping every other skill byte unchanged:

| Diagnosis context | Intact accuracy | Delete-sentence accuracy | Recognized lab results, intact → deletion | Unfinished, intact → deletion |
| --- | ---: | ---: | ---: | ---: |
| 16K | 82.500% | 83.375% | 424 → 793 | 11 → 36 |
| 32K | 82.375% | **87.000%** | 435 → 790 | 0 → 1 |

Each accuracy is a two-seed mean on the same original 400 holdouts; counts are
out of 800 sessions. At 32K, deletion gains **4.625 points [95% paired interval:
1.875, 7.500]**. Pancreatitis supplies 27 of the 37 additional correct answers.
Of the deletion version's 36 unfinished 16K sessions, 33 become correct at 32K.

The rule suppresses evidence gathering; more context alone does not repair that
behavior. Removing it restores evidence gathering, and more context lets the
agent complete the longer interaction. This supports a harmful contribution
from this specific instruction, not an explanation for every historical error.
The 32K extension was selected after the 16K result, and both use reused holdouts.
[Per-seed results, provenance, budgets and all paired contrasts](tool-recovery-protocol.md#results-context-and-deletion-together).

## Stronger updater: a restrictive document shifts the diagnosis

The stronger updater's trajectory-only first run falls **84.375%→77.750%**
from 50 to 150 cases. At **training case 54, v16→v17**, a benchmark-correct
answer—whose score the updater cannot see—triggers a hard imaging gate.
The [retained 150-case document](skills/qwen38-editor-trajectory-only-learning1/v35/skills/acute-cholecystitis-management/SKILL.md)
says negative inflammatory imaging is decisive against cholecystitis, regardless
of the clinical picture. [Creation and the traced error](stronger-trajectory-only-results.md#a-benchmark-correct-answer-triggers-a-restrictive-rule).

> [!IMPORTANT]
> **One skill can contain both useful and harmful instructions.**
> On the original patients: **78.250% intact → 84.250% after selective removal**;
> removing the whole document scores **80.500%**. All three use fresh two-seed controls.
> Selective removal improves cholecystitis answers while preserving pancreatitis answers.
> The overall gain on the separate patient cohort remains uncertain.

**Deleting the whole skill is too coarse a test.** The first [eight-run deletion
experiment](stronger-chole-results.md) gains 24 cholecystitis answers but loses
27 pancreatitis answers on the original cohort. It changes accuracy only
79.000%→79.750%, with an interval crossing zero. That motivates removing the
negative-ultrasound instruction bundle while keeping the other guidance.

The follow-up fixes [four deleted spans](stronger-chole-gate.diff), adds no new
medical advice, and preserves every other byte. Positive imaging guidance, the
wall-thickening exception with its pancreatitis redirect, diagnostic criteria,
CT fallback and management remain. All three conditions receive **fresh**
controls and two inference seeds on each cohort: **12 evaluations**, all audited.

![Three fresh conditions: intact, selective rule removal, and whole-document removal.](../figures/stronger-chole-gate.png)

**Selective deletion versus whole-document removal.** Counts sum both seeds on
400 patients per cohort; all unfinished attempts count as incorrect. The original
cohort uses 16K diagnosis context and the previously used separate cohort 32K.
The bars have no uncertainty intervals; use the paired intervals below and in
[the complete report](stronger-chole-gate-results.md).

On the original cohort, selective removal scores **84.250%**, versus **78.250%**
intact and **80.500%** after whole-document deletion. The paired gain against
intact is **+6.000 points [95% interval: +3.250, +8.750]**; against whole-document
removal it is **+3.750 [+0.875, +6.750]**. Cholecystitis correct answers rise
**108→146**, while pancreatitis rises **132→140**, rather than falling to **102**
when the entire document is removed.

This is not just completion recovery: **48 more answers are correct while
unfinished attempts fall by only four (16→12)**. Successful reads of the document
are almost unchanged (323→324). Cholecystitis answers containing biliary-colic
wording fall **42→4**. The edit changes diagnostic behavior without discarding
all of the document's useful content; it does not identify which retained sentence
supplies that value.

The separate cohort has the same numerical ordering: **79.250% intact,
81.875% selective removal, 80.250% whole-document removal**. Cholecystitis correct
answers rise **96→124** and pancreatitis **146→149** with selective removal,
but appendicitis and diverticulitis lose ten correct answers together. The overall
gain's interval **−0.125 to +5.375 points** crosses zero, so transfer remains
uncertain. Wording counts are descriptive mentions, not a new accuracy metric.

This is a post-hoc, shorter-document intervention on a selected library, with
other imaging requirements still present and both cohorts reused. It tests the
specified instruction bundle, not one sentence, an automatic repair policy, or
clinical validity. [Exact libraries, all six paired comparisons, cost and wording
counts](stronger-chole-gate-results.md).

## Scope and remaining limits

The appendix, pancreatitis and early-imaging interventions are complete, as is
the [appendix transfer follow-up](appendix-transfer.md) and the
[12-skill replacement test](appendix-capacity-results.md). They separate three
findings: restoring one discarded document helps across two patient cohorts;
changing the pancreatitis guidance shifts errors between diseases; removing an
early diagnostic preference fixes specific errors without establishing overall
library recovery.

Document deletion/restoration changes both instructions and context use. These
tests do not establish a universal skill-retention policy or validate the medical
content. Transfer of the appendix edit comes from one learned library; the
separate cohort was previously used for whole-library evaluation. The whole-library
confirmation remains distinct from interventions on individual documents.

The analysis uses all 12 adjacent checkpoint comparisons, five initial deletion/control
runs, the 12-evaluation context × procedural-skill grid, eight stop-instruction/context
evaluations, 14 clinical-rule interventions, four early-imaging evaluations, four
appendix-transfer evaluations, eight stronger-updater cholecystitis-document
evaluations, 12 selective-deletion evaluations, 12 GT priority-rule evaluations
and 12 appendix-capacity evaluations; quoted cases and justifications are selected examples. Two learning runs,
reused holdouts, differing evaluation batching and one seed per initial deletion condition
limit effect-size and generalization claims. The first run's 50/150 checkpoints
were retrospective. All quoted clinical statements are model-generated and can
be wrong, even when the diagnosis score improves.

## Supporting figures

<details>
<summary>Disease-level accuracy and skill-use costs across all checkpoints</summary>

![Changes in accuracy by disease across both learning runs.](../figures/skill-mechanisms/classes.png)

**Figure 5 — Disease-level results.** Class-specific accuracy, averaged over two seeds. Each seed has
178 appendicitis, 81 cholecystitis, 46 diverticulitis and 95 pancreatitis patients.
This explains why an overall curve can rise while another disease gets worse.

![Skill reading and execution cost across the learning curves.](../figures/skill-mechanisms/usage.png)

**Figure 6 — Skill use and execution.** **Teal = GT; orange = correctness-only. Solid/circles = learning
run 1; dashed/squares = learning run 2.** Each point summarizes 800 attempts
on the same 400 patients. “Per case” means per diagnosis attempt, including failures.

</details>

<details>
<summary>Evidence, definitions and reproduction</summary>

### A correct score does not validate the update's explanation

Improved accuracy does not make the reflection's reasoning sound. At training
case 124, it writes that **147 IU/L is “>8× ULN (ULN = 60 IU/L)”**. In fact,
147/60 = **2.45**. It then strengthens the priority instruction. The gold label
can steer the agent toward a benchmark diagnosis while its explanation contains
an arithmetic error. The rule is an experiment artifact, not a validated guideline.

### An additional diagnostic-template error at 100 cases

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

### Reading and execution metrics

- **Read at least one skill:** successfully receive a skill file's contents.
- **Read the same skill repeatedly:** receive the same file at least twice
  within one case; reading two different files once each does not count.
- **Skill-file reads:** count every successful read, including repeats.
- **Model turns:** model steps, each allowing multiple tool calls. **Total input
  tokens** sum all calls, not one prompt's length.
- **Invalid tool-name calls:** attempts containing an `UNKNOWN_TOOL` error,
  such as calling a skill filename as a clinical tool.

### Sources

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

A successful read requires returned file content; descriptions are also visible
before reading. Exposure does not establish faithful application. Unfinished
means status other than `completed`; all attempts remain in score denominators.
The four-panel overview includes Qwen3.8-updated libraries; Figures 1–6 focus
on the original self-update GT and correctness-only experiments.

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
