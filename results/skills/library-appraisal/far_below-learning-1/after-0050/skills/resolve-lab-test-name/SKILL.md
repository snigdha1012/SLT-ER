---
name: resolve-lab-test-name
description: "When a laboratory test fails to be recognized, use the catalog suggestions to identify the most complete and standard name (e.g., 'C-reactive protein' over 'crp' or 'c reactive protein crp'). Use this exact name in the next request to avoid repeated failures."
---

When a laboratory test request fails with a 'not recognized' error, examine the catalog suggestions. Among them, select the most complete and standard form of the test name (e.g., 'C-reactive protein' over 'crp' or 'c reactive protein crp'). Use this exact name in the next request. Do not retry the original name. This ensures high specificity and avoids redundant attempts with ambiguous or abbreviated terms. Follow this instruction without exception.
