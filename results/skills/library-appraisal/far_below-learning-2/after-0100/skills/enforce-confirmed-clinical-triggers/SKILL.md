---
name: enforce-confirmed-clinical-triggers
description: "Before applying any clinical-sign-dependent diagnostic skill, verify the physical exam explicitly confirms all required signs (e.g., 'positive Murphy's sign', 'tenderness in RUQ'). Do not proceed if any sign is ambiguous, missing, or marked as '___'. Request clarification or re-examination if needed."
---

Before invoking a diagnostic skill that depends on clinical signs (e.g., Murphy's sign, RUQ tenderness), verify the physical examination report explicitly documents all required signs with clear, unambiguous terms. If any sign is missing, incomplete, or described as '___ sign', do not apply the skill. Instead, request clarification or re-perform the exam. This prevents misdiagnosis due to unconfirmed clinical features. Apply this rule before skills like 'recognize-cholecystitis-with-stones' or 'recognize-cholecystitis-perforation-ct'. Do not assume presence of signs from vague or incomplete reports.

After loading a clinical-sign-dependent skill (e.g., 'recognize-cholecystitis-with-stones'), always call 'enforce-confirmed-clinical-triggers' immediately to validate the required clinical findings. Do not invoke the diagnostic skill until this verification is complete and positive. This ensures no diagnostic step proceeds on unconfirmed evidence.
