# Foundation research — 2026-09-17

## Conclusions

The dataset is usable without rebuilding MIMIC-CDM. Patient-disjoint sampling is
possible from the supplied ZIP. DeepSeek Harness has the necessary skill discovery
and reload machinery, but the experiment must own feedback, revision acceptance,
checkpointing, and isolation. vLLM is the first serving candidate; exact A6000
compatibility is still an execution test, not an established result.

## Local dataset findings

The archive SHA-256 is
`c55ad01aaf9d424a582c404687730614a78a0f4155a5889b3c7108fab5fe038b`.
All 12 entries in its `SHA256SUMS.txt` pass. No extraction is required.

| Table | Rows | Intended role |
| --- | ---: | --- |
| history_of_present_illness.csv | 2,400 | Initial case observation |
| physical_examination.csv | 2,400 | Tool-returned observation |
| laboratory_tests.csv | 138,788 | Tool-returned observation |
| microbiology.csv | 4,403 | Tool-returned observation |
| radiology_reports.csv | 5,960 | Tool-returned observation |
| lab_test_mapping.csv | 1,209 | Test-name/ID lookup |
| discharge_diagnosis.csv | 2,400 | Hidden scoring data |
| icd_diagnosis.csv | 17,357 | Hidden scoring data |
| discharge_procedures.csv | 2,122 | Hidden scoring data |
| icd_procedures.csv | 2,917 | Hidden scoring data |

`pathology_ids.json` assigns all 2,400 admissions to four disjoint cohorts:
appendicitis 957, cholecystitis 648, pancreatitis 538, diverticulitis 257.
These cohort labels can support an initial four-class diagnosis metric. That
metric alone is not a reproduction of the original clinical decision-making
evaluation, which includes information gathering and treatment decisions.

There is no explicit `subject_id` column in the release. The official
[MIMIC radiology schema](https://mimic.mit.edu/docs/iv/modules/note/radiology.html)
defines `note_id` as `subject_id-note_type-note_seq`. All 5,960 local note IDs
follow that pattern, every admission maps to exactly one subject, and the index
contains 2,383 distinct patients. Splitting admissions independently would risk
patient leakage. The implementation rejects malformed, conflicting, or missing
patient mappings rather than substituting admission IDs.

The initial seed-42 pilot uses one random admission per patient, followed by
uniform patient sampling. Seventeen additional admissions are excluded by this
policy. Of 2,383 eligible patients, 500 are selected and 1,883 remain unused.

| Cohort | Train | Holdout |
| --- | ---: | ---: |
| Appendicitis | 31 | 178 |
| Cholecystitis | 29 | 81 |
| Pancreatitis | 26 | 95 |
| Diverticulitis | 14 | 46 |
| Total | 100 | 400 |

This is an unstratified pilot, so report class counts and macro-averaged results
alongside overall accuracy. Fix the split before examining any model outcomes.
The ZIP lacks the original event timestamps in several derived tables; do not
invent temporal ordering or assume every observation was available at admission.

The upstream [conversion code](https://github.com/paulhager/MIMIC-Clinical-Decision-Making-Dataset/blob/4d33f98b30491152c9432986afb356b6991ce51f/ConvertPhysionet.py)
combines observations and discharge-derived answers in the same case dictionary.
We should use its field mapping as a reference, while keeping model-visible
observations and evaluator-only answers in separate interfaces. Our initial
reader only produces metadata; it does not yet implement clinical tools.

## DeepSeek Harness: how skills actually change

Inspected repository revision:
`ddefc45fbc7f8e46dd73185e68295696d1297887`.
The checkout declares `0.1.6-alpha.2`; it is a developer preview. Pin the
eventually tested runtime and adapter versions together.

The [filesystem skill provider](https://github.com/deepseek-ai/deepseek-harness/blob/ddefc45fbc7f8e46dd73185e68295696d1297887/packages/skill/skill-filesystem/README.md)
discovers `<root>/<name>/SKILL.md` or `<root>/<name>.md`. Frontmatter requires a
kebab-case `name` and a `description`. Discovery is one level deep. By default,
it includes project and user roots, which would contaminate an experiment if the
researcher's personal skills were visible. Set `includeDefaultRoots: false` and
provide only the current condition's `customSkillDirs`; inspect the complete
composition for other skill providers too.

The provider reads the body again on every skill load. First-party `write` and
`edit` tools invalidate relevant catalog entries synchronously. External file
changes use a watcher. A body edit does not replace an earlier tool result already
in the conversation. Start the next case in a new session, after persisting and
validating the revised library. This behavior was checked in the provider's
`load`, `roots`, and `observeHostMutation` implementation; it has not been exercised
in a live model run here.

The [skill tool](https://github.com/deepseek-ai/deepseek-harness/blob/ddefc45fbc7f8e46dd73185e68295696d1297887/packages/skill/tool-skill/README.md)
publishes names and descriptions, then loads full instructions on demand. A
library existing on disk does not prove that a model used it. Record catalog
contents, skill loads, file edits, and the snapshot hash in each case trace.
No feedback optimizer is supplied by these components: our controller must request
reflection and revisions, enforce the update budget, and choose what persists.

The [Python SDK](https://github.com/deepseek-ai/deepseek-harness/blob/ddefc45fbc7f8e46dd73185e68295696d1297887/python/sdk/README.md)
is a subprocess JSON-RPC client with a bundled runtime. Prefer this integration
over parsing terminal output. It requires an explicit Harness home. Reusing a
session ID resumes durable conversation state; use a fresh ID and isolated home
for each case. Reflection may continue the training case's session before it is
discarded. The minimal SDK profile omits the filesystem skill stack, so it needs
an explicit composition rather than an assumption that skills are enabled.

For a local Qwen server, the [pi-ai adapter](https://github.com/deepseek-ai/deepseek-harness/blob/ddefc45fbc7f8e46dd73185e68295696d1297887/packages/llm/llm-pi-ai/README.md)
supports a custom provider route with `api: openai-completions`, `baseURL`, and an
explicit model catalog. `DeepSeekHarness.base_url` overrides the DeepSeek route's
environment setting; it is not a universal switch for arbitrary providers. Use a
dedicated `local-qwen` route. Validate reasoning effort translation, sampling
fields, tool argument parsing, and reasoning replay with synthetic requests before
using cases. Do not assume a generic compatible endpoint preserves all semantics.

Isolation needs more than a new session. The [filesystem sandbox](https://github.com/deepseek-ai/deepseek-harness/blob/ddefc45fbc7f8e46dd73185e68295696d1297887/packages/fs/fs-sandbox/README.md)
limits mutations but leaves reads unconfined. A workspace directory and read-only
mode therefore do not prevent answer leakage. A clinical profile must remove
unrestricted host file/shell access or run in an OS-isolated environment exposing
only the current case's observations and current skill tree. Never mount the
dataset ZIP, split manifest, previous homes, or historical traces inside it.

## Inference and hardware

Local inspection found eight RTX A6000 cards, each 49,140 MiB, compute capability
8.6, with driver 570.133.20. The user's allocation is **six GPUs maximum**. Device
selection stays explicit. No GPU job was launched in this foundation phase.
Current Python has torch 2.7.0 and transformers 4.46.3; neither vLLM nor SGLang is
installed in that interpreter. Source Harness requires Node `^22.19.0 || >=24`,
while the active Node is 20.17.0. The bundled Python runtime offers a separate
installation route without relying on system Node.

The official [Qwen checkpoint](https://huggingface.co/Qwen/Qwen3.8-27B-FP8)
exists. The inspected revision is
`017b9c7af6b5689d5dd426a76e0bc077eb5ca20a`. Its configuration declares
`Qwen3_5ForConditionalGeneration`, `qwen3_5`, BF16 non-quantized components,
and 128-by-128 FP8 weight blocks. Thinking is enabled by default. Pin the
checkpoint revision and generation settings; do not silently swap in unofficial
quantizations. The full-precision official model is a possible fallback, subject
to a separately recorded decision and memory test.

| Candidate | Initial decision |
| --- | --- |
| vLLM | First candidate: local compatible API and documented Ampere FP8 fallback |
| SGLang | Alternative if vLLM model/kernel tests fail; no installation tested here |
| Transformers | Useful for model inspection, but not the first experiment server |

[vLLM's FP8 documentation](https://docs.vllm.ai/en/latest/features/quantization/llm_compressor/fp8/)
distinguishes native W8A8 on newer GPUs from weight-only W8A16 Marlin execution on
Ampere. Consequently, “A6000 has no native FP8 arithmetic” does not mean an
official FP8 checkpoint cannot load. It also does not guarantee this model's
complete hybrid-attention stack works. Check the selected kernels in startup logs.

The [vLLM Qwen recipe](https://recipes.vllm.ai/Qwen/Qwen3.8-27B)
uses `qwen3` reasoning and `qwen3_xml` tool parsing on its CUDA examples, and calls
for a recent Transformers processor. Its measured hardware examples are not
A6000 validation. Our launch template starts at 16K context, one sequence,
BF16 activations, automatic KV dtype, eager mode, and text-only loading. These
are conservative test settings, not measured optimal settings. The roughly 27 GB
of FP8 weights is only a rough lower-order estimate: other weights, KV/recurrent
state, temporary buffers, and runtime overhead also consume memory.

The [SGLang model cookbook](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen3.8-27B)
provides another official deployment reference. Keep engine dependencies in their
own environment and pin a tested build after smoke testing. Do not upgrade the
shared Python environment or driver as part of scaffolding.

Start with one selected GPU; use TP2 if needed. The model has four KV heads, so
TP6 is not an appropriate default. If TP2 works, three independent two-GPU
replicas are a possible use of the six-card allocation. Learning within one
condition remains sequential; parallelize independent conditions or frozen
evaluation cases only after the single-worker path is correct.

## Verification status

Verified locally: archive structure/checksums, patient mapping, saved split,
editable package installation, synthetic foundation tests, and launch command
construction. Verified by source inspection: Harness skill reload, provider
configuration, session persistence, and read-isolation limitations.

Not yet verified: model loading or throughput on A6000, a concrete serving
dependency lock, tool/reasoning round trips, executable Harness composition,
clinical observation tools, evaluator equivalence, or learning effectiveness.
