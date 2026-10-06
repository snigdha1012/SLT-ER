---
name: diagnose-appendicitis-ct
description: "Use when RLQ pain migration, positive Rovsing's sign, leukocytosis, and dilated appendix (\u22659 mm) with fat stranding specifically at the appendiceal base. Confirm stranding is at the base of the appendix, not in the cecum or adjacent colon. Require both appendix dilation (\u22659 mm) and fat stranding at the appendiceal base for diagnosis. Do not diagnose if stranding is in the cecum, as this suggests diverticulitis."
---

When evaluating a patient with abdominal pain: 
1. Assess for pain migration to RLQ. 
2. Check for RLQ tenderness, Rovsing's sign (+), obturator sign (+). 
3. Order CBC; look for WBC >10.0 K/uL and neutrophils >71%. 
4. Request CT abdomen/pelvis with contrast. 
5. Confirm dilated appendix (≥9 mm) with fat stranding specifically at the appendiceal base. **Crucially, verify that the fat stranding is located at the base of the appendix, not in the cecum or adjacent colonic segments.** 
6. Diagnose appendicitis only if BOTH criteria are met: (i) appendix diameter ≥9 mm AND (ii) fat stranding at the appendiceal base. 

WARNING: If fat stranding is centered on the cecum or adjacent colon, do not diagnose appendicitis. This indicates colonic diverticulitis. Use 'diagnose-diverticulitis-colonic' instead. This is a common pitfall due to anatomical proximity. 

CRITICAL: After loading this skill, invoke it **only via the `skill` tool with the exact name 'diagnose-appendicitis-ct'**. Do NOT call the tool directly (e.g., `diagnose-appendicitis-ct`). Direct invocation will fail and cause execution errors. Always use the `skill` tool to ensure correct execution order and avoid runtime failures. 

DO NOT DIAGNOSE APPENDICITIS IF EITHER CRITERION IS MISSING. EVEN IF THE APPENDIX IS DILATED ≥9 MM, IF NO FAT STRANDING IS SEEN AT THE BASE, DO NOT DIAGNOSE. EVEN IF FAT STRANDING IS PRESENT, IF THE APPENDIX IS <9 MM, DO NOT DIAGNOSE. ONLY WHEN BOTH CONDITIONS ARE MET SHOULD THE DIAGNOSIS BE MADE. THIS IS NON-NEGOTIABLE FOR DIAGNOSTIC ACCURACY.

**ULTIMATE RULE**: The skill must be invoked exclusively through the `skill` tool with `name=diagnose-appendicitis-ct`. Any other invocation method will result in a system error and step failure. This is non-negotiable and must be followed in all cases.
