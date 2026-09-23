---
name: clinical-tool-usage
description: "Load before the first clinical tool call. CRITICAL: clinical tools require the mcp__clinical__ prefix (e.g. mcp__clinical__imaging, mcp__clinical__laboratory_tests). Skills are loaded ONLY via the skill tool, never called as tools. Also: avoid duplicate imaging, use lab-name fallback (max 2 attempts per test), stop workup after definitive imaging diagnosis."
---

## Clinical Tool Naming

All clinical tools use the prefix `mcp__clinical__`. Always call them with the full name:
- `mcp__clinical__physical_examination`
- `mcp__clinical__laboratory_tests`
- `mcp__clinical__imaging`

Do not call them without the prefix (e.g., `physical_examination` will error).

## Skills Are Not Tools

Skill names are NOT callable tools. Load skills only via the `skill` tool with the exact skill name. Do not call a skill name directly as a tool — it will return an error. Once a skill is loaded, its instructions persist in context; do not reload it.

## Lab Test Name Fallback Strategy

When a requested lab test returns "Not available or name not recognized":
1. Check the returned `catalog_suggestions` for a plausible alternative name.
2. Try at most one alternative from the suggestions (a name different from the one that already failed).
3. If that also fails, stop retrying that test and proceed to the next diagnostic step (e.g., imaging). Do not loop through multiple suggestions.

**Maximum total attempts per test: 2** (original + one alternative). Re-requesting the exact same test name that already returned "Not available" is a duplicate, not a valid alternative. If the test is unavailable after 2 attempts, accept that it is unavailable and rely on other available data.

## Imaging: One Call Per Region/Modality

Do not re-request the same imaging study (same region + modality) in the same session. Duplicates return "No further report available" and waste a step. If you need additional imaging, request a different region or modality.

**CT Abdomen and CT Pelvis are typically a single study.** If the CT Abdomen report includes pelvic findings (e.g., a "CT PELVIS" section within the same report), the study is already complete. Do NOT request a separate Pelvis CT. The Abdomen CT covers both regions.

## General Efficiency

- Batch related lab tests in a single `mcp__clinical__laboratory_tests` call.
- If the clinical picture strongly suggests a diagnosis and imaging is available, do not delay imaging to exhaust unavailable lab tests.
- CRP may not be available; rely on WBC count and clinical findings when it cannot be obtained.
- Request only labs relevant to the working differential. For example, lipase is not indicated when the presentation is isolated RLQ pain without upper abdominal symptoms.

## Stop Rule: Definitive Imaging Diagnosis

Once imaging provides a **definitive diagnosis that explains the patient's presentation** (e.g., CT showing a clearly abnormal appendix with wall enhancement and periappendiceal stranding in a patient with RLQ pain), the workup is complete:

- Do NOT order further lab tests, even if a prior lab was unavailable.
- Do NOT load additional diagnostic skills for alternative diagnoses.
- Proceed directly to submitting the final answer.

This rule applies only when the imaging finding is both specific to a single diagnosis AND consistent with the clinical picture. It does not apply when imaging is equivocal, non-specific, or shows findings that require further clarification.
