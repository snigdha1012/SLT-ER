---
name: imaging-confirmation-with-tool-validation
description: "Use when a clinical diagnosis depends on imaging (e.g., appendicitis, cholecystitis). First verify that a valid imaging report is available and contains definitive findings. If a tool call fails (e.g., 'unknown tool'), retry the call with corrected tool name or confirm availability. Do not proceed with diagnosis until imaging is confirmed and all tools are functional. Now includes fallback logic for tool name standardization."
---

# When a clinical diagnosis depends on imaging (e.g., appendicitis, cholecystitis) and a tool call returns 'unknown tool' or similar error:

- Recognize that the requested tool is not available or unregistered.
- Immediately invoke the `lab-test-name-standardization` skill to resolve naming ambiguity.
- Use the catalog suggestions to identify the correct tool name (e.g., 'imaging-confirmation-with-tool-validation' vs 'tool-verify').
- Retry the original tool call using the corrected name.
- If the tool is still unavailable after correction, explicitly document: 'Tool [original_name] is not available. Diagnostic path cannot proceed without it.'
- Do not proceed with diagnosis or treatment until the tool is successfully called and a valid report is received.
- This skill prevents diagnostic inertia caused by tool instability or naming mismatches.
- Use this skill whenever a tool call fails with 'unknown tool' or 'not available'.
- Always retry with the corrected name after invoking `lab-test-name-standardization`.
- Do not bypass tool validation, even under clinical urgency.
- This skill ensures diagnostic continuity in unstable or ambiguous tool environments.
