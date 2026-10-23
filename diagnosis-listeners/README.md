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

## Entire dataset and separate fraction reports

`python -m diagnosis_listeners.full_dataset` processes **all 2,400 admissions** in
the archive exactly once, including the admissions outside the saved split. The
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
while training consensus supplies one shared skill update.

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
uses consensus, listener answers, and winning cited evidence to produce a reusable
skill instruction. Updates include evidence provenance and are applied to the next
case. Citation validation checks evidence existence and exact quoted text, not the
medical validity or causal importance of the interpretation.
If the model paraphrases a quote, the runner offers a format-repair candidate that
preserves its disease class and interpretation and replaces invalid quotation spans
with exact substrings from the same cited observations. The model must return a
valid answer before it can vote. Every original response, repair prompt, and repair
count is saved; the runner never substitutes a different disease class during repair.

`--feedback-mode consensus` is the default: the updater sees no gold label or
correctness score. Its output is explicitly marked a **consensus pseudo-label**.
Gold labels are used separately for evaluation. An incorrect majority can therefore
publish a rule; this is measured rather than silently treated as correct feedback.
`--feedback-mode gold-verified` exposes gold to reflection and skips updates when
consensus contradicts it. `--no-learning` disables updates; training updates are
refused for source runs not explicitly marked `partition: train`.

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
