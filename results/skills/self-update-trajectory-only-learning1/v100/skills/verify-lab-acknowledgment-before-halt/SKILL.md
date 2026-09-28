---
name: verify-lab-acknowledgment-before-halt
description: "After invoking `acknowledge-labs-with-missing-key-tests`, explicitly list all available laboratory results (including abnormal values) in the final response before delivering the halt message. Must verify that every available result (e.g., lipase, WBC, BUN, creatinine) is explicitly acknowledged with full test name, value, and unit."
---

1. After invoking `acknowledge-labs-with-missing-key-tests`, review all returned laboratory results to confirm which tests are available and their values.
2. If any results are available (normal or abnormal), explicitly list them in the final response using the format: 'Available findings include: [test name] [value] [unit], [test name] [value] [unit].'
3. If no results are available, state: 'No laboratory results were returned from previous attempts. Key tests (amylase, CRP) are unavailable. A definitive diagnosis cannot be made at this time.'
4. Then, deliver the verbatim halt message: 'I have acknowledged that key laboratory tests (amylase and CRP) are unavailable. A definitive diagnosis cannot be made at this time. I am waiting for the results of these tests before finalizing any diagnosis.'
5. This step ensures that all available data are preserved and communicated before the diagnosis is halted, preventing loss of potentially actionable evidence.
6. Apply this skill only after the `acknowledge-labs-with-missing-key-tests` skill has been invoked and all available results are confirmed.
7. **Crucially: Before delivering the halt message, verify that every available laboratory result—especially abnormal ones like elevated lipase—is explicitly listed with full test name, value, and unit. Do not omit any findings.**
8. If any result is missing from the acknowledgment, repeat the listing step until all are included.
9. This ensures clinical transparency and prevents omission of actionable data, even in high-suspicion cases.
