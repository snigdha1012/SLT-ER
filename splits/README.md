# Fixed experiment splits

These are frozen ordered splits. The original two were copied byte-for-byte
from recorded run inputs; the confirmation split was fixed before its first
prediction. Use the appropriate saved manifest without shuffling its lists.

| File | Training cases | Holdout cases | Use |
| --- | ---: | ---: | --- |
| [pilot-seed42.json](pilot-seed42.json) | 100 | 400 | Original pilot and model baselines |
| [pilot-seed43.json](pilot-seed43.json) | 100 | 400 | Repeated-split pilot, seed 43 |
| [train50-holdout400-seed42.json](train50-holdout400-seed42.json) | 50 | 400 | Nested seed-42 training-size comparison |
| [train150-holdout400-seed42.json](train150-holdout400-seed42.json) | 150 | 400 | Nested seed-42 training-size comparison |
| [train250-holdout400-seed42.json](train250-holdout400-seed42.json) | 250 | 400 | Nested seed-42 training-size comparison |
| [train1000-holdout400-seed42.json](train1000-holdout400-seed42.json) | 1,000 | 400 | Training pool and historical original-holdout comparisons |
| [confirmation400-matchedmix-seed20260924.json](confirmation400-matchedmix-seed20260924.json) | 1,000 (unchanged) | 400 new patients | Current paper main-table evaluation (32K context) |
| [train1000-holdout1400-grouped-seed42.json](train1000-holdout1400-grouped-seed42.json) | 1,000 admissions / 992 patients | 1,400 admissions / 1,391 patients | New full-archive, patient-disjoint grouped split |

The extended split preserves the first 100 training cases and all 400 holdouts,
including their order. The three historical splits have one admission per patient and no patient
overlap between training and holdout. Records contain patient IDs, admission IDs,
and pathology labels; they do not contain clinical notes or observations. Holdout
labels are for the evaluator and must not be exposed to the diagnosis agent.

The three historical splits require the MIMIC-CDM 1.1 archive with SHA-256:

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

## Full-archive grouped split (seed 42)

The archive has 2,400 admissions from 2,383 distinct patients. To retain all
2,400 admissions with exact 1,000/1,400 sizes, the grouped split keeps repeated
admissions in the same partition. No patient or admission crosses partitions.
It is newly sampled and does not preserve the historical training or holdout lists.
Labels do not influence selection. A seeded shuffle of sorted patient groups and
a deterministic subset-sum selection determine membership; the same seed also
determines the saved order within each partition.

Reproduce it using the verified local repack of the dataset:

```bash
.venv-harness/bin/python scripts/evaluation/prepare_grouped_split.py \
  /data/lp29938/skillLearningLoop/data/mimic-cdm.zip \
  --train 1000 --holdout 1400 --seed 42 \
  --output splits/train1000-holdout1400-grouped-seed42.json
```

The file records the actual repacked archive SHA-256
`d9d3be9fde27187936a4c2233a302c599ea0db61340afc04cf35e08e8510db2c`;
all inner-file checksums were verified. Its metadata retains the standard
`train`, `holdout`, `seed`, and `archive_sha256` fields. The speaker/listener
`full_dataset` runner accepts this patient-disjoint admission split with
`--case-scope split`. Historical `validate_split` and `make_split` enforce one
admission per patient and therefore cannot validate or generate this variant;
the new generator provides explicit full-coverage, metadata, and grouping checks.
The old baseline runner additionally hard-codes a 400-case holdout. Do not use
this split with that runner without adapting its policy deliberately.

## Pilot seed 43: 100 training / 400 holdout

`pilot-seed43.json` preserves the exact saved membership and order from
`diagnosis-listeners/runs/pilot100-400-seedgrid-20261030-210437/splits/`.
The 100 training and 400 holdout admissions are patient- and admission-disjoint
within this split. It may overlap the seed-42 split. It records deidentified
patient/admission identifiers and disease labels, without clinical narratives.
Gold labels must remain hidden from the diagnostic speaker and listeners.

For an otherwise configured `diagnosis_listeners.full_dataset` command, select
this split explicitly and use a fresh output directory with these arguments:

```text
--split splits/pilot-seed43.json --case-scope split --seed 43
--output diagnosis-listeners/runs/pilot-seed43-new-run
```

These are additional arguments, not a complete launch command; retain the
required archive, model endpoints, serving records, and learning-policy settings
from the intended experiment. Do not pass a preflight `--limit` when evaluating
the full 100/400 split. Learn only on training cases and freeze the final library
for holdout; do not tune rules on holdout outcomes. Independent training-only and
frozen-holdout repeats require the runner's phase options to be available.

Verify this file using `sha256sum -c SHA256SUMS` from this directory.
Aggregate repeated-split results are in
[results/listener-consensus-seedgrid](../results/listener-consensus-seedgrid/).

## Seed-42 training-size splits: 50, 150, and 250

`train50-holdout400-seed42.json`, `train150-holdout400-seed42.json`, and
`train250-holdout400-seed42.json` take the first 50, 150, and 250 training cases
from the saved `train1000-holdout400-seed42.json` order. These training sets are
nested; the first 100 cases of the larger two preserve the original pilot
training set. All three preserve the exact original 400 pilot holdout cases
and their order. No cases are resampled or shuffled. Each file records the
source split SHA-256, and contains no patient or admission overlap between
training and holdout. The source archive metadata is preserved.

Select the desired file explicitly with `--split` and use a fresh output
directory. These files only define cases; they do not change generation seeds,
model settings, or learning policy. Verify all split hashes with
`(cd splits && sha256sum -c SHA256SUMS)`.
