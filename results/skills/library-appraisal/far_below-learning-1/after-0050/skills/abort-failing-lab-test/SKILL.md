---
name: abort-failing-lab-test
description: "When all suggested aliases for a laboratory test fail, stop retrying and proceed with diagnosis using available clinical and lab data. Use this to prevent infinite loops and tool call waste when lab name resolution is persistently unresolvable."
---

When a laboratory test request fails with 'Not available or name not recognized', and all aliases listed in catalog_suggestions have been tried and also failed, stop attempting to resolve the test. Do not retry with new aliases or repeat attempts. Instead, rely on other available diagnostic evidence (e.g., history, physical exam, imaging, or non-failing lab tests) to guide diagnosis. This prevents unnecessary tool calls and diagnostic delays due to persistent system-level name resolution failures. Use this skill only when all prior lab resolution attempts have failed, including using `resolve-lab-test-name-with-filter` or `resolve-lab-test-name-and-aliases`.
