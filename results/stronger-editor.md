# Stronger skill-update model: results and protocol

[Back to the main results](../README.md#results)

**The fixed 100-case comparison is complete; the 1,000-case comparison remains
unfinished.** Does using Qwen3.8 instead of the MoE to update skills help the
same MoE diagnosis agent? This tests direct skill editing by the update model,
rather than the [critique-only feedback condition](../README.md#feedback-conditions). The self-update and stronger-model update experiments both
start with empty libraries and use 64K reflection context from case one.

The first fixed checkpoint, v23 (created after case 98 and retained at case 100),
was evaluated on all 400 holdouts with both engine seeds:

| Training cases | Library | Seed 0 | Seed 1 | Mean | Change vs reported empty baseline |
| --- | --- | --- | --- | --- | --- |
| 100 | v23 | 89.25% (357/400) | 91.25% (365/400) | 90.25% | +9.75 pp |

Both evaluations passed artifact audits; their expanded logs were subsequently
[rechecked against the exact original audit hashes](stronger-editor-original100-reference.json). Each had one failed or incomplete
session, counted as incorrect in the full 400-case denominator. Training produced
23 published updates, 68 validated no-change decisions, and 9 rejected reflections;
all nine stopped at the per-call 4,096-token output limit. Cumulative training-case
processing time was 10,189.619 seconds. Each holdout evaluation took approximately
21 minutes using three independent single-GPU MoE replicas, one case per replica.
These timings exclude model startup and artifact audits.

A subsequent local empty-library baseline used the same MoE revision, prompts,
case order, sampling settings, and solve budgets on those 400 holdouts:

| Library | Seed 0 | Seed 1 | Mean |
| --- | --- | --- | --- |
| Empty, local repeat | 82.00% (328/400) | 79.50% (318/400) | 80.75% |
| Fixed case-100 v23 | 89.25% (357/400) | 91.25% (365/400) | 90.25% |

The local difference is +9.50 percentage points. Both empty-library runs completed
all 400 sessions and passed artifact audits; compressed durable copies were also
checked against the audited case-file hashes. The repeat used one A100 replica,
whereas v23 used three, so request scheduling and random-number consumption were
not matched. It supplements the historical reference, not a matched editor-model
control. An earlier attempt failed during Harness initialization before model
requests; that attempt is retained separately. The complete repeat used node-local
runtime storage with completed cases archived to scratch.

The checkpoint was chosen from elapsed-time projections before evaluating it.
This is one learning trajectory, with two inference seeds on the same patients.
The 80.5% reference is the previously reported historical baseline; its original
artifacts were unavailable on this machine. The old self-editor run also used
16K reflection context for its first 100 cases, whereas this run used 64K from
case one. These results do not establish a controlled editor-model effect.
The 1,000-case comparison remains unfinished. The stronger-editor trajectory
was transferred after case 114 (v30) and has completed and audited 250 training
cases: 58 updates, 154 validated no-change decisions and 38 rejected reflections.
The retained library is v58, created at case 243, with seven skills. Seed 0
evaluated all 400 holdouts and passed audit (354/400, 88.50%; one incomplete
session counted as incorrect). Seed 1 has now completed on one A100 with four
concurrent cases: 340/400 (85.00%), with four failed or incomplete sessions counted
as incorrect. The two-seed mean is **86.750%**. The frozen v58 is unchanged;
[the added evaluation and correctness-only comparison](qwen38-feedback.md) record
audit hashes and the deployment difference. The verified first 114 cases are retained without replay. Continuation uses three
A6000 GPUs: one TP=1 MoE solver and a TP=2 Qwen3.8 editor. The hardware change
and restarted inference RNG stream at case 115 distinguish this continuation
from an uninterrupted run. The 100-case comparison below is unchanged. Clinical traces, serving manifests and detailed reports remain local. Selected
[v23 and v58 skill snapshots](skills/README.md) are published with their original hashes.

### MoE self-reflection versus Qwen3.8 skill updates at 100 cases

The MoE control learned the same first 100 training cases in the saved order,
starting from empty skills. Diagnosis used the original MoE for both self-update and stronger-model update. Reflection context was 64K from the first case, with identical prompts,
feedback, tools, history access, and skill limits. Both update methods used 4,096 output
tokens per call, 20 steps and 900 seconds per session; diagnosis context stayed
at 16K. MoE thinking was off; Qwen3.8 used its recorded `low` reasoning setting.
The case-100 cutoff was fixed before this control was evaluated.

| Skill-update condition | Library at case 100 | Seed 0 | Seed 1 | Mean accuracy | Change vs local empty baseline |
| --- | --- | --- | --- | --- | --- |
| Empty skills, no learning | v0 | 82.00% (328/400) | 79.50% (318/400) | 80.750% | — |
| MoE self-reflection, 64K | v35 | 85.75% (343/400) | 86.00% (344/400) | 85.875% | +5.125 pp |
| Qwen3.8 skill updates, 64K | v23 | 89.25% (357/400) | 91.25% (365/400) | 90.250% | +9.500 pp |

**Observed result:** both learned libraries outperform the local empty-library
reference. Qwen3.8 skill updates score higher than MoE self-reflection in both
inference seeds, by 3.50 and 5.25 percentage points; the mean advantage is
**4.375 percentage points**. This supports an advantage for the stronger update
model in this 100-case comparison. It does not establish that the advantage
persists with more training or on other datasets.

| Training outcome, first 100 cases | MoE self-reflection | Qwen3.8 skill updates |
| --- | --- | --- |
| Published updates | 35 | 23 |
| Validated no-change decisions | 63 | 68 |
| Rejected reflections | 2 | 9 |
| Rejection cause | 20-step budget exhausted | Per-call 4,096-token output limit |
| Final skill count | 12 | 7 |
| Final library created after case | 97 | 98 |
| Cumulative case-processing time | 2,889.582 s (48.2 min) | 10,189.619 s (169.8 min) |
| Reflection input tokens, summed across calls | 11,684,778 | 11,910,726 |
| Reflection output tokens, summed across calls | 95,566 | 356,589 |

The MoE completed more reflections and published more versions, but its final
library scored lower. Successful publication and update count are therefore not
substitutes for held-out diagnosis accuracy. Token totals include repeated input
and are not a cache-adjusted compute or monetary cost measure.

The MoE control used one A100 40GB with a resident TP=1 service, a 64K server
limit and 92% GPU memory budget; the diagnosis agent still enforced 16K. A
capacity test processed 60,028 input plus 4,096 output tokens before an
independent two-case clinical pilot. The service was restarted with seed 1
before formal training. The Qwen3.8 skill-update experiment used three A100s: one for MoE diagnosis
and two for the TP=2 editor. Case timings include solving, reflection and skill
validation, but exclude model startup and post-run audits. They describe these
deployments, not hardware-normalized model speed. All control holdouts used a
fresh single-GPU MoE service at seed 0 or 1 and a 16K server limit.

Both control holdout runs completed all 400 sessions and passed artifact audits.
Their durable archives were verified against audited file hashes. The 100-case
training prefix also passed its audit, and every audited training artifact was
verified in durable storage. The control source was commit `09029da`, using
`configs/learning.toml` and `configs/feedback-64k.toml`; pinned model revisions
are unchanged. Local evidence is retained under `runs/moe-self-64k-seed1/` and
`artifacts/moe-self-64k/`, including manifests, per-case records, audit results,
token totals and the comparison report.

These are one learning trajectory per condition and two inference seeds on the
same 400 patients, not 800 independent patients. The models retain their own
thinking settings; deployment and shared-versus-separate inference RNG streams
also differ. The earlier 16K MoE result (82.25% at case 100) is historical context,
not the main comparator here. The frozen metric scores primary diagnosis only;
treatment quality is not evaluated. Holdout errors were not used to revise skills.

A separate two-case pilot has verified single-GPU model switching, validated skill
publication, loading the resulting library in the next case, and recovery without
replaying completed cases. See [single-GPU serving](../configs/README.md#single-gpu-sequential-serving)
for timings and the recorded deployment differences. This pilot does not add cases
to the formal learning trajectory.

| Setting | Matched control | Stronger-editor experiment |
| --- | --- | --- |
| Diagnosis model | Qwen3-30B-A3B-Instruct-2507-FP8 | Same MoE |
| Skill-update model | Same MoE | Qwen3.8-27B-FP8 |
| Initial skills | Empty | Empty |
| Training data | Existing ordered 1,000-case split | Identical split and order |
| Feedback | Score + gold diagnosis + full trajectory | Identical feedback |
| Reflection context | 64K from case 1 | 64K from case 1 |
| Evaluation checkpoints | 100, 250, 500, 1,000 | Same checkpoints |

Keep diagnosis settings, both prompt templates, tools, history access, skill
limits, and validation rules aligned across the two update methods. Match reflection output-token
and step budgets; pin and record each model's revision and thinking settings.
Retain the current limits of 12 skills and 32,000 UTF-8 bytes. Any prerequisite
fixes must apply to both update methods and be frozen before the formal runs.

Process training cases sequentially: solve, score, update or retain skills, then
start a fresh diagnosis session for the next case. Evaluate each distinct saved
library on the existing 400 holdouts with seeds 0 and 1, without holdout feedback
or skill updates. Reuse the MoE empty-skill baseline for accuracy comparisons;
Qwen3.8's 84.5% diagnosis baseline is not the baseline for this experiment because
Qwen3.8 does not diagnose the holdout cases.

**Longer-run protocol (not yet completed):** two-seed mean diagnosis accuracy
after 1,000 training cases. Earlier checkpoints show the learning trajectory, not a reason to select
a different endpoint after seeing scores. Also report reflection failures,
validated no-change decisions, skill counts, tokens, and wall time with actual
hardware and concurrency. Do not interpret hardware differences as model speed
improvements.

**Cost-conscious execution:** first verify a few cases in a separate disposable
run, including restart and skill submission. Prioritize the stronger-editor experiment
if resources cannot run both update methods immediately; its comparison with the old
trajectory is exploratory because the first 100 reflection budgets differ.
The 100-case comparison matches reflection budgets. The MoE self-update experiment with gold feedback has
since completed its 250-case comparison with correctness-only feedback;
see [current feedback results](../README.md#feedback-comparison). The
stronger-editor case-250 two-seed mean is now 86.750%; see [the completed evaluation](qwen38-feedback.md).
Use the existing 1,000-case split to align with prior work; do not expand training
or add other feedback conditions in this experiment.

**Implementation and handoff:** the learning runner supports independent reflection
configuration, endpoint, and serving provenance. Resume checks protect both model
servers; the learning audit checks each phase's endpoint, model, context, and
thinking mode. See the [dual-model command](../configs/README.md#independent-skill-update-model).
Use the exact committed split and separately authorized MIMIC-CDM archive. Start
from empty skills; existing learned libraries are not needed. Historical baseline
artifacts are required to reuse audited baseline results. Validate memory and
model compatibility on the target hardware before fixing the serving setup.

## Case-250 tool-call review

A review of all 400 seed-0 event logs found **255 rejected unknown-tool calls
across 194 cases (48.5%)**. These calls did not execute hidden tools or load
another experiment's skills. Every rejection was recorded as `UNKNOWN_TOOL`.

| Model-generated tool name | Rejected calls | What went wrong |
| --- | ---: | --- |
| `clinical-tool-usage` | 191 | Skill name used as a tool name |
| `elevated-lipase-abdominal-pain` | 22 | Skill name used as a tool name |
| `biliary-colic-vs-cholecystitis` | 14 | Skill name used as a tool name |
| `diverticulitis` | 10 | Skill name used as a tool name |
| `rlq-pain-differential` | 5 | Skill name used as a tool name |
| `elevated-inflammation-source` | 4 | Skill name used as a tool name |
| `post-surgical-abdominal-pain` | 3 | Skill name used as a tool name |
| `laboratory_tests` | 4 | Missing `mcp__clinical__` prefix |
| `physical_examination` | 2 | Missing `mcp__clinical__` prefix |

The distinction is concrete: the valid tool is `skill`, with arguments
`{"name": "clinical-tool-usage"}`. Calling `clinical-tool-usage` with `{}` is
invalid. The skill catalog and the `skill` tool schema already state the loading
rule; the catalog also describes this skill as something to load before the
first clinical tool call. All 191 wrong calls to this name occurred at step 1.
The logs therefore show confusion between a listed skill and a callable tool,
despite explicit instructions. The strong loading instruction may contribute
to the pattern, but these logs cannot establish its causal role or distinguish
all model-versus-serving effects.

Only four of those 191 attempts were followed later in the same session by a
correct load of `clinical-tool-usage`. Most sessions proceeded to clinical tools
instead. The skill body repeats the loading rule, but the failed call never
returns that body. Across all 255 errors, only one occurred after this particular
skill had been successfully loaded; this association is not a controlled test
of whether loading it prevents errors. Twenty-six errors called a skill name
whose body had already been loaded earlier, so confusion was not limited to
initial loading.

Cases with unknown-tool calls averaged 10.40 model steps versus 6.86 without
such calls. Accuracy was 172/194 (88.66%) versus 182/206 (88.35%). These groups
were not randomized: the logs show wasted calls, but do not show that fixing
them would improve accuracy. The one incomplete session belonged to the former
group and remains incorrect in the reported 354/400 result.

**Condition isolation passed the recorded checks.** All 400 cases retained the
same seven-skill v58 library before and after diagnosis; every working copy
matched its file hashes. Default skill roots were disabled. All 894 successful
`skill` loads returned bodies from those seven files. There was no experience
search tool in any request catalog and no search calls. The diagnosis model was
the pinned MoE, not the Qwen3.8 editor. Seed 0 used three independent TP=1 A6000
replicas, one case per replica. Seed 1 later used one A100 with four concurrent
cases and scored 85.00%; see [its audit record](qwen38-feedback.json).

For a future protocol revision, test a short explicit loading example in the
shared diagnosis prompt and actionable error guidance, with the same change in
all relevant experiment settings. Do not silently convert unknown skill-name calls
into successful loads or alter the current frozen evaluation. No prompts,
skills, scores or serving behavior were changed by this review. Detailed
case references and diagnostic scripts remain in local artifacts.
