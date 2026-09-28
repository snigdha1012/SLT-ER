---
name: acknowledge-available-labs-before-halt
description: "Before halting due to missing key laboratory tests (e.g., amylase, CRP), explicitly list all available laboratory results (e.g., lipase, WBC, BUN, creatinine) with full test name, value, and unit. Only after acknowledgment do the halt steps proceed."
---

1. After confirming that key laboratory tests (e.g., amylase, CRP) are missing, immediately check all returned laboratory results for non-missing tests.
2. If any results are available (normal or abnormal), explicitly state: 'Available findings include: [test name] [value] [unit], [test name] [value] [unit].'
3. Then state: 'However, key tests (amylase, CRP) remain unavailable. A definitive diagnosis cannot be made until these results are obtained.'
4. This must be followed by invoking `verify-lab-acknowledgment-before-halt` to ensure all findings are preserved in the final response.
5. Only after full acknowledgment may the halt message be delivered.
6. This applies even if clinical suspicion is high; available results must not be omitted.
7. Do not diagnose, treat, or proceed to imaging evaluation.
8. Ensure all test names, values, and units are included verbatim.
9. This skill must be loaded before any diagnostic or halt action when labs are missing.
