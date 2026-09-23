---
name: standardize-lab-test-names
description: "When a lab test name is provided, normalize it to a standard format using common aliases (e.g., 'CRP' \u2192 'C-reactive protein', 'LFT' \u2192 'Liver function tests'). Call this skill before making any laboratory test request to avoid redundant or failed calls due to name mismatches."
---

If a laboratory test name is requested, check if it matches a known alias for a standard test:\n- 'CRP' → 'C-reactive protein'\n- 'LFT' → 'Liver function tests'\n- 'BUN' → 'Urea nitrogen'\n- 'SGOT' → 'AST'\n- 'SGPT' → 'ALT'\n- 'TSH' → 'Thyroid-stimulating hormone'\n\nIf a match is found, replace the requested name with the standard form before issuing the test request. If no match exists, proceed with the original name. This prevents unnecessary failed calls and reduces redundant requests. Apply this skill before using `mcp__clinical__laboratory_tests` to improve efficiency and reliability of test ordering. Do not apply this skill if the test name is already in standard form or if the test is not in the known list of aliases.
