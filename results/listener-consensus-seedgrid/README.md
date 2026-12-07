# Repeated-split speaker/listener pilot

Source batch: `diagnosis-listeners/runs/pilot100-400-seedgrid-20261030-210437`.
Four configurations (`s4-l4-t8`, `s4-l8-t8`, `s8-l4-t8`, `s8-l8-t8`) each
learn once on 100 training cases for split/training seeds 42 and 43. Each learned
library is frozen for two 400-case holdout evaluations with request-level
inference seeds 0 and 1. The two inference repeats share patients and library.

The teacher gives advice and proposes updates in one conversation; the active
cap is 40, with up to ten rules per disease class. Evidence-linked candidates
are consolidated and selected for support, applicability, and diversity.
Holdout runs use only the speaker and perform no learning. Model weights stay
fixed. This protocol differs from the earlier reflection/FIFO experiments.

- `comparison.csv`: all sixteen holdout evaluations, with skill hashes and
  repository-relative paths to the original local run artifacts.
- `summary.csv`: means/sample SDs over four evaluations per configuration and
  exact active-library counts for both split/training seeds.
- The exact seed-43 split is retained in the source batch; it is not included
  in this aggregate-only publication.

Repeated evaluations are not independent patient samples. Standard deviations
are descriptive, not confidence intervals. The results do not isolate the
effect of the revised learning policy or establish configuration superiority.
Only aggregate results and provenance hashes are included here; no patient
or admission identifiers, case labels, or clinical narratives are published.
