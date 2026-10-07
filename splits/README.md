# Fixed experiment splits

These are frozen ordered splits. The original two were copied byte-for-byte
from recorded run inputs; the confirmation split was fixed before its first
prediction. Use the appropriate saved manifest without shuffling its lists.

| File | Training cases | Holdout cases | Use |
| --- | ---: | ---: | --- |
| [pilot-seed42.json](pilot-seed42.json) | 100 | 400 | Original pilot and model baselines |
| [train1000-holdout400-seed42.json](train1000-holdout400-seed42.json) | 1,000 | 400 | Training pool and historical original-holdout comparisons |
| [confirmation400-matchedmix-seed20260924.json](confirmation400-matchedmix-seed20260924.json) | 1,000 (unchanged) | 400 new patients | Current paper main-table evaluation (32K context) |

The extended split preserves the first 100 training cases and all 400 holdouts,
including their order. Each split has one admission per patient and no patient
overlap between training and holdout. Records contain patient IDs, admission IDs,
and pathology labels; they do not contain clinical notes or observations. Holdout
labels are for the evaluator and must not be exposed to the diagnosis agent.

All splits require the MIMIC-CDM 1.1 archive with SHA-256:

```text
c55ad01aaf9d424a582c404687730614a78a0f4155a5889b3c7108fab5fe038b
```

Obtain the archive separately with the required data access. Verify the split
files from the repository root:

```bash
(cd splits && sha256sum -c SHA256SUMS)
```

For the current paper main table, follow the
[main run instructions](../README.md#run-clinical-experiments): learn on the first
250 training cases in `train1000-holdout400-seed42.json`, then evaluate the frozen
library with `--split splits/confirmation400-matchedmix-seed20260924.json`,
`--partition holdout`, and `--config configs/diagnosis-32k-probe.toml`.
The training pool is unchanged; confirmation patients are evaluation-only.

The [confirmation protocol](../results/confirmation-protocol.md) excludes all
patients in both original partitions and matches the original holdout class counts.
The original holdout remains necessary for historical results and learning curves;
see the [original-holdout instructions](../README.md#appendix-original-holdout-instructions).
Do not relabel those results as confirmation evaluations.

Always pass `--split` explicitly. Legacy CLI defaults still point to local
`data/splits/`; an explicit argument selects the tracked file without changing
historical run artifacts.
