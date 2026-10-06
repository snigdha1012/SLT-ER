---
name: improve-crp-test-robustness
description: "Before requesting CRP or any lab test, prioritize 'crp' first. If rejected, try 'c reactive protein' or 'high sensitivity crp'. Do not attempt unrelated names like 'wbc' or 'i' unless suggested. Use this to reduce redundant attempts and improve efficiency."
---

Before requesting a laboratory test:
1. If the requested name is not recognized, immediately try the most commonly accepted variant:
   - For CRP: try 'crp' first, then 'c reactive protein', then 'high sensitivity crp'.
   - For other tests: consult the `catalog_suggestions` and prioritize the most likely valid name.
2. Do not attempt unrelated names (e.g., 'i', 'wbc') unless explicitly listed in the catalog.
3. If all attempts fail, abandon the request and proceed with other diagnostic steps.

This prevents unnecessary retries and ensures robustness for high-frequency tests like CRP. Use only when initiating new lab requests for diagnostic evaluation, not for confirmatory or routine monitoring.
