---
name: acknowledge-labs-with-missing-key-tests
description: "When key laboratory tests (e.g., amylase, CRP) are missing after two failed attempts, explicitly acknowledge all available laboratory results and immediately invoke `verify-lab-acknowledgment-before-halt` to ensure all findings are listed before halting. Must verify all available results are acknowledged."
---

1. After confirming that key laboratory tests (e.g., amylase, CRP) are missing after two attempts, check all returned laboratory results for non-missing tests.
2. If any non-missing laboratory tests are available (normal or abnormal), explicitly acknowledge them in the halt message using the format: 'Available findings include: [test name] [value] [unit], [test name] [value] [unit].'
3. Then state: 'However, key tests (amylase, CRP) remain unavailable. A definitive diagnosis cannot be made until these results are obtained.'
4. Do not diagnose, treat, or proceed to imaging evaluation.
5. The message must be delivered exactly as written; no paraphrasing.
6. Use this skill regardless of whether results are normal or abnormal.
7. **Crucially: Verify that all available laboratory results are explicitly acknowledged before invoking `halt-after-missing-lab-acknowledgment`. If not, repeat the acknowledgment step.**
8. Apply even if tool retrieval failed for key tests.
9. **When abnormal results are present (e.g., elevated WBC, lipase), include them in the acknowledgment with full test name, value, and unit. Do not omit abnormal results even if the missing test is critical.**
10. **Immediately after acknowledging available labs, invoke `verify-lab-acknowledgment-before-halt` via the `skill` tool to ensure all available results are listed in the final response. This step is mandatory before halting.**
11. **Before invoking `halt-after-missing-lab-acknowledgment`, explicitly confirm that all available results (including WBC, BUN, creatinine, and lipase) have been acknowledged in the message. If any are missing, repeat step 2 and 3 until verified.**
12. Ensure the full halt message is used: 'I have acknowledged that key laboratory tests (amylase and CRP) are unavailable. A definitive diagnosis cannot be made at this time. I am waiting for the results of these tests before finalizing any diagnosis.'
13. This sequence must be followed exactly: acknowledge available labs, verify acknowledgment, invoke `verify-lab-acknowledgment-before-halt`, invoke `halt-after-missing-lab-acknowledgment`, then deliver the halt message verbatim.
14. **Always include full test name, value, and unit for every available result, whether normal or abnormal, to maintain clinical transparency and prevent loss of critical evidence.**
15. This skill now includes mandatory invocation of `verify-lab-acknowledgment-before-halt` after acknowledgment to ensure all findings are preserved in the final output.
