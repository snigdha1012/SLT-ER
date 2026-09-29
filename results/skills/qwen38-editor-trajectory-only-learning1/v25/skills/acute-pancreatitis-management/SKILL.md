---
name: acute-pancreatitis-management
description: "When evaluating or managing suspected acute pancreatitis (elevated lipase, epigastric/back pain), verify Atlanta criteria are actually met before diagnosing, then use standard supportive care including appropriate opioid analgesia and mandatory etiology-directed treatment."
---

## Acute Pancreatitis: Diagnosis and Management

### Diagnostic Gate (Apply BEFORE Committing to a Diagnosis)
Do not diagnose acute pancreatitis unless at least 2 of the 3 Atlanta criteria are met with actual observed data:
- Criterion 2 is NOT met when lipase is <3x ULN. Before assuming criterion 2 is met, calculate: 3 x ULN = threshold. Compare the patient's actual lipase value to that threshold. If the value is below it, criterion 2 fails regardless of how elevated the lipase appears relative to the reference range.
- Common pitfall: A lipase of 103 with ULN 60 is 1.7x ULN, elevated above the reference range but BELOW the 3x threshold (180). This does NOT satisfy criterion 2. Do not be fooled by an elevated lipase that is below 3x ULN. Mildly or moderately elevated lipase (1-3x ULN) can occur in many non-pancreatic conditions (renal impairment, bowel obstruction, biliary disease, alcohol) and should not anchor you to a pancreatitis diagnosis.
- Criterion 3 is NOT met when cross-sectional imaging shows no pancreatic abnormalities. Absence of peripancreatic stranding, fluid collections, or ductal changes means imaging does not support the diagnosis.
- If lipase is <3x ULN AND pancreatic imaging is unremarkable, do NOT diagnose pancreatitis regardless of pain. Abdominal pain is nonspecific. Redirect to the alternative diagnosis that imaging and labs actually support.
- **Confirmed competing diagnosis overrides pancreatitis as the PRIMARY diagnosis.** Even when lipase exceeds 3x ULN (meeting criterion 2), do not make pancreatitis the primary diagnosis when a competing condition is already definitively established (surgical confirmation, definitive imaging, or other conclusive evidence) and better explains the full clinical picture. Lipase can exceed 3x ULN secondary to perforated viscus, bowel ischemia, severe sepsis from another source, and significant renal impairment. When such a condition is confirmed, that condition is the primary diagnosis; the lipase elevation is a secondary/reflective finding. A compelling risk-factor history (e.g., alcohol) should not anchor you to pancreatitis when the actual pathology is confirmed elsewhere. Note: a confirmed CBD stone that is the CAUSE of pancreatitis is an etiology, not a competing diagnosis — the primary diagnosis remains acute (biliary) pancreatitis with the stone as the cause.
- Loading a management skill for a condition does not confirm the diagnosis. Always verify criteria with observed data first.

### Diagnosis (Atlanta Criteria - need 2 of 3)
1. Characteristic abdominal pain (epigastric, often radiating to back)
2. Serum lipase or amylase >3x upper limit of normal
3. Characteristic findings on cross-sectional imaging (CT, MRI, or transabdominal US)

Important points:
- Lipase is more specific than amylase. A markedly elevated lipase with normal amylase is still consistent.
- In early or mild disease, imaging may be unremarkable; a normal CT does not exclude pancreatitis when BOTH criteria 1 and 2 are met.
- If the diagnosis is uncertain (atypical pain, lipase only mildly elevated, or competing diagnosis), CT with contrast is most informative.

### Initial Management (Uncomplicated) - only after diagnosis confirmed
- Fluids: Aggressive IV crystalloid (lactated Ringer's preferred); target UOP >0.5 mL/kg/hr.
- NPO initially; advance diet as tolerated. Early enteral feeding (low-fat) preferred over prolonged NPO.
- Pain control: Opioid analgesics are appropriate.
- Antiemetics as needed.
- Monitoring: Vitals, UOP, serial abdominal exams, trend lipase. Watch for complications in first 48-72h.

### Etiology Workup (MANDATORY component of the treatment plan)
The treatment plan MUST include etiology-directed management. Do NOT state that etiology workup is not required or not needed once the diagnosis is confirmed; etiology determines definitive treatment.

- **Gallstones/choledocholithiasis (most common cause):** Look for biliary markers: transaminases >3x ULN, elevated bilirubin (especially direct), biliary ductal dilation on imaging, history of cholelithiasis.
  - **Gallbladder stones ≠ CBD stone.** Cholelithiasis (gallstones within the gallbladder) supports biliary etiology but does NOT constitute a confirmed CBD stone. A confirmed CBD stone requires direct visualization of a stone or filling defect within the common bile duct on imaging, CBD dilatation with a stone, or explicit documentation of a CBD stone in the clinical record. If US shows gallbladder stones but a normal-caliber CBD (≤6 mm) with no stone and no biliary dilatation, the stone is NOT confirmed — use the 'stone not yet confirmed' pathway.
  - **Biliary etiology excluded by available evidence:** If available imaging shows NO gallstones AND a normal-caliber CBD (≤6 mm) with no stone, AND LFTs show no cholestatic pattern (normal bilirubin, normal ALP, normal transaminases), biliary etiology is excluded by the available data. Do NOT claim 'confirmed choledocholithiasis' or recommend ERCP in this situation. Claiming a biliary etiology that the data contradicts is a critical error that leads to unnecessary invasive procedures. State that biliary etiology is excluded by available evidence and direct workup toward other causes (alcohol, medications, hypertriglyceridemia, hypercalcemia, autoimmune, structural). If no other etiology is identified from available data, note that the etiology remains undetermined pending further clinical evaluation.
  - **Stone not yet confirmed** (biliary markers present but no direct visualization or documentation of CBD stone): Treatment plan should include MRCP or EUS for choledocholithiasis evaluation and note potential need for ERCP if a stone is confirmed.
  - **Stone already confirmed** (CBD stone seen on imaging, documented on prior or current ERCP, or explicitly stated in the clinical record): Proceed directly to ERCP for stone extraction as the definitive biliary treatment. Do NOT recommend additional diagnostic imaging (MRCP/EUS) when the stone is already established — that would delay definitive management.
  - **Etiology already excluded by completed imaging:** If MRCP or EUS has already been performed in this admission and explicitly excluded choledocholithiasis (no stone visualized, normal ductal tapering, no intraductal filling defect, no gallstones), do NOT recommend that same imaging again in the treatment plan. State explicitly that biliary etiology has been excluded by the completed study, and direct the remaining etiology workup toward other causes (alcohol, hypertriglyceridemia, medications, hypercalcemia, autoimmune, structural). If no other etiology is identified from available data, note that the etiology remains undetermined pending further clinical evaluation.
- Alcohol, hypertriglyceridemia (>1000 mg/dL), medications, hypercalcemia, post-ERCP, autoimmune, structural (annular pancreas).

### When to Escalate
- CT with contrast if diagnosis uncertain or clinical deterioration suggests complications.
- Surgery/IR for infected necrosis or abscess.

### Limits
- No empiric antibiotics for uncomplicated pancreatitis; reserve for confirmed or strongly suspected infected necrosis. If a concurrent infection (e.g., UTI) independently warrants antibiotics, treat that infection separately and do not conflate the indication.
- No ERCP without concurrent cholangitis or persistent biliary obstruction (a confirmed obstructing CBD stone qualifies as persistent biliary obstruction warranting ERCP). Do NOT recommend ERCP when available evidence excludes biliary obstruction.
- Still submit exactly one primary diagnosis and treatment in the requested JSON format.
