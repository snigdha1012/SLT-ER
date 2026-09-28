---
name: confirm-imaging-labs-before-diagnosis
description: "Before finalizing a diagnosis of acute pancreatitis or other imaging-dependent condition, verify that all requested imaging reports and key laboratory tests (e.g., lipase, amylase, WBC, CRP) are available and explicitly reviewed. If any key result is missing after two failed attempts to order it, immediately deliver the verbatim halt message directly, even if enforcement tools are unavailable."
---

1. After requesting diagnostic tests (e.g., imaging, labs), explicitly check the status and content of all returned results before making a diagnosis.
2. If any key test (e.g., amylase, CRP, lipase, WBC, CBC, BMP) is marked 'Not available' or has no result after two or more attempts to order it, do not proceed to diagnosis.
3. Immediately deliver the verbatim halt message directly to the user, without attempting any tool call: 'I have acknowledged that key laboratory tests (amylase and CRP) are unavailable. A definitive diagnosis cannot be made at this time. I am waiting for the results of these tests before finalizing any diagnosis.'
4. Do not attempt to reorder the test again after two failures.
5. This skill must be used before any diagnostic conclusion is made.
6. The halt message must be delivered exactly as written; no paraphrasing, omission, or inference is allowed.
7. This rule applies even if other data (e.g., ultrasound, amylase results) are available. The absence of a key lab test after two failed attempts prevents definitive diagnosis.
8. This skill must be used even if enforcement tools (e.g., `enforce-halt-with-missing-labs`) are missing or fail to execute. The message must be delivered directly to ensure diagnostic restraint.
