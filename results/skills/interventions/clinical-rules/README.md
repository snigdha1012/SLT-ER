# Frozen clinical-rule interventions

These are manually constructed experimental variants, not new learned versions.
See the [fixed protocol](../../../clinical-rule-interventions.md) and
[exact source versions and hashes](../../../clinical-rule-interventions.json).

| Library | Change |
| --- | --- |
| [150-case intact](case150-intact) | Original v48; shared fresh control |
| [150-case without appendix document](case150-delete-appendix) | One deletion |
| [250-case intact](case250-intact) | Original v85; fresh control |
| [250-case with appendix document restored](case250-restore-appendix) | Exact v48 document added; 13 skills |
| [150-case with earlier pancreatitis document](case150-old-pancreatitis) | Exact v35 document substituted |
| [150-case without mandatory-lab document](case150-delete-lab-gate) | One deletion |
| [150-case with both pancreatitis edits](case150-old-pancreatitis-delete-lab-gate) | Substitution plus deletion |

Each directory contains a complete browsable skill library and its manifest.
Clinical content is preserved exactly for the experiment, not medically endorsed.
