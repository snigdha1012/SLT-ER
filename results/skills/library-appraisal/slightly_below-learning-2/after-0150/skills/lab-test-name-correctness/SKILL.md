---
name: lab-test-name-correctness
description: "After a failed laboratory test request due to unrecognized name, use the first suggested name verbatim from the catalog. Do not retry with variations. Apply this skill immediately after failure and before any retry."
---

When a laboratory test request fails due to unrecognized name, immediately load the 'lab-test-name-correctness' skill and use the first suggested name verbatim from the 'catalog_suggestions' in the error response. Do not retry with variations, uppercase, or alternate spellings. Continue to use only the suggested name until the test succeeds or no suggestions remain. This prevents unnecessary tool calls, reduces token waste, and ensures diagnostic progress without delay. Apply this rule after every failed test request, regardless of the test type, and do not proceed with diagnosis without a working test result. Use lowercase for all test names as per system requirements.
