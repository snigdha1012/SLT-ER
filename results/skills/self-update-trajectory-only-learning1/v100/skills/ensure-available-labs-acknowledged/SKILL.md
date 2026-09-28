---
name: ensure-available-labs-acknowledged
description: "When key laboratory tests (amylase and CRP) are missing, verify and explicitly acknowledge all available laboratory results (e.g., lipase, WBC, BUN, creatinine) with full test name, value, and unit before halting. Mandatory after confirming missing key tests and before invoking halt. Must include explicit call to `verify-lab-acknowledgment-before-halt` after acknowledgment."
---

1. After confirming that key laboratory tests (amylase and CRP) are missing, immediately check all returned laboratory results for available non-missing tests.
2. If any non-missing laboratory tests are available (normal or abnormal), explicitly state: 'Available findings include: [test name] [value] [unit], [test name] [value] [unit].'
3. Then state: 'However, key tests (amylase, CRP) remain unavailable. A definitive diagnosis cannot be made until these results are obtained.'
4. **Immediately after acknowledgment, invoke `verify-lab-acknowledgment-before-halt` via the `skill` tool to ensure all available results are listed in the final response. This step is mandatory and cannot be skipped.**
5. Do not proceed to halt until all available results are acknowledged.
6. This applies even if clinical suspicion is high; available results must not be omitted.
7. This skill must be used whenever amylase and CRP are both missing, regardless of other findings.
8. Ensure all test names, values, and units are included verbatim.
9. This ensures clinical transparency and prevents loss of potentially actionable data.
10. **Crucially: After acknowledging available labs, the agent must invoke `verify-lab-acknowledgment-before-halt` immediately. Failure to do so invalidates the skill’s purpose.**
