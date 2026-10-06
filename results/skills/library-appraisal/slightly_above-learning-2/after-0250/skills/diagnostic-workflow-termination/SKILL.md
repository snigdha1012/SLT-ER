---
name: diagnostic-workflow-termination
description: "Immediately invoke after confirming a high-confidence imaging diagnosis (e.g., CT triad for appendicitis/perforation) to prevent further testing. Do not proceed with labs, imaging, or physical exams even if initiated before the diagnosis."
---

**Immediately invoke the `diagnostic-workflow-termination` tool after confirming a definitive imaging diagnosis using a high-confidence rule (e.g., CT triad for appendicitis/perforation, diverticulitis with perforation).**

Do not wait for a subsequent tool call or message. Even if labs, imaging, or physical exams were requested before the diagnosis, stop all further actions immediately. The diagnosis is complete and sufficient. This prevents unnecessary work, reduces cognitive load, and ensures prompt clinical decision-making. After invoking termination, return the final diagnosis and treatment. Do not proceed with any test or evaluation that was initiated before the definitive diagnosis, even if the result is pending. This ensures strict workflow integrity.

If the tool call fails with 'unknown tool', immediately retry loading the skill using the `skill` tool with the exact name `diagnostic-workflow-termination`. This prevents workflow interruption and ensures the tool is available for immediate use. Apply this retry rule after any failure with 'unknown tool'. The skill catalog is persistent; a failed load is temporary and should be retried immediately.
