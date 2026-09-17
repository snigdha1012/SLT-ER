# Collaboration review

Reviewed on September 17, 2026. Scope: tracked source, entrypoints, tests,
packaging, dependency snapshots, documentation, local paths, and artifact layout.
This is a research repository ready for small-team development, not a completed
skill-learning system or a portable production deployment.

## Findings and changes

| Finding | Resolution |
| --- | --- |
| README mixed onboarding with successive experimental updates | Replaced with a current capability summary, quickstart, module map, and document index; historical reports retained |
| No contribution instructions or automated checks | Added English contribution guide and CPU/synthetic GitHub Actions workflow |
| Single-run reporting did not hash the actual manifest | All three report entrypoints now use `run_artifacts.read_run`, checking complete audit counts and manifest/summary/timer hashes |
| Assertion-based validation could be disabled by optimized Python | Relevant scripts reject `-O` / `PYTHONOPTIMIZE`; regression tests exercise this failure mode |
| Replay reused old absolute executable/model/toolkit paths | Current-checkout defaults, explicit CLI overrides, dry mode, relocated-weight hash verification, and caller-relative path tests |
| Original serving example specified one host's CUDA directory | CUDA location now supplied by the collaborator's environment |
| Fresh clones lack private inputs and historical runs | Operations guide explicitly separates installation from data provisioning and artifact replay |

The frozen clinical reader, tool behavior, Harness prompts, and scoring module
were not changed. Shared reporting logic was extracted without introducing a
framework or new runtime dependency. The existing package/module boundaries are
sufficient; moving every script into a new abstraction would add unnecessary work.

## Collaboration limits

- The actual training feedback/reflection/update loop is not implemented. Snapshot
  copying alone is not skill learning, frontmatter validation, or write isolation.
- Serving provenance/replay/comparison scripts target the validated six-A6000,
  six-TP1 deployment. Linux `/proc` and NVIDIA tools are operational dependencies.
  Cross-host or different-GPU experiments need explicit validation and labeling.
- Historical audit requires the recorded Git commits and matching frozen reader/
  scorer source. Keep full history available, not only a source ZIP or shallow
  checkout, when auditing real results.
- Partial cases are deliberately not auto-retried. Crash recovery and strict
  process-level deadline enforcement remain areas for future runner work; the
  current Harness deadline is checked through callbacks and SDK request timeouts.
- Frozen diagnosis scoring is conservative; treatment quality is not scored.
- No Git remote or project-wide license is configured. The project owner still
  needs to choose the shared hosting/access model and distribution terms. The
  upstream mapping's MIT attribution is already included.
- Local tests can verify code and synthetic integration. They do not prove that
  a collaborator's GPU/toolkit combination reproduces these measurements.

See [repository hygiene](repository_hygiene.md) for what to delete, retain locally,
and commit. No GPU experiment is required for routine documentation/reporting work.

## Verification completed

- 24 synthetic tests passed in the existing Harness environment and in a fresh
  source-only checkout under a directory containing spaces (Python 3.12).
- Core-only installation passed with the optional Harness test explicitly skipped.
- Wheel build succeeded; packaged laboratory mappings and the upstream license
  were present. All command help entrypoints and shell syntax checks passed.
- All eight historical runs (3,200 sessions) passed full artifact audits again.
  Before/after report-generator outputs were identical for all eight runs; the
  four-model and two-seed comparison reports also matched their committed files.
- English/CJK and personal absolute-path scans found no flagged source/document
  content. Local Markdown links resolved, and ignore rules covered local assets.
- GPU servers remained stopped. Relocation was checked with synthetic tests and
  dry commands; no new GPU evaluation or cross-host GPU equivalence test was run.
- GitHub Actions configuration was added but has not run on a remote service.

Earlier static individual reports were written by older report templates. Their
formatting can differ from today's generator, so regression checks compared the
pre-review and post-review generators on the same artifacts, preserving those
historical documents and all numerical results.
