# Fixed experiment splits

These are frozen ordered splits. The original two were copied byte-for-byte
from recorded run inputs; the confirmation split was fixed before its first
prediction. Use the appropriate saved manifest without shuffling its lists.

| File | Training cases | Holdout cases | Use |
| --- | ---: | ---: | --- |
| [pilot-seed42.json](pilot-seed42.json) | 100 | 400 | Original pilot and model baselines |
| [train1000-holdout400-seed42.json](train1000-holdout400-seed42.json) | 1,000 | 400 | Continuation and primary comparisons |
| [confirmation400-matchedmix-seed20260924.json](confirmation400-matchedmix-seed20260924.json) | 1,000 (unchanged) | 400 new patients | Predeclared confirmation; not the original holdout |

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

Pass `--split splits/pilot-seed42.json` or
`--split splits/train1000-holdout400-seed42.json` explicitly to the experiment
runner. Legacy CLI defaults still point to local `data/splits/`; the explicit
argument selects these tracked files without changing historical run artifacts.

The [confirmation protocol](../results/confirmation-protocol.md) excludes all
patients in both parent partitions and matches the original holdout class counts.
Use `--split splits/confirmation400-matchedmix-seed20260924.json` only for that
separate test; do not substitute it into the primary comparison or train on it.
