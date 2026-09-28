---
name: lab-test-name-resolution
description: "Use when a lab test request fails with 'Not available or name not recognized' and catalog suggestions are provided. Select the most clinically relevant match from the suggestions (e.g., prioritize 'c reactive protein' over 'protein' or 'i'), then retry the test request with the corrected name. Do not invoke other skills unless the test remains unavailable after correction."
---

### When a lab test request returns 'Not available or name not recognized' and catalog suggestions are provided:

- Extract the list of suggested test names from the error response.
- Identify the most clinically relevant name based on context (e.g., prioritize 'c reactive protein' for systemic inflammation).
- If 'c reactive protein' or 'crp' is among the suggestions, select it immediately and retry the test request.
- If no inflammatory marker is available, try 'high sensitivity crp' only as a last resort.
- Do not proceed with diagnosis or treatment until the test is successfully ordered.
- This skill ensures that critical inflammatory markers are not missed due to naming ambiguities.
- Use this skill for all lab test failures involving naming issues, not just CRP.
- Document the rationale for the selected name and the original request.
- **Do not invoke imaging-related or diagnostic skills until the lab test is successfully resolved.**
- This skill prevents diagnostic inertia when essential tests are delayed by unclear naming.
