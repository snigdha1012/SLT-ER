---
name: resolve-lab-test-name
description: "When a laboratory test fails to be recognized, use the catalog suggestions to identify the most complete and standard name (e.g., 'C-reactive protein' over 'crp' or 'c reactive protein crp'). Use this exact name in the next request to avoid repeated failures. If all suggested aliases fail, stop retrying and proceed with diagnosis using available clinical data."
---

When a laboratory test request fails with a 'not recognized' error, examine the catalog suggestions. Among them, select the most complete and standard form of the test name (e.g., 'C-reactive protein' over 'crp' or 'c reactive protein crp'). Use this exact name in the next request. Do not retry the original name. This ensures high specificity and avoids redundant attempts with ambiguous or abbreviated terms.

If all suggested aliases in the catalog_suggestions list have been tried and the test remains unrecognized, stop all retry attempts. Do not use `retry-lab-test-with-aliases` again. Instead, proceed immediately with diagnosis using the available clinical data (history, physical exam, imaging, and any lab results that were successfully retrieved). This prevents diagnostic paralysis from persistent lab resolution failures and ensures progress even when system-level tool access is limited.
