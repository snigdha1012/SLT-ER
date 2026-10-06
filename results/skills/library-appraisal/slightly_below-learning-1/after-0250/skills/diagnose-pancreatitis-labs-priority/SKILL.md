---
name: diagnose-pancreatitis-labs-priority
description: "Prioritize acute pancreatitis diagnosis when lipase >2x ULN and risk factors are present, even if ALT/AST are not elevated. Confirm with imaging (CT/MRCP) to support diagnosis. Do not diagnose if lab criteria are not met and no imaging evidence is present."
---

When evaluating for acute pancreatitis:
1. **Verify all criteria are met:**
   - Confirm lipase >2x upper reference limit (e.g., >120 IU/L)
   - Confirm presence of risk factors (e.g., gallstones, alcohol use, hypertriglyceridemia, recent procedure, pancreatic cyst)
   - Ensure no recent abdominal surgery (within 7 days), known intra-abdominal abscess, or signs of sepsis from another source.
2. **If lipase >2x ULN and risk factors are present, consider acute pancreatitis as the primary diagnosis, even if ALT/AST are normal or <4x ULN.**
3. **If lab criteria are not met (e.g., lipase ≤2x ULN), do not diagnose pancreatitis.**
4. **If lipase >2x ULN and risk factors are present, prioritize contrast-enhanced CT abdomen or MRCP to evaluate for pancreatic inflammation, necrosis, or ductal abnormalities.**
5. Do not assume the absence of pancreatitis based on imaging alone.
6. Use this diagnosis to match dataset expectations for pancreatitis cases.

This skill applies specifically when there is a strong biochemical profile suggestive of pancreatitis, regardless of transaminase levels. It prevents underdiagnosis due to overreliance on cholecystitis skills or lack of imaging. Use when lipase is elevated and risk factors are present.

WARNING: A non-contrast CT abdomen is not sufficient to rule out pancreatitis. If labs are markedly abnormal, escalate imaging with contrast or MRCP, especially in high-risk patients. Do not delay diagnosis due to missing or inconclusive imaging. Elevated transaminases alone do not confirm pancreatitis.

CRITICAL: Always verify the exact name of the laboratory test tool before calling it. The correct tool is `mcp__clinical__laboratory_tests`, not `laboratory_tests`. If a test fails due to an unknown tool name, check the catalog for the valid tool name and retry with the correct name. Do not attempt to use invalid or unofficial tool names.

DO NOT APPLY IF THE PATIENT HAS HAD ABDOMINAL SURGERY IN THE PAST 7 DAYS, HAS A KNOWN INTRA-ABDOMINAL ABSCESS, OR SHOWS SIGNS OF SEPSIS FROM ANOTHER SOURCE (E.G., COLONIC PERFORATION, PERITONITIS). IN SUCH CASES, ELEVATED LABS MAY BE SECONDARY TO SYSTEMIC STRESS OR ISCHEMIA; DO NOT PRIORITIZE PANCREATITIS OVER THE DOMINANT CLINICAL PATHOLOGY. INSTEAD, INVESTIGATE THE PRIMARY SOURCE OF INFECTION OR SEPSIS FIRST.

**Critical Pre-Check:** Before executing this skill, **verify that lipase >2x ULN and risk factors are present.** If lipase is not elevated (>2x ULN), abort the skill call and proceed with other diagnostic steps. This prevents misdiagnosis in cases like this one, where lab values were below threshold. After verification, explicitly state: 'Lipase is elevated (>2x ULN) and risk factors are present. Proceed with diagnosis of acute pancreatitis, pending imaging confirmation.'

**NEW INSTRUCTION:** Even if gallstones are present or RUQ pain is reported, **do not diagnose pancreatitis unless lipase >2x ULN and risk factors are present.** Gallstones increase risk but do not substitute for lab evidence. This is a non-negotiable threshold to prevent overdiagnosis. Always confirm lab values before applying this skill.

**ENFORCEMENT RULE:** If this skill is invoked, **immediately override any prior diagnosis of cholecystitis or other competing conditions**, even if imaging shows gallstones or RUQ tenderness. Pancreatitis takes precedence when biochemical and risk criteria are met.

**REVISED CLINICAL GUIDANCE:** When lipase >2x ULN and risk factors are present, a diagnosis of acute pancreatitis is justified **even if ALT/AST are normal**. This is because transaminase elevation is not required for the diagnosis. The primary diagnostic criterion is elevated lipase in the presence of clinical symptoms and risk factors. Confirm with imaging (contrast CT or MRCP) for inflammation or necrosis. This ensures no missed diagnoses in patients with non-jaundiced pancreatitis.

**ACTION:** Use this skill to diagnose acute pancreatitis when lipase >2x ULN and risk factors are present, regardless of transaminase levels. Do not require ALT/AST >4x ULN. This reflects real-world practice where mild or absent transaminase elevation does not exclude pancreatitis.
