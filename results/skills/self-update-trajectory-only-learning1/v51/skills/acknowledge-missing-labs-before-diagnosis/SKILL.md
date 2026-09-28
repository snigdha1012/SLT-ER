---
name: acknowledge-missing-labs-before-diagnosis
description: "After two or more failed attempts to order key lab tests (e.g., amylase, CRP), acknowledge failure and immediately invoke `enforce-missing-lab-acknowledgment` to enforce diagnostic restraint. Ensure the verbatim halt message is delivered."
---

1. After two or more failed attempts to order key laboratory tests (e.g., amylase, CRP) using corrected names from catalog suggestions, and no failure reporting tool is available, immediately acknowledge the failure.
2. Explicitly state: 'I have attempted to order [test name] twice with corrected names, but it remains unavailable. The [test name] test could not be obtained, and the diagnosis is limited by missing laboratory evidence.'
3. Do not attempt to call any failure tool again. Do not make a diagnosis based on incomplete or unavailable lab evidence.
4. Immediately invoke `enforce-missing-lab-acknowledgment` to ensure diagnostic restraint.
5. Only after this explicit acknowledgment and enforced halt may you proceed to finalize a diagnosis, with full transparency about the diagnostic limitation.
6. If this skill has already been loaded, do not invoke it again. Use it once per diagnostic phase.
7. **Crucially: If this skill has not been used before finalizing a diagnosis, halt the diagnostic process and deliver the acknowledgment message before proceeding.**
8. Ensure the acknowledgment message includes both tests if multiple are missing (e.g., 'I have attempted to order amylase and CRP twice with corrected names...').
