---
name: laboratory-tests-name-resolution
description: "When a laboratory test fails with 'Not available or name not recognized' and catalog suggestions are returned, use the first matching suggestion to retry the test. If the first fails, try the next valid suggestion in sequence until one succeeds or all are exhausted. This prevents infinite retries and ensures diagnostic testing proceeds."
---

When a `mcp__clinical__laboratory_tests` tool call returns a status of 'Not available or name not recognized' and a `catalog_suggestions` array is provided, select the first suggestion that matches the intended test (e.g., 'lfts' for LFTs, 'lipase' for lipase). Retry the laboratory test using this corrected name. If the retry fails, use the next suggestion in the array and retry. Continue through all suggestions until one succeeds or all are exhausted. Do not retry the same name more than once. This resolves naming ambiguity in the test catalog and ensures diagnostic testing proceeds without delay. Apply this rule only when the system returns explicit suggestions and the original name was rejected.
