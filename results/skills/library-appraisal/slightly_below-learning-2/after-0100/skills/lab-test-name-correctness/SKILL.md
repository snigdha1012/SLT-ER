---
name: lab-test-name-correctness
description: "When a lab test request fails due to unrecognized name, use the first suggested name verbatim from the catalog. Do not retry with variations or alternate spellings. Continue until the test succeeds or no suggestions remain. This prevents repeated failures and token waste."
---

When requesting laboratory tests, use the complete and officially recognized name in lowercase (e.g., "c reactive protein" instead of "CRP" or "C reactive protein", "liver function test" instead of "LFTs"). The system may not recognize uppercase or abbreviated versions. If a test call fails, check the 'catalog_suggestions' in the error response and use the next suggested name verbatim. Never retry with variations; use the suggested name exactly as given. If the first suggestion fails, retry with the next suggestion until success or no suggestions remain. Repeat until the test succeeds or all suggestions are exhausted. Use lowercase for all test names to prevent tool call failures. Failure to follow this rule results in diagnostic delays and unnecessary repeated calls. Apply this rule strictly after loading the skill.
