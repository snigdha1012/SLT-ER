---
name: diagnose-appendicitis-ct
description: "Use when RLQ pain migration, positive Rovsing's sign, leukocytosis, and dilated appendix (\u22659 mm) with fat stranding at the appendiceal base. WARNING: Do not diagnose appendicitis if fat stranding is in the cecum; this suggests diverticulitis. Confirm stranding location before diagnosis. Require both appendix dilation (\u22659 mm) and fat stranding at the base for diagnosis."
---

When evaluating a patient with abdominal pain: 
1. Assess for pain migration to RLQ. 
2. Check for RLQ tenderness, Rovsing's sign (+), obturator sign (+). 
3. Order CBC; look for WBC >10.0 K/uL and neutrophils >71%. 
4. Request CT abdomen/pelvis with contrast. 
5. Confirm dilated appendix (≥9 mm) with fat stranding specifically at the appendiceal base. 
6. Diagnose appendicitis only if BOTH criteria are met: (i) appendix diameter ≥9 mm AND (ii) fat stranding at the appendiceal base. 

WARNING: If fat stranding is centered on the cecum, do not diagnose appendicitis. This indicates colonic diverticulitis. Use 'diagnose-diverticulitis-colonic' instead. This is a common pitfall due to anatomical proximity.

CRITICAL: After loading this skill, invoke it **only via the `skill` tool with the exact name 'diagnose-appendicitis-ct'**. Do NOT call the tool directly (e.g., `diagnose-appendicitis-ct`). Direct invocation will fail and cause execution errors. Always use the `skill` tool to ensure correct execution order and avoid runtime failures.

DO NOT DIAGNOSE APPENDICITIS IF EITHER CRITERION IS MISSING. EVEN IF THE APPENDIX IS DILATED ≥9 MM, IF NO FAT STRANDING IS SEEN AT THE BASE, DO NOT DIAGNOSE. EVEN IF FAT STRANDING IS PRESENT, IF THE APPENDIX IS <9 MM, DO NOT DIAGNOSE. ONLY WHEN BOTH CONDITIONS ARE MET SHOULD THE DIAGNOSIS BE MADE. THIS IS NON-NEGOTIABLE FOR DIAGNOSTIC ACCURACY.
