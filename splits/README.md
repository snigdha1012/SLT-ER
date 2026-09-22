# Fixed experiment splits

These are the exact ordered splits used by the recorded experiments, copied
byte-for-byte from the original run inputs. Use them for comparisons instead of
creating a new split or shuffling the case lists.

| File | Training cases | Holdout cases | Use |
| --- | ---: | ---: | --- |
| [pilot-seed42.json](pilot-seed42.json) | 100 | 400 | Original pilot and model baselines |
| [train1000-holdout400-seed42.json](train1000-holdout400-seed42.json) | 1,000 | 400 | Continuation and new 1,000-case comparisons |

The extended split preserves the first 100 training cases and all 400 holdouts,
including their order. Each split has one admission per patient and no patient
overlap between training and holdout. Records contain patient IDs, admission IDs,
and pathology labels; they do not contain clinical notes or observations. Holdout
labels are for the evaluator and must not be exposed to the diagnosis agent.

Both splits require the MIMIC-CDM 1.1 archive with SHA-256:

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
