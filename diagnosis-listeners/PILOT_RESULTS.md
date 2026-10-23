# Miata GPU 7 pilot results

Run: `runs/four-class-pilot-v3`. Qwen3-4B, three independent listener sessions
executed sequentially on one loopback vLLM endpoint. Four training cases, one per
benchmark class. Fresh source trajectories each contained four complete clinical
tool rounds, giving exact 25%, 50%, and 75% checkpoints. Source final answers were
withheld from listeners. Skills carried forward between cases and stayed frozen
within each case. Gold labels were used for evaluation, never for consensus-only
reflection.

| Case | Gold class | Source answer | 25% listener | 50% listener | 75% listener | Consensus | Correct |
|---|---|---|---|---|---|---|---|
| 0000 | appendicitis | appendicitis | diverticulitis | appendicitis | appendicitis | appendicitis (2/3) | yes |
| 0001 | cholecystitis | cholecystitis | cholecystitis | cholecystitis | cholecystitis | cholecystitis (3/3) | yes |
| 0019 | pancreatitis | cholecystitis | cholecystitis | cholecystitis | cholecystitis | cholecystitis (3/3) | no |
| 0030 | diverticulitis | diverticulitis | diverticulitis | diverticulitis | diverticulitis | diverticulitis (3/3) | yes |

- Consensus correctness: 3/4 (75%).
- Listener correctness at 25% / 50% / 75%: 2/4 / 3/4 / 3/4.
- Agreement with source at 25% / 50% / 75%: 3/4 / 4/4 / 4/4.
- All 12 listeners returned final answers with valid evidence IDs and exact source
  quotes, including logged quote-format repairs. Interpretation entailment was not
  automatically verified.
- Four evidence-linked skill rules were published. One came from a wrong unanimous
  consensus. This is an observed limitation of consensus pseudo-labels.
- Eight correct-listener evidence records were exported for posthoc review only.
- Twelve workflow tests passed. Artifact audit passed for all four cases and all
  twelve listeners, including prefix isolation, frozen and carried-forward skills,
  citation provenance, vote recomputation, and all 54 completed request intervals.
- One interrupted transport request has unverified timing. The terminal runner
  and idle service were inspected before explicit resume. Completed cases and
  their exact skills were reused; the partial source directory was retained.

Detailed local artifacts: `results.md`, `evidence.md`, `correct-evidence.json`,
`audit.json`, `manifest.json`, `resume-manifest.json`, and versioned skill libraries
inside the run directory. GPU process identity and package versions are in
`runs/serving-gpu7-attempt3/runtime-verified.json`.

These are functional pilot results on selected training cases. They do not measure
held-out improvement from the updated skills. Earlier development attempts remain
in separate run directories and are not independent evaluation repetitions.
