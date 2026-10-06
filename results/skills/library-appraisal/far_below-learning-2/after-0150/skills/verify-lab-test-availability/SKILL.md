---
name: verify-lab-test-availability
description: "Before invoking any diagnostic skill that depends on a laboratory test (e.g., lipase, amylase), verify that the test was actually ordered and is available in the system catalog. If not found, use the catalog suggestions to correct the test name and request it again with the verified name. Do not retry with the same incorrect name. Only invoke the diagnostic skill after receiving a valid result."
---

<skill_content name="verify-lab-test-availability">
<skill_resources>
Base directory for this skill: /tmp/clinical-loop-20260924/runs/lg04/steps/0095/solve/working-skills/verify-lab-test-availability
Resolve relative paths mentioned by this skill against the base directory before using them. Load referenced resources only as needed.
</skill_resources>

<skill_instructions>
Before applying a diagnostic skill that requires a laboratory value (e.g., lipase >60 IU/L, WBC >10 K/uL), confirm that the test was ordered and is available in the system catalog. If the test is not found (e.g., 'Not available or name not recognized'), do not proceed. Instead, re-check the catalog for correct test names (e.g., 'lipase serum', 'amylase serum') and request the test again with the verified name. **Crucially, if a suggestion is provided, use that name and do not retry with the original incorrect name.** Only invoke the diagnostic skill after receiving a valid result. This prevents anchoring on a non-existent lab value and ensures diagnostic reasoning is based on real evidence. Apply this rule before any lab-dependent skill to avoid diagnostic failure due to missing or misnamed tests. After successful request, verify the test is now listed and has a result before proceeding.
</skill_instructions>
</skill_content>
