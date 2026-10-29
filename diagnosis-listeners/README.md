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
of speaker, listener, teacher, and reflection models. All three training
listeners use the selected listener model. Every condition starts with an empty
skill library and uses the same pilot split, seed, budgets, and two-case windows:
100 training cases with listeners and learning, then 400 frozen main-agent-only
holdout cases. Configurations run sequentially, reusing the existing services;
the script never starts or stops a model server.

The default six conditions are:

| Configuration | Speaker | Listeners | Teacher | Reflection |
|---|---|---|---|---|
| `s4-l4-t8-r4` | 4B | 4B | 8B | 4B |
| `s4-l4-t4-r4` | 4B | 4B | 4B | 4B |
| `s4-l8-t8-r4` | 4B | 8B | 8B | 4B |
| `s8-l4-t8-r4` | 8B | 4B | 8B | 4B |
| `s4-l4-t8-r8` | 4B | 4B | 8B | 8B |
| `s8-l8-t8-r8` | 8B | 8B | 8B | 8B |

List or preview without contacting servers or running experiments:

```bash
diag_py=/data/lp29938/skillLearningLoop/.venv-harness/bin/python
"$diag_py" scripts/run_agent_matrix.py --list
"$diag_py" scripts/run_agent_matrix.py --dry-run
```

Run the six default conditions as a detached batch on Miata:

```bash
cd /data/lp29938/skillLearningLoop/diagnosis-listeners
diag_py=/data/lp29938/skillLearningLoop/.venv-harness/bin/python
matrix_tag=matrix-$(TZ=America/Chicago date +%Y%m%d-%H%M%S)
"$diag_py" scripts/run_detached.py "$PWD/runs/job-$matrix_tag" \
  "$diag_py" scripts/run_agent_matrix.py --output "$PWD/runs/$matrix_tag"
```

Select conditions with `--configs s4-l4-t8-r4 s8-l8-t8-r8`, or use `--all`
for all 16 assignments. Each condition is a separate 500-case experiment, so
the default batch contains 3,000 case evaluations and the full matrix 8,000.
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

## Windowed 4B student with an 8B teacher on Miata

The optional window protocol matches these model roles:

| Role | Model | Endpoint | Work per training window |
|---|---|---|---|
| Speakers (main agents) | Qwen3-4B | `http://127.0.0.1:20977/v1` | One independent case session per window member |
| Listeners | Qwen3-4B | `http://127.0.0.1:20977/v1` | Three independent sessions per case |
| Teacher | Qwen3-8B | `http://127.0.0.1:8108/v1` | One advice-only session covering every case |
| Student reflection | Qwen3-4B | `http://127.0.0.1:20977/v1` | One session assessing advice and submitting skill rules |

All cases inside a window share a frozen skill snapshot. Only after every speaker
and listener finishes do the teacher and student see the window's gold labels,
answers, and observations. The teacher has no tools and can return only one
`advice` field. The student must assess that advice and propose one to four rules,
and may submit multiple rules for the same gold class. Publication validates
classes, nonempty instructions/rationales, evidence existence, and at least one
cited case with matching gold. Only validated student rules enter the bounded
library, which the next window receives. This checks provenance and output
structure, not medical validity. Evaluation remains frozen and invokes neither
teacher nor reflection. The 400 holdout cases run only the speaker/main agent;
listeners and consensus are not scheduled. The training cases retain all three
listeners and the teacher/student learning windows.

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
server environment is not required. `--window-context-chars` bounds serialized reflection input
and fails visibly if a window is too large; smaller windows may be required.

Window artifacts are stored in `windows/00000/`, including frozen skills,
gold-labeled inputs, teacher advice, the student's advice assessment/submission,
and the committed rules. Teacher HTTP logs are isolated under `teacher/requests/`;
4B request logs remain under `requests/`.

The student prompt gives concrete allowed classes and an example drawn from the
current window. Its vLLM JSON schema constrains output structure, disease classes,
and evidence IDs to the current window's allowed values. Multiple rules may share
a disease class. Invalid student JSON, class names, or citations receive up to two
repair turns within the same reflection session. Each response and validation
error is preserved in `student-attempt-*.json`; only a fully validated submission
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
the entire text. No observation text is truncated. Before every teacher/student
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

For this longer protocol the skill library retains the latest 12 evidence-linked
rules. Evicted rules remain in case update records. Compact prompts omit old rule
provenance and ask for concise interpretations. The generation budget is 1,024
tokens per request, up to eight continuation rounds, with two quotation repairs.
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
the `qwen3` reasoning parser and `hermes` tool-call parser. Thinking remains
disabled by the chat-template default and by experiment requests; configuring
a reasoning parser does not by itself enable thinking.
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
updates occur after each two-case training window. The existing 12-rule cap
is preserved. Evaluation is still exactly 100 training + 400 main-agent-only
holdout cases from `pilot-seed42.json`, with frozen holdout skills.

Run from this repository with the harness Python:

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_same_prefix_miata.py --configs s4-l4-t8-r4
```

That command runs three separate conditions for the original model assignment.
Use `--configs s8-l8-t8-r4` for the highest-scoring previous assignment, or
`--all` for all 16 assignments at each prefix (48 independent runs).
Omitting `--configs`/`--all` uses the existing six matrix presets (18 runs).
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

`scripts/run_selected_retention_miata.py` runs exactly these nine conditions,
sequentially, without starting or stopping model servers:

| Prefix condition | Configurations (execution order) |
| --- | --- |
| Mixed 25/50/75 | `s8-l8-t8-r4`, `s8-l4-t8-r4`, `s8-l8-t4-r8` |
| All 25% | `s8-l8-t4-r4`, `s8-l8-t8-r8` |
| All 50% | `s8-l4-t4-r8`, `s8-l4-t8-r4` |
| All 75% | `s8-l8-t8-r8`, `s8-l8-t8-r4` |

The default retained-rule cap is **120**. Each condition starts with empty skills
and generates its own rules during the same ordered 100 training cases; the cap
is a maximum, not 120 preloaded rules. The final library is frozen for the 400
main-agent-only holdout cases. Gold-supervised two-case windows, latest-rule
retention, inference budgets, seed 42 and model-role assignments match the
previous protocol. Existing GPU 6/8B and GPU 7/4B endpoints are verified and reused.
No previous experiment or model folders are removed.

```bash
/data/lp29938/skillLearningLoop/.venv-harness/bin/python scripts/run_selected_retention_miata.py --max-skills 120 --output runs/selected-rules120-pilot
```

This runs nine independent 500-case conditions, or 4,500 case evaluations total.
For a preview, add `--dry-run`; it creates no output directories and does not
contact model services. To resume, use identical arguments plus `--resume`.
Changing `--max-skills` selects a different cap for a fresh batch; the ordinary
matrix launcher also accepts this option and retains its default of 12.

The output contains `mixed`, `prefix-25`, `prefix-50` and `prefix-75` directories,
each with its own matrix progress, model service records, per-configuration
experiment artifacts, logs and reports. A top-level `comparison.csv` is refreshed
at group boundaries and records the configured cap and actual final active rule
count, which can be below the cap if fewer rules were published. The top-level
`progress.json` likewise counts configurations completed at group boundaries;
use the active group's matrix file for live within-group progress.

```bash
watch -n 5 cat runs/selected-rules120-pilot/progress.json
watch -n 5 cat runs/selected-rules120-pilot/mixed/matrix-progress.json
```

Run in a persistent terminal session, or use the existing `scripts/run_detached.py`
launcher with a fresh job directory when a detached process is desired.
