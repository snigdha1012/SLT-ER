# Sequential diagnostic listeners

Location: `/data/lp29938/skillLearningLoop/diagnosis-listeners`. The package is
published as a regular directory on the parent repository's `Snigdha-dev` branch.
Its earlier independent Git history is retained locally. The previous
`/data/lp29938/diagnosis-listeners` path is a compatibility symlink on Miata so
historical manifests and evidence references resolve.

The completed 2,400-case experiment is summarized in [FULL_DATASET_RESULTS.md](FULL_DATASET_RESULTS.md).

The experiment imports observation tools and the dataset reader from the
`skillLearningLoop` checkout specified by `--clinical-repo`.
Python 3.11+ and the standard library are sufficient for this orchestrator.

## Compare 4B/8B agent assignments

`scripts/run_agent_matrix.py` runs separate experiments for independent choices
of speaker, listener, and teacher models. The teacher gives advice and then
updates skills in the same conversation; there is no separate reflection agent. All three training
listeners use the selected listener model. Every condition starts with an empty
skill library and uses the same pilot split, seed, budgets, and two-case windows:
100 training cases with listeners and learning, then 400 frozen main-agent-only
holdout cases. Configurations run sequentially, reusing the existing services;
the script never starts or stops a model server.

The default five conditions are:

| Configuration | Speaker | Listeners | Teacher (advice + skills) |
|---|---|---|---|
| `s4-l4-t8` | 4B | 4B | 8B |
| `s4-l4-t4` | 4B | 4B | 4B |
| `s4-l8-t8` | 4B | 8B | 8B |
| `s8-l4-t8` | 8B | 4B | 8B |
| `s8-l8-t8` | 8B | 8B | 8B |

New runs use protocol `windowed-teacher-rule-store-v3` and three-role names
(`s8-l8-t8`, without an `-r` suffix). Historical four-role runs retain their
original results and audit support. Start a fresh output directory: changing
the learning protocol cannot resume an old reflection-based run.

List or preview without contacting servers or running experiments:

```bash
diag_py=/data/lp29938/skillLearningLoop/.venv-harness/bin/python
"$diag_py" scripts/run_agent_matrix.py --list
"$diag_py" scripts/run_agent_matrix.py --dry-run
```

Run the five default conditions as a detached batch on Miata:

```bash
cd /data/lp29938/skillLearningLoop/diagnosis-listeners
diag_py=/data/lp29938/skillLearningLoop/.venv-harness/bin/python
matrix_tag=matrix-$(TZ=America/Chicago date +%Y%m%d-%H%M%S)
"$diag_py" scripts/run_detached.py "$PWD/runs/job-$matrix_tag" \
  "$diag_py" scripts/run_agent_matrix.py --output "$PWD/runs/$matrix_tag"
```

Select conditions with `--configs s4-l4-t8 s8-l8-t8`, or use `--all`
for all eight assignments. Each condition is a separate 500-case experiment, so
the default batch contains 2,500 case evaluations and the full matrix 4,000.
`--limit 2` provides a labeled preflight; it does not estimate holdout accuracy.

The defaults use Qwen3-4B on GPU 7 at `:20977` and Qwen3-8B on GPU 6 at `:8108`.
The script verifies their model/process/GPU records. A shared request gate limits
concurrency across roles using the same endpoint; the default cap of four is
reduced if the servers declare lower capacity. Each role's model, endpoint, and
request stream is recorded and checked by the artifact audit.

Each condition writes `experiment/`, `runner.log`, `exit.json`, and (after a
complete 500-case run) `reports/` beneath its configuration directory. Reports
retain the established Word and CSV layouts and show actual role models.
`comparison.csv` summarizes held-out main-agent accuracy, training listener
accuracy, skipped updates, and rule counts. `matrix-progress.json` identifies
the active condition. No skills or observations are shared between conditions.

By default the batch stops on a failed condition; `--continue-on-error` proceeds
to other conditions. After the runner exits, resume using the original arguments
plus `--resume --output runs/MATRIX_DIRECTORY`. Successful conditions are skipped;
partial conditions use their exact checkpoints. Service settings and experiment
code/arguments must remain unchanged. Holdout comparisons are descriptive; this
script does not select a best checkpoint or feed holdout results into learning.

## Windowed 4B diagnosis with an 8B skill-updating teacher on Miata

The default two-case window protocol uses these model roles:

| Role | Model | Endpoint | Work per training window |
|---|---|---|---|
| Speakers (main agents) | Qwen3-4B | `http://127.0.0.1:20977/v1` | One independent case session per window member |
| Listeners | Qwen3-4B | `http://127.0.0.1:20977/v1` | Three independent sessions per case |
| Teacher | Qwen3-8B | `http://127.0.0.1:8108/v1` | Advice followed by skill updates in the same conversation |

All cases inside a window share a frozen skill snapshot. After every speaker
and listener finishes, the teacher receives both cases' gold diagnoses, structured
answers, listener consensus, observed evidence, and current active rules (class
and instruction). It first returns one JSON `advice` field. A second turn in the
same conversation includes that advice as the teacher's previous assistant message
and asks the same model to submit one to four evidence-linked rules. There is no
separate reflection model or advice-assessment step, and the teacher has no
clinical tools. Publication validates classes, nonempty instructions/rationales,
evidence existence, and at least one cited case with matching gold. Only validated
teacher rules enter the candidate store. The policy below consolidates sources and
selects the active library for the next window; it replaces FIFO retention.

The speaker/listeners use `--max-tokens` (default 2,048). Both teacher advice
and skill-update requests use `--teacher-max-tokens` (default 2,048) independently.
Thinking is enabled by default for every role. Pass `--thinking` or `--no-thinking`
to `run_agent_matrix.py`, `run_same_prefix_miata.py`, `run_rule_capacity_ablation.py`,
or `python -m diagnosis_listeners.full_dataset` to switch it on or off for all
models together. For `run_windowed_miata.sh`, use `THINKING=on` (default) or
`THINKING=off`. Each request explicitly sets `chat_template_kwargs.enable_thinking`,
overriding the server default; tokenization uses the same setting. Thinking and
the final answer share the output-token budget. The manifest records the switch,
and the audit verifies every role's requests against it. Changing this setting
requires a fresh run rather than resuming a run with different generation settings.
Frozen holdout cases run only the speaker; listeners,
consensus, teacher advice, and skill updates are not scheduled.

### Rule-update policy: balanced evidence and diversity

The active library has **up to 30 distinct rules per disease class**, at most
120 across appendicitis, cholecystitis, diverticulitis, and pancreatitis. These are
ceilings, not targets. If diverticulitis has only 18 adequately supported distinct
rules, it keeps at most 18; unused slots are not filled by another class. Record
active counts by class as a coverage/fairness check.

After each batched training window:

1. **Compare within the same disease class.** The teacher sees stable rule IDs,
   instructions, and applicability conditions for existing active and inactive
   candidates of the classes present in this window. It labels relevant relations
   as equivalent, complementary, or contradictory, with a reason. Equivalence
   requires the same action, conditions, and exceptions; shared wording is not
   enough. Exact normalized instruction/condition matches also consolidate
   automatically. Numeric comparisons and negation are preserved.
2. **Consolidate sources, not repeated wording.** An equivalent proposal adds
   its cited evidence, supporting case IDs, and source records to the existing
   rule. `case_ids` contains the original case IDs; `evidence_ids` contains both
   scoped observation citations and case-level IDs such as `C00042`. Each source
   records the window, case, citations, evidence grade, and rationale. Repeated
   observations, listeners, or publications from one case do not create extra
   independent case votes. For example, ten equivalent appendicitis proposals
   supported by ten distinct cases become one candidate with ten recorded cases.
3. **Retain complementary candidates; quarantine contradictions.** A complementary
   rule remains a separate candidate. A contradictory proposal is saved in the
   pending review queue with its conflicting rule IDs and reasons. It does not
   merge evidence into or automatically replace the existing rule. Review flags
   persist until separately resolved; the training loop does not approve them.
4. **Rank support and applicability within each class.** A candidate must have
   at least one matching-gold cited training case and explicit applicability
   conditions. The teacher grades its observation support as `direct`, `indirect`,
   or `uncertainty`, weighted 1.0, 0.5, and 0.25. These grades are teacher judgments,
   not verified medical entailment or measured holdout utility. For each case,
   only its strongest recorded grade counts. With `n` distinct supporting cases,
   `s` their mean grade, and `a` the number of distinct non-stopword applicability
   terms divided by six and capped at one, quality is:
   `Q = 0.55*n/(n+2) + 0.30*s + 0.15*a`.
5. **Select a diverse active set.** Greedy MMR runs separately per class:
   `MMR = 0.7*Q - 0.3*max_similarity_to_selected`.
   Similarity is Jaccard overlap of instruction/applicability content tokens;
   it is a transparent diversity heuristic, never the semantic-equivalence
   classifier. Stop at 30 rules or when no positive-score supported candidate
   remains. Stable rule IDs break ties deterministically. Counts may differ
   across classes when their available support or diversity differs.
6. **Retain useful older knowledge.** Age never appears in ranking. A rule loses
   its active slot only through support/diversity selection. Inactive candidates
   and their sources stay in the archive, so later supporting cases can restore
   them to the active library. Holdout cases never contribute support or updates.

`--max-skills` defaults to 120. Smaller capacity ablations must be multiples of
four from 4 to 120 and reserve an equal ceiling for each class (e.g., 24 total
means at most six per class). They never borrow unused class slots.

Each window atomically records `rule_store_before`, `rule_store_after`, accepted
proposals, merge/review decisions, MMR scores, per-class counts, and deactivated
rule IDs in `result.json`. `rule-store-before.json` preserves its input snapshot.
The final store, including inactive candidates and pending reviews, is exported
as `final-rule-store.json`; `final-skills.json` contains only active rules.
The audit replays consolidation and selection and checks store lineage. Resume
reuses committed windows without merging their sources twice. Historical FIFO
runs remain auditable but require a fresh output directory for this policy.

On Miata, with Qwen3-8B running on GPU 6 at port 8108 and Qwen3-4B running
on GPU 7 at port 20977:

```bash
cd /data/lp29938/skillLearningLoop/diagnosis-listeners
bash scripts/run_windowed_miata.sh
```

The launcher verifies both services' models, processes, and GPU assignments and
reuses them. It uses
`splits/pilot-seed42.json`, two cases per training window, two concurrent case
workers, three listener workers, and eight in-flight 4B requests. Omit `LIMIT`
for exactly **500 admissions**: the pilot split supplies 100 training admissions
and 400 holdout admissions. `--case-scope split` excludes every admission outside
those saved lists and preserves the training and holdout orders. The
launcher prints the exact progress and log commands.

`--evaluation-listeners none` is the default and is explicit in the launcher.
The pilot therefore schedules 500 main-agent diagnoses and 300 training listener
continuations, rather than running listeners on the holdout. `not_run` listener
markers are scheduling metadata, not model calls or failures. Listener accuracy
uses training cases only; holdout listener/consensus accuracy is N/A. Main-agent
accuracy is reported separately for all cases, training, and holdout. Historical
listener-on-holdout runs can be reproduced with `--evaluation-listeners all`.

After completion, generate the Word report and case CSV in the established layout:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/report_run.py
```

The generator defaults to the latest job; `--run runs/full-RUN_TAG` selects a
specific completed run. It retains the existing case-by-case columns and marks
unscheduled holdout listeners and consensus as N/A, with blank correctness flags
in the CSV. Existing completed reports remain historical records of their runs.

For a two-case smoke run, use `LIMIT=2 bash scripts/run_windowed_miata.sh`.
For a different window size, use `WINDOW_SIZE=4 CASE_WORKERS=4 bash scripts/run_windowed_miata.sh`.
The launcher does not stop an existing service. If the 4B server has not been
started, `START_STUDENT_SERVER=1 bash scripts/run_windowed_miata.sh` can launch
it on idle GPU 7. `STUDENT_PORT=8107` overrides the default student port when
needed. GPU verification uses compute-process ancestry; reading a protected
server environment is not required. `--window-context-chars` bounds serialized teacher input
and fails visibly if a window is too large; smaller windows may be required.

Window artifacts are stored in `windows/00000/`, including frozen skills,
gold-labeled inputs, teacher advice, teacher skill-update messages/submission,
and the committed rules. Teacher HTTP logs are isolated under `teacher/requests/`;
4B request logs remain under `requests/`.

The teacher skill-update prompt gives concrete allowed classes and an example drawn from the
current window. Its vLLM JSON schema constrains output structure, disease classes,
and evidence IDs to the current window's allowed values. Multiple rules may share
a disease class. Invalid teacher JSON, class names, or citations receive up to two
repair turns within the same teacher conversation. Each response and validation
error is preserved in `teacher-attempt-*.json`; only a fully validated submission
can publish rules. After three invalid submissions, the window commits a
`skipped` update, preserves the previous skills, and continues to the next window.
Its saved error and rejected submissions remain available for review. Resume
reuses that skipped checkpoint. `skipped_window_updates` in progress and summary
files counts these events; diagnostic cases still count as processed. The audit
verifies that skipped updates contain no rules and do not change the library.
Service outages and checkpoint-integrity errors still stop the runner.

Window inputs store repeated observations once per case, with
`evidence_aliases` retaining every original evidence ID. A citation quoting a full
observation uses `quote_ref` to reference that observation instead of repeating
the entire text. No observation text is truncated. Before every teacher
generation, including repair turns, the client calls that server's `/tokenize`
endpoint using the actual messages and chat-template settings. It reserves a
64-token margin and caps output tokens to fit the server's reported context
limit. Requests with less than 256 tokens of output space stop with an explicit
budget error rather than sending an oversized inference request. Each request
stores its measured budget in `context-budget.json`; the audit checks it. HTTP
error artifacts also retain the server response body for diagnosis.

The last case in each window records
the shared publication; earlier cases record deferred updates. `published_updates`
counts publication events, while `published_skill_rules` counts individual rules.
Resume with the exact original arguments plus `--resume` after the runner has
exited. Completed roles, teacher advice, and window commits are reused; code,
models, endpoints, split, and window settings cannot change during resume.

## Entire dataset and separate fraction reports

The runner defaults to `--case-scope split`: only the saved training and holdout
admissions are processed. With `splits/pilot-seed42.json`, that is exactly 100
training plus 400 frozen holdout cases. It does not process the other 1,900
admissions. The audit verifies exact membership and order for both partitions.

Explicit `python -m diagnosis_listeners.full_dataset --case-scope archive`
processes **all 2,400 admissions** in the archive exactly once, including
admissions outside the saved split. This is the historical full-dataset option. The
saved split supplies 1,000 training admissions, 400 patient-disjoint holdout
admissions, and 1,000 other admissions. The other group contains five admissions
from patients also represented in training, so it must not be described as another
patient-disjoint holdout. All 1,400 nontraining cases use frozen skills.

Each case collects a fresh main-agent trajectory with exactly four tool rounds.
It then runs the three listeners concurrently with one, two, or three completed
rounds, respectively, followed by independent diagnostic continuation. Each fraction
has its own accuracy denominator, failure counts, agreement with the main agent,
class-specific results, confusion matrix, predictions CSV, and evidence exports.
Main-agent answers and gold labels are withheld from all listeners. Listeners share
the same frozen skill snapshot for their case; results are reported separately,
while each training case supplies one shared, gold-supervised skill update.
The updater sees the gold diagnosis only after the main agent and all listeners
finish. It can learn corrective rules when consensus is wrong or abstains; gold
is never supplied to the current case's diagnostic conversations. A published
update is applied before the next training case starts. Holdout and remaining
cases keep skills frozen. `--feedback-mode gold-supervised` is the default;
`--feedback-mode consensus` retains the historical pseudo-label policy.

Training cases remain ordered: all three listeners finish before the skill update,
and that update finishes before the next main-agent trajectory starts. Frozen
evaluation runs four cases concurrently. A thread-safe HTTP client allows at most
eight in-flight requests across all cases and listeners, with independent histories,
tool instances, seeds, and request logs. Configure these limits with
`--listener-workers 3 --case-workers 4 --max-inflight 8`. The server must allow the
same capacity; launch it with `--max-num-seqs 8 --max-num-batched-tokens 8192`.

The historical longer protocol retained the latest 12 evidence-linked
rules; current windowed runs use the balanced rule-store policy above. Evicted rules remain in case update records. Compact prompts omit old rule
provenance and ask for concise interpretations. Historical runs used 1,024
tokens per request; the current default is 2,048, with up to eight continuation
rounds and two quotation repairs.
Source collection forces four single-tool turns before the final response. These
settings are recorded in the full-run manifest and differ from the original pilot.

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_detached.py \
  runs/full-dataset-job \
  /data/lp29938/skillLearningLoop/.venv-harness/bin/python -m diagnosis_listeners.full_dataset \
  --clinical-repo /data/lp29938/skillLearningLoop \
  --archive /data/lp29938/skillLearningLoop/data/mimic-cdm.zip \
  --split /data/lp29938/skillLearningLoop/splits/train1000-holdout400-seed42.json \
  --case-scope archive \
  --evaluation-listeners all \
  --serving-record runs/full-dataset-batched-serving-gpu7/process.json \
  --output runs/full-dataset-2400 \
  --listener-workers 3 --case-workers 4 --max-inflight 8
```

Omit `--limit` for a full run. A limited preflight is explicitly labeled as such.
Each case has an atomic `record.json` checkpoint; an explicit `--resume` reuses
completed main-agent and listener results, preserves partial attempts, and checks
the dataset, case order, code hashes, arguments, and skill lineage. A process lock
prevents concurrent runners in one experiment directory. Infrastructure outages
stop the runner rather than generating thousands of synthetic model failures.

The original full run completed 107 cases before the user requested batching.
Those case records are retained byte for byte. After stopping and verifying the
old worker and service, `--resume --migrate-execution` journals the scheduling
upgrade in `execution-segments.json`; it preserves the original manifest. Dataset,
case plan, diagnostic budgets, seeds, model, core logic, and prompt/tool runner
hashes must match. Ordinary resumes must match the latest segment's code and
arguments. Request logs and new case records identify their execution segment;
CSV exports retain that identifier. Batching can affect stochastic model outputs,
so the change in execution is recorded rather than hidden.

Read `progress.json` for live coverage and `fraction-results.md` for the last report
checkpoint. Separate results are in `fraction-25/`, `fraction-50/`, and
`fraction-75/`. Each contains `summary.json`, `predictions.csv`, `evidence.jsonl`,
and `correct-evidence.jsonl`; full observations remain in the linked listener
artifacts. Model failures remain in all accuracy denominators. After all cases,
the runner independently audits archive coverage, fractions, votes, citations,
bounded skill updates, frozen evaluation, and permitted request concurrency. Final results
require both `complete.json` and `audit.json` with `passed: true`.

The legacy pilot entry point runs three logical listeners sequentially on one vLLM endpoint. They
use the same model weights with different request seeds and fresh histories, and
start at 25%, 50%, and 75% of completed clinical tool rounds. Each listener can
continue calling the original clinical tools, then returns a disease class and
exact evidence citations. Tool state is independently reconstructed by replaying
only its prefix; later observations and the source final answer are withheld.

The prefix includes patient history and complete rounds, rounded upward. For
short source trajectories multiple fractions may coincide; `prefix.json` records
both requested and actual fractions. `--generate-sources` instead collects new
source trajectories with at least four separate observation rounds, so four-round
sources yield exact 25/50/75% checkpoints. This minimum-round collection protocol
differs from an unconstrained original diagnosis run and is recorded in the manifest.
Intermediate model reasoning is excluded by default; enable it with
`--include-intermediate-reasoning` for saved outcome-guided traces. Harness imports
currently support evidence-only prefixes. No hidden reasoning is reconstructed.

Skills stay frozen across a case's three listeners. Two matching valid disease
classes form a majority; three-way disagreement or fewer than two matching valid
answers abstain. The source diagnosis is not a voter. One subsequent model request
uses the configured supervision, listener answers, and observed evidence to produce
a reusable skill instruction. Updates include evidence provenance and are applied
to the next case. Citation validation checks evidence existence and exact quoted text, not the
medical validity or causal importance of the interpretation.
If the model supplies a nonempty string quote that is not verbatim, the runner
replaces that quote with the complete observation from the same evidence ID and
validates the resulting answer. It preserves the disease class, diagnosis,
interpretation, and evidence ID. This avoids fragile model retries and meaningless
short substring matches. `result.json` records the original and corrected answers
in `quote_corrections`; request artifacts preserve original model responses.
Already valid quotes remain unchanged. Missing quotes, unavailable evidence IDs,
invalid disease classes, and other structural errors still require model repair
(up to two attempts) and can fail. Copying an observation verifies provenance,
not whether it clinically supports the interpretation or diagnosis.

Both entry points now default to `--feedback-mode gold-supervised`. The updater
receives the training gold label, listener answers, and observed evidence. Published
rules use the gold disease class and `supervision: gold-supervised`; observations
can explain uncertainty or misleading differentials as well as positive findings.
Updates must cite supplied evidence and remain bounded by the skill-library limit.
Cases without observed listener evidence skip the update; invalid updater responses
are recorded as errors without changing the library.

The historical `--feedback-mode consensus` hides gold from reflection and can
publish a rule following incorrect consensus. The pilot also retains
`--feedback-mode gold-verified`, which skips updates when consensus contradicts
gold rather than teaching a correction. `--no-learning` disables pilot updates;
pilot training updates require source runs explicitly marked `partition: train`.
Use a fresh output directory for this revised protocol: resume checks reject code
or supervision changes. Historical run artifacts and reported scores are preserved;
the new policy requires a new run to measure its effects.

## Miata GPU 7 pilot

The pilot uses cached Qwen3-4B weights, four training cases covering the four
benchmark classes, one listener per fraction, and fresh four-round source traces.
This is a functional pilot, not an estimate of generalization or a comparison of
three different model families. Same-model errors can be correlated.

```bash
python3 scripts/serve_miata.py \
  --python /data/lp29938/skillLearningLoop/.venv-serving/bin/python \
  --weights /data/lp29938/models/Qwen3-4B --gpu 7 \
  --output runs/serving-gpu7-new

# Wait until /v1/models is ready; never overwrite an existing run directory.
/data/lp29938/skillLearningLoop/.venv-harness/bin/python -m diagnosis_listeners \
  --clinical-repo /data/lp29938/skillLearningLoop \
  --source-run /data/lp29938/skillLearningLoop/runs/og-qwen3-4b-train100 \
  --archive /data/lp29938/skillLearningLoop/data/mimic-cdm.zip \
  --case-id 0000 --case-id 0001 --case-id 0019 --case-id 0030 \
  --generate-sources --feedback-mode consensus \
  --serving-record runs/serving-gpu7-new/process.json \
  --output runs/four-class-pilot-new

/data/lp29938/skillLearningLoop/.venv-harness/bin/python -m diagnosis_listeners.audit runs/four-class-pilot-new
/data/lp29938/skillLearningLoop/.venv-harness/bin/python -m unittest discover -s tests -v
```

The launcher checks GPU idleness and never stops another process. The server uses
the `qwen3` reasoning parser and `hermes` tool-call parser. Historical runs
disabled thinking. Current experiment requests enable thinking by default and
support `--no-thinking` to disable it for every role; configuring a reasoning
parser does not by itself enable thinking.
The pilot configuration uses
only GPU 7, one active sequence, and the native sampler to avoid Miata's incompatible
FlashInfer JIT toolchain. It listens on loopback port 20977. To stop a service, first
verify its saved PID and command still match the live process before sending SIGTERM.

For longer jobs, launch through `scripts/run_detached.py JOB_DIRECTORY COMMAND...`.
Use a fresh job directory separate from the experiment's `--output` directory; the
wrapper saves a PID, log, and terminal exit status. After verifying a previous runner
has exited and the server is idle, `--resume` with the original experiment arguments
reuses completed cases and their exact saved skills. It archives partial case/source
directories and marks interrupted transport requests instead of inventing responses.
A resume manifest records the code used for continuation.
The timing audit checks completed requests; interrupted transport intervals have
no measured response time and are explicitly reported as unverified.

Artifacts under ignored `runs/` include every request/response and timing, source
trajectories, prefixes, listener continuations, validated answers, consensus,
evaluation, feedback, versioned `SKILL.md` files, code/data hashes, and `results.md`.
They contain clinical data and remain local. A run is complete only when
`complete.json` exists; inspect `audit.json` separately. Interrupted runs are never
automatically restarted or overwritten. Pilot tables should be reported as measured,
including invalid listeners and incorrect consensus, without claiming that an update
has improved held-out accuracy.


### Three listeners at the same prefix

`scripts/run_same_prefix_miata.py` runs the 25%, 50%, and 75% conditions as
separate experiments. Within each condition, all three listeners receive the
same completed speaker prefix, with separate conversations, seeds, and artifact
folders. Consensus is calculated from those three same-prefix votes. Each
prefix/model configuration starts with an empty library; gold-supervised
updates occur after each two-case training window. The default is up to 30 distinct active rules per disease class (120 total). Evaluation is still exactly 100 training + 400 main-agent-only
holdout cases from `pilot-seed42.json`, with frozen holdout skills.

Run from this repository with the harness Python:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_same_prefix_miata.py --configs s4-l4-t8
```

That command runs three separate conditions with the revised three-role protocol.
Use `--configs s8-l8-t8` to use 8B for all three roles, or
`--all` for all eight assignments at each prefix (24 independent runs).
Omitting `--configs`/`--all` uses the five matrix presets (15 runs).
`--prefixes 25 50 75` is the default; select fewer conditions with, for example,
`--prefixes 50`. `--dry-run` prints every command without contacting model
services or creating output directories. Existing GPU 7/4B and GPU 6/8B services
are reused and verified; this launcher does not start or stop servers.

Use a named output directory for monitoring and exact resume:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_same_prefix_miata.py --all --output runs/same-prefix-pilot
watch -n 5 cat runs/same-prefix-pilot/progress.json
```

Each prefix has its own `prefix-25`, `prefix-50`, or `prefix-75` matrix directory,
containing `matrix-progress.json`, `comparison.csv`, and per-configuration
`experiment/progress.json`, logs, and Word/CSV reports. Resume with the identical
arguments plus `--resume`. For compatibility, internal `listener-25/50/75` and
`fraction-25/50/75` paths identify listener slots 1/2/3; they are not the actual
prefix in a same-prefix run. The manifest `fractions`, result
`requested_fraction`, summary `listener_prefix_percentages`, Word labels, and
comparison CSV `listener_prefix` identify the actual prefix. Same-prefix
comparison columns use `train_listener_1_accuracy` through
`train_listener_3_accuracy`. Existing mixed-prefix runs remain the default for
`run_agent_matrix.py` and `full_dataset.py` without `--listener-prefix`.

### Selected configurations with 120 retained rules

`scripts/run_selected_retention_miata.py` runs these eight distinct three-role conditions,
sequentially, without starting or stopping model servers:

| Prefix condition | Configurations (execution order) |
| --- | --- |
| Mixed 25/50/75 | `s8-l8-t8`, `s8-l4-t8`, `s8-l8-t4` |
| All 25% | `s8-l8-t4`, `s8-l8-t8` |
| All 50% | `s8-l4-t4`, `s8-l4-t8` |
| All 75% | `s8-l8-t8` |

The default retained-rule cap is **120**. Each condition starts with empty skills
and generates its own rules during the same ordered 100 training cases; the cap
is a maximum, not 120 preloaded rules. The final library is frozen for the 400
main-agent-only holdout cases. The current protocol uses teacher-owned updates,
balanced evidence/MMR retention (up to 30 rules per class), 2,048-token output
budgets, and seed 42. The two historical all-75% configurations differed only
in the removed reflection role, so they now form one condition. Existing GPU 6/8B and GPU 7/4B endpoints are verified and reused.
No previous experiment or model folders are removed.

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_selected_retention_miata.py --max-skills 120 --output runs/selected-balanced120-pilot
```

This runs eight independent 500-case conditions, or 4,000 case evaluations total.
For a preview, add `--dry-run`; it creates no output directories and does not
contact model services. To resume, use identical arguments plus `--resume`.
Changing `--max-skills` selects a different cap for a fresh batch; the ordinary
matrix launcher also accepts this option and defaults to 120. Thinking is enabled
for all roles by default; pass `--no-thinking` to disable it. These are fresh
three-role runs, not exact reproductions of the historical four-role pilots.

The output contains `mixed`, `prefix-25`, `prefix-50` and `prefix-75` directories,
each with its own matrix progress, model service records, per-configuration
experiment artifacts, logs and reports. A top-level `comparison.csv` is refreshed
at group boundaries and records the configured cap and actual final active rule
count, which can be below the cap if fewer rules were published. The top-level
`progress.json` likewise counts configurations completed at group boundaries;
use the active group's matrix file for live within-group progress.

```bash
watch -n 5 cat runs/selected-balanced120-pilot/progress.json
watch -n 5 cat runs/selected-balanced120-pilot/mixed/matrix-progress.json
```

Run in a persistent terminal session, or use the existing `scripts/run_detached.py`
launcher with a fresh job directory when a detached process is desired.

### Optional skill snapshot files

The windowed dataset runner and model-matrix launchers support a shared switch:

- `--skill-snapshots` (default): write `skills-before.json` and `skills-after.json`
  for cases and training windows, as before.
- `--no-skill-snapshots`: omit those named files. Save each distinct skill version
  once in `experiment/skill-versions/<sha256>.json`; case records retain their
  before/after hashes, and window commits retain the validated rule-store transition.

This controls artifact storage, not learning. Both cases in a training window
still use the same frozen library, teacher updates still happen at window
boundaries, and holdout skills remain frozen. Resume and audit validate the saved
versions against their hashes. Final outputs (`final-skills.json`,
`frozen-skills.json`, `final-rule-store.json`) and rule-store/audit records are
retained in either mode. Completed historical runs are not converted or deleted.

Example for a new 40-rule 4B/4B/8B experiment with the repeated snapshots disabled:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_agent_matrix.py \
  --configs s4-l4-t8 --max-skills 40 --no-thinking \
  --no-skill-snapshots --output runs/balanced40-no-skill-snapshots
```

Use `--skill-snapshots` to enable them explicitly. Both switches also work with
`scripts/run_selected_retention_miata.py`, `scripts/run_rule_capacity_ablation.py`,
and `scripts/run_same_prefix_miata.py`. For the shell launcher, use
`SKILL_SNAPSHOTS=off bash scripts/run_windowed_miata.sh` (default: `on`).
The legacy single-case `python -m diagnosis_listeners` entry point keeps its
existing snapshot behavior. Resume a windowed run with the original snapshot
setting; switching modes mid-run is rejected to preserve checkpoint provenance.

### GPU 7 all-8B experiments on the grouped 1000/1400 split

`scripts/run_grouped_gpu7_8b.py` runs these two conditions sequentially:

1. `s8-l8-t8` with mixed 25%/50%/75% training listeners.
2. `s8-l8-t8` with all three training listeners receiving 25%.

Both use the patient-disjoint
`splits/train1000-holdout1400-grouped-seed42.json` split, exactly 1,000 training
and 1,400 holdout admissions, seed 42, two-case training windows, and independent
empty starting libraries. The 60-rule budget is class balanced (up to 15 rules
per class), not FIFO. Thinking and per-case/window skill snapshot files are
disabled. Hash-addressed skill versions, window transitions, final skills, and
audits remain available for resume and provenance. Holdout runs the main agent
only with frozen skills. All speaker, listener and teacher requests use the
Qwen3-8B server on GPU 7 at `http://127.0.0.1:20977/v1`. GPU 6 is not used.
The matrix launcher verifies only model sizes used by the selected configurations;
these all-8B runs do not require an unused 4B service.

From the diagnosis-listeners repository on Miata:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_grouped_gpu7_8b.py \
  --output runs/gpu7-8b60-grouped
```

Add `--dry-run` to preview both commands without creating run directories or
contacting servers. Use the same output path plus `--resume` to resume an
interrupted batch. Group artifacts and progress are saved under `mixed/` and
`prefix-25/`, with a top-level `progress.json` and `comparison.csv` updated at
group boundaries. Per-group matrix files and per-experiment progress files
provide live configuration/case counts. Each completed condition produces its
own Word and CSV reports using the actual split sizes.

To launch detached from the terminal with a fresh job folder:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_detached.py \
  runs/job-gpu7-8b60-grouped \
  /data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_grouped_gpu7_8b.py \
  --output runs/gpu7-8b60-grouped
```

```bash
watch -n 5 cat runs/gpu7-8b60-grouped/progress.json
watch -n 5 cat runs/gpu7-8b60-grouped/mixed/s8-l8-t8/experiment/progress.json
```


### Independent training splits and repeated frozen holdout evaluation

Use `python -m diagnosis_listeners.full_dataset --training-only` with the saved
100/400 split, role settings, and training seed to learn exactly once on its
100 training cases. This saves and audits the final library without evaluating
holdout. Use `--frozen-from /absolute/path/to/training-run --seed 0` or `--seed 1`
in separate output directories to evaluate the same final frozen library on all
400 saved holdout cases. Keep the other dataset, model, prompt, token, thinking,
and rule-cap settings identical. Test seeds are request-level inference seeds;
model weights and serving-engine configuration stay fixed. The runner derives
per-case request seeds from the chosen test seed and saved case position.

For a two-by-two design, use two independently sampled patient-disjoint 100/400
splits (e.g. split/training seeds 42 and 43). Learn one library per configuration
and split, then evaluate that library under inference seeds 0 and 1. Four model
configurations therefore require eight training runs and sixteen holdout runs.
Within each split, both test seeds share the exact same ordered 400 cases and
frozen skill hash; no listeners, teacher, feedback, or rule updates run during
holdout. Different splits may overlap with each other; train and holdout patients
are disjoint within each split. Keep the sampled membership rather than selecting
splits by measured accuracy. Report each split/seed result and the mean of four
accuracies per configuration; repeated evaluations are not new independent patients.

Each holdout manifest links to its completed audited training source, including
training seed, source manifest/completion hashes, and frozen skill hash. Changed
libraries, datasets, model names, or generation budgets are rejected. These phase
options work with `--no-thinking --no-skill-snapshots` and the balanced rule store.

## Mixed-listener training-size comparison (seed 42)

`scripts/run_training_sizes_miata.py` runs 12 independent conditions in order:
50, then 150, then 250 training cases; within each size, `s4-l4-t8`,
`s4-l8-t8`, `s8-l4-t8`, then `s8-l8-t8`. Every condition starts with empty
skills, uses one listener each at 25%, 50%, and 75% of clinical tool rounds,
and evaluates the frozen final library with only the speaker on the same
400 original holdout cases. Training sets are nested saved prefixes.

Defaults: request seed 42, teacher-owned class-balanced retention with up to
40 rules (10 per class), two-case windows, 2,048 output tokens, thinking off,
skill snapshots off, two case workers, and up to four concurrent requests per
endpoint. Existing services must provide Qwen3-4B on GPU 6 at port 8104 and
Qwen3-8B on GPU 7 at port 20977. Endpoint/GPU flags can override these addresses.
The launcher validates split membership and patient separation before inference.

From `diagnosis-listeners` on Miata, preview without inference or output files:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python \
  scripts/run_training_sizes_miata.py --dry-run
```

Launch detached into a fresh directory:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_detached.py \
  runs/job-training-sizes-seed42 \
  /data/lp29938/skillLearningLoop/.venv-harness/bin/python \
  scripts/run_training_sizes_miata.py --output runs/training-sizes-seed42
```

Outputs are under `runs/training-sizes-seed42/train-{50,150,250}/CONFIG/experiment`.
Each size has `matrix-progress.json` and `comparison.csv`; each configuration
also gets a report. The root `progress.json` points to the current size's live
matrix progress and updates between sizes. Root `comparison.csv` aggregates
results after each size. These are single seed-42 training/holdout runs, with
one 400-case evaluation per learned library, not repeated inference seeds.

```bash
watch -n 5 cat runs/training-sizes-seed42/progress.json
```

After the old job has exited, resume with the same options plus `--resume`
and the original `--output` directory. Completed audited conditions are skipped;
split hash or setting changes require a fresh output directory.

## Matched FIFO versus FIFO-Balanced selection ablation

`scripts/run_fifo_ablation_miata.py` schedules **FIFO and FIFO-Balanced only**;
it does not rerun EBRS. Both policies share the same teacher-owned rule store,
equivalence consolidation, supporting evidence, contradiction review, eligibility,
teacher prompts, and generation settings. EBRS (Evidence-Based Rule Selection)
remains the default for other launchers. The low-level runner exposes
`--rule-selection {ebrs,fifo,fifo-balanced}`.

FIFO retains the newest 40 eligible rules overall. FIFO-Balanced retains the
newest 10 per disease class, without filling unused quotas from another class.
Introduction age is the immutable position in the append-only candidate archive;
merging evidence never moves a candidate or refreshes its age. Neither FIFO arm
uses evidence scores or MMR for ranking, although both use the shared eligibility
check (supported, applicable, nonquarantined). Inactive candidates remain archived.

The launcher uses `s4-l4-t8`, `s4-l8-t8`, `s8-l4-t8`, and `s8-l8-t8`, the saved
`pilot-seed42.json` and `pilot-seed43.json` splits (100 training / 400 holdout),
and one independent library per policy/configuration/split. Each final library
is frozen and evaluated twice at request seeds 0 and 1. Training uses the split
seed, mixed 25/50/75% listeners, a 40-rule cap, two-case windows, thinking off,
skill snapshots off, 2,048 output tokens, two case workers, and four in-flight
requests per endpoint. This is **16 training phases + 32 holdout phases**.
There are no listeners, teacher calls, or updates during holdout.

Execution is sequential: FIFO, then FIFO-Balanced; within each policy split 42,
then split 43; within each split configurations follow the order above. Each
configuration trains once and evaluates seed 0, then seed 1, before proceeding.
Existing servers must provide 4B on GPU 6 at `http://127.0.0.1:8104/v1` and 8B
on GPU 7 at `http://127.0.0.1:20977/v1`. Endpoint/GPU flags can override these.
The launcher verifies services; it does not start or replace model servers.

Preview all 48 phases without inference or output files:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python \
  scripts/run_fifo_ablation_miata.py --dry-run
```

Launch from `diagnosis-listeners` on Miata into fresh output/job directories:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_detached.py \
  runs/job-fifo-ablation \
  /data/lp29938/skillLearningLoop/.venv-harness/bin/python \
  scripts/run_fifo_ablation_miata.py --output runs/fifo-ablation
```

```bash
watch -n 5 cat runs/fifo-ablation/progress.json
```

`progress.json` links to the current phase's live case progress. Outputs are
`runs/fifo-ablation/POLICY/split-SEED/CONFIG/{training,holdout-seed0,holdout-seed1}`.
`per-phase.csv` records counts, failures, frozen-library hashes, and active rules.
`comparison.csv` reports mean accuracy and sample SD across the four holdout
evaluations per policy/configuration, plus final rule counts by split. These
repeated evaluations reuse patients and are not independent samples.

After confirming the previous launcher has exited, use the same command with
`--resume --output runs/fifo-ablation` (and a fresh detached job directory).
Code, split hash, and setting changes are rejected on resume. Completed audited
phases are skipped. Historical FIFO experiments are not resumed by this launcher.
Window result files retain the changing rule stores and displaced rule IDs for
inspection; this launcher evaluates final libraries only, so its final accuracy
does not by itself demonstrate forgetting over training.

### Resuming after relocating model services

The interrupted FIFO batch can retain its original logical endpoints while a
loopback forwarder routes the old 8B port to a relocated server. For the verified
GPU 4 services, port 8104 serves 4B and port 8108 serves 8B; the forwarder maps
20977 to 8108. `scripts/forward_local_service.py --port 20977 --target-port 8108`
must stay running alongside the experiment. It does not start a model server.

The explicit binding file `runs/fifo-ablation/gpu4-service-bindings.json` records
both current endpoints with GPU 4. Resume with the original options plus:

```text
--resume --service-bindings runs/fifo-ablation/gpu4-service-bindings.json
```

The launcher verifies GPU ancestry and checks weights, model names, precision,
engine seed, context, parsers, generation defaults, sequence/token capacities,
and compilation settings against the original records. Current serving records
and logical-to-actual endpoint mappings are saved under `service-migrations/`.
Original serving records and completed phase manifests remain historical and
unchanged. GPU placement and memory reservation may differ and are recorded in
the migration journal. Completed audited phases and completed cases are reused;
unfinished requests are marked interrupted by the existing resume mechanism.

## Repeat the no-listener capacity experiment

`scripts/run_no_listener_capacity_miata.py` repeats the completed no-listener
S4–T8 and S8–T8 protocol with a configurable EBRS rule cap (20 by default,
up to five rules per disease class). Each split uses 100 training cases and
400 holdouts. Split seeds 42/43 and inference seeds 0/1 produce four learned
libraries and eight frozen-library evaluations. Thinking and skill snapshots
remain off, and each configuration starts from an empty rule library.

This Miata launcher reuses the saved reference batch under
`/data/ks59833/skillLearningLoop/diagnosis-listeners/runs/no-listener40-pilot100-400-gpu6-20261101-163001`.
It checks the reference source hashes, snapshots that implementation and the
original splits, and changes only the rule cap and runtime paths. This preserves
the original no-listener implementation independently of later code changes.
Use `--reference` to specify another compatible reference batch. Both model
services must already be running at the reference endpoints (8104 and 8108).

From the `diagnosis-listeners` directory, replace the serving-record paths with
the process records for the current services and choose fresh output folders:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_detached.py \
  runs/job-no-listener20-new \
  /data/lp29938/skillLearningLoop/.venv-harness/bin/python \
  scripts/run_no_listener_capacity_miata.py \
  --output runs/no-listener20-new \
  --max-skills 20 \
  --serving-record-4b runs/server-gpu6-qwen3-4b-20261106-184400/process.json \
  --serving-record-8b runs/server-gpu6-qwen3-8b-20261106-184501/process.json

watch -n 5 cat runs/no-listener20-new/batch-progress.json
```

The batch runs its twelve phases sequentially and checks each completed phase's
artifact audit. `comparison.csv` records individual holdout results;
`results.json` reports mean accuracy and sample standard deviation by
configuration. To resume, retain the same output and parameters, add `--resume`,
and use a fresh detached job folder. Completed audited phases are retained.
