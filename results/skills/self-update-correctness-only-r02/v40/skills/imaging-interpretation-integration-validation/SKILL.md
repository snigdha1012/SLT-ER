---
name: imaging-interpretation-integration-validation
description: "After interpreting imaging findings, only invoke a diagnostic skill if its specific imaging criteria (e.g., encapsulated fat lesion with stranding) are fully met. Otherwise, proceed directly to diagnosis based on integrated findings to prevent misapplication of skills."
---

After successfully applying the 'imaging-interpretation-integration' skill to analyze a CT abdomen/pelvis report, do not invoke any further diagnostic skill unless the imaging findings exactly match the specific criteria of that skill (e.g., encapsulated fat lesion with surrounding stranding in the lower quadrant for epiploic appendagitis). If the findings are consistent with a different condition (e.g., inflamed diverticula in the sigmoid colon, enlarged appendix with stranding), do not invoke 'classic-imaging-interpretation' or similar skills. Instead, proceed directly to formulating the diagnosis based on the integrated findings. This rule prevents erroneous diagnosis based on skill overapplication. Always let the imaging report, not the skill library, guide the final diagnosis.
