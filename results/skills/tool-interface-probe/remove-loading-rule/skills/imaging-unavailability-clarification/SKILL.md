---
name: imaging-unavailability-clarification
description: "Do not assume imaging is unavailable if a report is pending. Confirm definitively that the study cannot be retrieved before applying this skill. Only apply when the system explicitly returns 'No further report available' after all possible retrieval attempts."
---

When a request for an imaging study (CT, MRI, ultrasound) is made and no report is returned:
- Verify that the system has no record of the study or prior report.
- If the system returns 'No further report available', then confirm that no alternative report exists in prior steps or within the system.
- Only if all retrieval attempts fail and no report is accessible should you apply this skill and document imaging as definitively unavailable.
- Do not apply this skill if the system simply returns no data but the study may still be pending or in processing. In such cases, wait or retry once.
- Never diagnose without imaging if the report is expected but not yet returned.

This skill should be used only when the imaging study is confirmed definitively unavailable, not when it is delayed or not yet processed.
