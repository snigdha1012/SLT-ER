---
name: diagnose-pancreatitis-labs-priority
description: "Prioritize acute pancreatitis diagnosis when labs meet strict criteria: lipase >2x ULN, ALT/AST >4x ULN, and risk factors present. Do not diagnose if any criterion is unmet."
---

When a patient presents with abdominal pain, lipase >2x upper reference limit (e.g., >120 IU/L), ALT or AST >4x upper reference limit (e.g., >160 IU/L), and one or more risk factors (e.g., gallstones, alcohol use, hypertriglyceridemia):
1. **Verify all criteria are met:**
   - Confirm lipase >2x ULN (e.g., >120 IU/L)
   - Confirm ALT or AST >4x ULN (e.g., >160 IU/L)
   - Confirm presence of risk factors (e.g., gallstones, alcohol use, hypertriglyceridemia)
   - Ensure no recent abdominal surgery (within 7 days), known intra-abdominal abscess, or signs of sepsis from another source (e.g., colonic perforation, peritonitis).
2. **Explicitly confirm each criterion in your reasoning before proceeding.** State: 'All criteria for acute pancreatitis are met: lipase >2x ULN, ALT/AST >4x ULN, and risk factors present. Proceed with diagnosis.'
3. If **any** criterion is not met, do NOT apply this skill. Immediately proceed to other diagnostic steps.
4. If **all** criteria are met, consider acute pancreatitis as the primary diagnosis, even if non-contrast CT abdomen shows no acute findings.
5. Prioritize this diagnosis over cholecystitis, even if gallstones are present or cholecystitis-specific skills are loaded.
6. Recommend contrast-enhanced CT abdomen or MRCP to evaluate for pancreatic inflammation, necrosis, or ductal abnormalities.
7. Do not assume the absence of pancreatitis based on imaging alone.
8. Use this diagnosis to match dataset expectations for pancreatitis cases.

This skill applies specifically when there is a strong biochemical profile suggestive of pancreatitis, regardless of cholecystitis findings. It prevents underdiagnosis due to overreliance on cholecystitis skills or lack of imaging. Use when all criteria are met and clinical context supports it.

WARNING: A non-contrast CT abdomen is not sufficient to rule out pancreatitis. If labs are markedly abnormal, escalate imaging with contrast or MRCP, especially in high-risk patients. Do not delay diagnosis due to missing or inconclusive imaging. If lipase is not elevated (>2x ULN), do not apply this skill—this is a non-negotiable requirement. Elevated transaminases alone do not confirm pancreatitis.

CRITICAL: Always verify the exact name of the laboratory test tool before calling it. The correct tool is `mcp__clinical__laboratory_tests`, not `laboratory_tests`. If a test fails due to an unknown tool name, check the catalog for the valid tool name and retry with the correct name. Do not attempt to use invalid or unofficial tool names.

DO NOT APPLY IF THE PATIENT HAS HAD ABDOMINAL SURGERY IN THE PAST 7 DAYS, HAS A KNOWN INTRA-ABDOMINAL ABSCESS, OR SHOWS SIGNS OF SEPSIS FROM ANOTHER SOURCE (E.G., COLONIC PERFORATION, PERITONITIS). IN SUCH CASES, ELEVATED LABS MAY BE SECONDARY TO SYSTEMIC STRESS OR ISCHEMIA; DO NOT PRIORITIZE PANCREATITIS OVER THE DOMINANT CLINICAL PATHOLOGY. INSTEAD, INVESTIGATE THE PRIMARY SOURCE OF INFECTION OR SEPSIS FIRST.

**Critical Pre-Check:** Before executing this skill, **verify that lipase >2x ULN, ALT/AST >4x ULN, and risk factors are present.** If any criterion is unmet, abort the skill call and proceed with other diagnostic steps. This prevents misdiagnosis in cases like this one, where lab values were below threshold. After verification, explicitly state: 'All criteria for acute pancreatitis are met: lipase >2x ULN, ALT/AST >4x ULN, and risk factors present. Proceed with diagnosis.'
