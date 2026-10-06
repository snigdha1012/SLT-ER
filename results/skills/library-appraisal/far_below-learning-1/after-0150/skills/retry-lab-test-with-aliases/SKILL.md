---
name: retry-lab-test-with-aliases
description: "When a laboratory test fails with 'Not available or name not recognized', first apply `resolve-lab-test-name` to select the canonical test name, then retry using all aliases in the catalog_suggestions list sequentially until success or exhaustion."
---

When a laboratory test request fails with a 'Not available or name not recognized' error, do not retry immediately. First, use the `resolve-lab-test-name` skill to select the most complete and standard name (e.g., 'C-reactive protein' over 'crp' or 'c reactive protein crp'). Then, use `retry-lab-test-with-aliases` to systematically retry the test using every alias suggested in the catalog_suggestions list in sequence. This prevents redundant or redundant attempts and ensures that the most accurate name is tried first. Continue until the test is successfully requested or all suggestions are exhausted. Use this process only when the error persists after standard name correction attempts.
