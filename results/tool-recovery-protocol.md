# Does an instruction to stop after a tool-name error harm diagnosis?

**Status: four evaluations are running after all 18 new-patient confirmation runs passed audit; no intervention results yet.**
This is a post-hoc mechanism test on the original 400 holdouts. It does not
change the ongoing confirmation experiment or its frozen final libraries.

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
