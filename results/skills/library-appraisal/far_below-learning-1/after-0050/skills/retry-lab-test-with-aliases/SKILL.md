---
name: retry-lab-test-with-aliases
description: "When a laboratory test fails with 'Not available or name not recognized', retry the request using every alias suggested in the catalog until one succeeds, even if the standard name was already tried. Use all suggestions in the catalog_suggestions list as test names in sequence."
---

When a laboratory test request fails with a 'Not available or name not recognized' error, do not stop after trying the standard name. Instead, retrieve the list of catalog suggestions (catalog_suggestions) and systematically retry the test using each suggested name in sequence. Do not skip any alias. This ensures that common test names like CRP are not missed due to system-level name mapping failures. Continue until the test is successfully requested or all suggestions are exhausted. This process is necessary when standard name resolution fails, even after following 'resolve-lab-test-name'. Use this skill only when the error persists after standard name correction attempts.
