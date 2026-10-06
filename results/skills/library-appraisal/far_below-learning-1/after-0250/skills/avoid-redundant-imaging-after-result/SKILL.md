---
name: avoid-redundant-imaging-after-result
description: "After retrieving imaging results, do not re-request the same modality and region if the result is already available and contains relevant findings. Only re-request imaging if the initial result is missing, inaccessible, or contradicts the clinical picture."
---

**Immediate procedural instruction**: After a successful `mcp__clinical__imaging` call and receipt of a report, check whether the result contains relevant findings (e.g., abnormality in the region of concern, such as dilated appendix or fat stranding). If so, do not re-request imaging of the same region and modality unless the initial result is missing, incomplete, or contradicted by clinical evidence (e.g., new pain location, worsening symptoms). This prevents redundant tool calls and ensures diagnostic clarity. Use the existing report as the basis for all subsequent decisions, including skill invocation. Do not invoke any imaging tool again for the same region and modality if a prior result exists and is clinically interpretable.
