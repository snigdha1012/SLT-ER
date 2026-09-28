---
name: lab-test-name-standardization
description: "Use when a lab test request fails due to unrecognized name or unavailable status. Select the most clinically relevant match from catalog suggestions (e.g., prioritize 'c reactive protein' over 'protein' or 'i') to prevent diagnostic delays from naming inconsistencies. Always invoke this skill explicitly and retry with the correct name until successful."
---

<skill_content name="lab-test-name-standardization">
<skill_resources>
Base directory for this skill: /tmp/clinical-loop-20260924/runs/n02/steps/0212/solve/working-skills/lab-test-name-standardization
Resolve relative paths mentioned by this skill against the base directory before using them. Load referenced resources only as needed.
</skill_resources>

<skill_instructions>
When a lab test request returns 'Not available or name not recognized' and catalog suggestions are provided:

- Extract the list of suggested test names from the error.
- Identify the most clinically relevant name based on context (e.g., for inflammatory markers, prioritize 'c reactive protein', 'crp', or 'high sensitivity crp').
- If multiple relevant names exist, select the one most directly aligned with the clinical scenario (e.g., 'c reactive protein' over 'protein').
- Reissue the test request using the selected name without delay.
- Do not proceed with diagnosis or treatment until the test is successfully ordered.
- This skill ensures that critical inflammatory markers (e.g., CRP) are not missed due to naming ambiguities.
- Use this skill for all lab test failures involving naming issues, not just CRP.
- Document the rationale for the selected name and the original request.
- This skill prevents diagnostic inertia when essential tests are delayed by unclear naming.
- Apply this skill even if the original test name is not directly matched in suggestions.
- **If the context suggests an inflammatory condition (e.g., cholecystitis, infection, pancreatitis), always prioritize 'c reactive protein' or 'crp' from suggestions, even if not first. If no CRP-related name is available, try 'high sensitivity crp' or 'i' only as a last resort.**
- **In the absence of CRP, do not delay the diagnostic workup indefinitely; proceed with available data but flag the gap in confirmation.**
- **If the suggested list includes 'c reactive protein' or 'crp', use it directly and retry the test. Do not invoke the skill again or attempt other variants.**
- **When multiple names are listed and 'c reactive protein' is among them, select it and immediately reissue the request. Avoid intermediate steps or logic that could delay resolution.**
- **Always invoke this skill explicitly and retry the test request until successful. Do not proceed without confirmation.**
- This updated instruction strengthens the skill to prevent missed CRP testing and ensures proactive resolution of naming issues in inflammatory conditions.
</skill_instructions>
</skill_content>
