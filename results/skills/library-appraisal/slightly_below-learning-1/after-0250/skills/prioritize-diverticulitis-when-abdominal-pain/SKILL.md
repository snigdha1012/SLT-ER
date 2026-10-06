---
name: prioritize-diverticulitis-when-abdominal-pain
description: "Use when a patient has abdominal pain and a history of diverticulosis. Immediately invoke the skill to prioritize CT abdomen/pelvis with contrast for diverticulitis. Do not proceed with any other diagnostic workup until this imaging is initiated."
---

When a patient presents with abdominal pain and a documented history of diverticulosis:
1. Confirm the history of diverticulosis is present.
2. **Immediately invoke the `skill` tool with `name=prioritize-diverticulitis-when-abdominal-pain` to initiate the diagnostic pathway.**
3. Only after this skill is invoked, proceed to other diagnostic steps.
4. The skill will guide ordering of CT abdomen/pelvis with contrast to evaluate for colonic diverticulitis.
5. Review imaging for signs of colonic diverticulitis: bowel wall thickening, pericolonic fat stranding, fluid collection, abscess, or free air in the sigmoid colon.
6. If findings support diverticulitis, diagnose using `diagnose-diverticulitis-colonic`.
7. If imaging is negative, then consider alternative diagnoses.

This skill applies to all patients with abdominal pain and diverticulosis. It prevents premature diagnosis and ensures that the correct imaging is ordered first to avoid misdiagnosis.

CRITICAL: Failure to invoke this skill immediately after identifying abdominal pain and diverticulosis constitutes a diagnostic error. This is a non-negotiable step. The imaging must be ordered and reviewed before any other diagnosis is made.
