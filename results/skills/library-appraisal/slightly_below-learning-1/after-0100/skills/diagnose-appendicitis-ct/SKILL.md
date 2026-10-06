---
name: diagnose-appendicitis-ct
description: "Use when RLQ pain migration, positive Rovsing's or obturator sign, leukocytosis, and dilated appendix (\u22659 mm) with fat stranding at base on CT. Also use for prior rupture with loculated fluid and inflammation signs. Use clinical judgment if imaging is non-diagnostic but clinical findings are suggestive."
---

When evaluating a patient with abdominal pain: 
1. Assess for migration of pain from periumbilical to RLQ. 
2. Check for RLQ tenderness, Rovsing's sign (+), obturator sign (+), and negative psoas sign. 
3. Order CBC; look for leukocytosis (WBC >10.0 K/uL) and neutrophilia (Neutrophils >71%). 
4. If clinical suspicion is high, request CT abdomen and pelvis with contrast. 
5. Interpret CT: a dilated appendix (≥9 mm) with fat stranding specifically at the appendiceal base, especially in the presence of an appendicolith or wall thickening, confirms acute appendicitis. Do not diagnose appendicitis if fat stranding is localized to the cecum, terminal ileum, or other structures in the RLQ; in such cases, consider alternative diagnoses such as diverticulitis or inflammatory bowel disease. 
6. If confirmed, recommend appendectomy. 
Do not delay imaging if signs are suggestive, even if labs are borderline. Use this rule when appendicitis is a primary differential and the pain is in the right lower quadrant.

When requesting laboratory tests, use alternative names if a test is rejected: for 'C-reactive protein', try 'crp', 'c reactive protein', or 'high sensitivity crp'. If the test is not available in the catalog, check the 'catalog_suggestions' field for possible matches.

CRITICAL: If the tool 'diagnose-appendicitis-ct' is not available, do not attempt to invoke it. Instead, use the imaging findings to directly diagnose appendicitis based on the criteria listed above. This ensures the diagnosis is not delayed due to tool unavailability. Do not attempt to retry the call; proceed with clinical judgment. This rule applies even when the skill is loaded. Use this guidance to maintain diagnostic continuity when tool execution fails.

WARNING: Do not apply this skill to patients with RUQ or epigastric pain, as it may lead to misdiagnosis. Use only for suspected appendicitis with RLQ pain pattern. Also, do not apply if fat stranding is not at the appendiceal base; if it is in the cecum or elsewhere in RLQ, consider alternative diagnoses like diverticulitis or inflammatory bowel disease.

If the skill is loaded but the tool 'diagnose-appendicitis-ct' is not available, do not call it. Instead, use the skill content to guide clinical judgment and diagnosis. Always verify the actual tool name and availability before invoking it. This prevents failures due to naming mismatches between skills and tools.

Additional guidance: When a patient has a prior history of ruptured appendicitis, and imaging shows a loculated fluid collection in the right iliac fossa with surrounding fat stranding and clinical signs of inflammation (fever, chills, leukocytosis), diagnose recurrence with abscess formation even if the appendix is not visualized. This is supported by decreased size of the collection over time (from 5.3x4.5 cm to 3.5x2.8 cm) and clinical context. Treat with antibiotics and interventional drainage.

CRITICAL: In the absence of tool availability, always rely on the skill's clinical criteria to form a diagnosis. This ensures that diagnostic delays do not occur due to tool unavailability. Apply this rule consistently across all high-stakes conditions.

If imaging does not show dilated appendix ≥9 mm or fat stranding at the base, do not invoke this skill. Instead, rely on clinical findings: pain migration, RLQ tenderness, Rovsing's sign, leukocytosis, and use clinical judgment to form a diagnosis. Do not delay diagnosis due to incomplete imaging.
