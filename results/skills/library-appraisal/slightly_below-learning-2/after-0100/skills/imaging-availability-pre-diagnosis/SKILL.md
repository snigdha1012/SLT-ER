---
name: imaging-availability-pre-diagnosis
description: "Before finalizing a diagnosis based on imaging findings, verify that the imaging report is available and contains diagnostic information. If the result is null or reports 'No further report available,' do not proceed with imaging-based diagnosis. Instead, request the imaging again or confirm with the clinical team that the scan was completed and results are accessible. Apply this rule even when other skills are loaded."
---

Before finalizing a diagnosis that relies on imaging findings (e.g., cholecystitis, diverticulitis), explicitly verify that the imaging report is not null and contains diagnostic information. If the result is missing, returns 'No further report available,' or shows no findings, do not proceed with the diagnosis based on imaging. Instead, request the imaging again or confirm with the clinical team that the scan was performed and results are available. This rule ensures diagnostic safety and prevents conclusions based on absent data. Apply this rule regardless of whether imaging-based skills are loaded. Do not invoke this skill as a tool after loading—use its instructions for internal reasoning only.
