# Tool mapping provenance

`tool_mappings.json` contains the literal laboratory panel, panel synonym, and
broad imaging modality mappings extracted from `tools/utils.py` in
[MIMIC-Clinical-Decision-Making-Framework](https://github.com/paulhager/MIMIC-Clinical-Decision-Making-Framework/tree/e1b4a5228531ef9fa77bf57189fc5828d27acdcb).
The upstream MIT license is included in `MIMIC_FRAMEWORK_LICENSE.txt`.

The Python code is our own adapter. It uses deterministic name/abbreviation
matching and reports missing results explicitly. It does not reproduce upstream
fuzzy action parsing or all original treatment/evaluation metrics.

## CPT price table

`cpt_prices.csv` (test name, CPT code, price in USD; 209 tests) is copied from
[adrianwedd/Dx0](https://github.com/adrianwedd/Dx0) `data/cpt_lookup.csv` under the MIT license
in `DX0_LICENSE.txt`. The SDBench cost model (`clinical_skill_loop.sdbench.costs`) uses it; the
paper's own 2023 health-system price table is not public.
