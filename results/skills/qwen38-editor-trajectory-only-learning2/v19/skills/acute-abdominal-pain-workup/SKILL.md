---
name: acute-abdominal-pain-workup
description: "Systematic ED workup for acute abdominal pain: history red flags, exam, labs, imaging selection, critical interpretation of CT/US findings including post-surgical findings, and anti-anchoring guidance. Load when a patient presents with undifferentiated acute abdominal pain."
---

## Systematic Workup for Acute Abdominal Pain

### 1. History — Identify Red Flags Beyond the Obvious

- **Classic migratory pain** (periumbilical to RLQ) strongly favors appendicitis.
- **Atypical or concurrent features** that broaden the differential:
  - Weeks of diarrhea + weight loss: consider IBD (Crohn's, UC), even if family history is negative.
  - Epigastric pain related to alcohol: consider gastritis, pancreatitis, or alcohol-related pathology coexisting with the acute issue.
  - Chills, low-grade fever: supports infectious/inflammatory etiology.
  - Diffuse abdominal pain with vomiting and constipation: consider pancreatitis, ileus, or diffuse peritonitis in addition to surgical causes.
- Explicit family history (e.g., "no Crohn's") should be noted but does not exclude IBD.

### 2. Physical Examination

- Vitals: fever, tachycardia support inflammation but are nonspecific.
- Abdominal exam: localize tenderness, check for guarding, rebound, Rovsing's, psoas sign.
- **Absence of peritoneal signs does not exclude appendicitis**; early or retrocecal appendicitis may present with only mild deep tenderness.
- **Elderly or cognitively impaired patients** (e.g., dementia, delirium) may have unreliable abdominal exams. A soft, nontender, nondistended abdomen does NOT exclude significant intra-abdominal pathology in these patients. Do not defer imaging based on a benign exam alone when clinical concern exists (abnormal WBC, caregiver-reported localized pain, systemic symptoms, failure to improve).

### 3. Initial Labs

Order a focused panel:
- **CBC** (leukocytosis with neutrophilia supports bacterial inflammation)
- **BMP** (baseline, check glucose, electrolytes; also screen for hypocalcemia or hyperglycemia suggesting pancreatitis)
- **LFTs** (exclude biliary/hepatic causes)
- **Lipase** (elevated >=3x ULN supports acute pancreatitis; order whenever epigastric/diffuse upper abdominal pain, vomiting, or CT peripancreatic stranding is present)
- **CRP** (additional inflammatory marker; optional but useful if available)
- **β-hCG** (for all women of childbearing age: mandatory before CT to exclude pregnancy; a positive result changes imaging to ultrasound or MRI). If β-hCG cannot be obtained after 2 retry attempts, prefer ultrasound over CT as initial imaging for lower abdominal or pelvic pain in a woman of childbearing age, to minimize radiation exposure in a potentially pregnant patient.

**Renal failure caveat:** In ESRD or significant renal impairment, lipase may be elevated up to ~5x ULN from decreased clearance without pancreatic pathology. In such patients, do not accept lipase alone (without CT changes or a classic epigastric pain pattern) as meeting the 2-of-3 pancreatitis criterion. Correlate with imaging before diagnosing pancreatitis in a renal-failure patient.

**Tool-use note:** If a requested lab test returns "not available or name not recognized," check the `catalog_suggestions` field in the response and retry with the exact suggested name (e.g., "crp" instead of "CRP"). If two attempts with suggested names fail, proceed without that test. Do not spend more than 2 retry attempts on a single optional test; other data (CBC, imaging) is usually sufficient.

### 4. Imaging Selection

- **CT abdomen/pelvis with IV contrast** is the first-line imaging for suspected appendicitis in adult males and confirmed non-pregnant patients.
- For RUQ pain with suspected biliary disease, **ultrasound is the first-line imaging modality** (higher sensitivity for gallstones and GB wall changes than CT). CT may be added if US is equivocal or a non-biliary cause is suspected.
- Key CT findings for appendicitis: appendix >6 mm diameter, wall thickening or hyperemia, periappendiceal fat stranding.
- **Non-contrast CT is still diagnostic for appendicitis** based on appendix dilation (>6 mm), wall thickening, and periappendiceal fat stranding. These findings do not require contrast. Wall hyperemia (enhancement) is a contrast-dependent finding; its absence on a non-contrast study does not reduce diagnostic confidence when the other criteria are met.
- Key CT findings for acute pancreatitis: peripancreatic fat stranding, pancreatic swelling/enlargement, peripancreatic fluid. Distinguish from chronic changes (calcifications, atrophy, pseudocyst).
- Exclude complications: perforation (free air), abscess (fluid collection), phlegmon.
- If CT is equivocal or the patient is a young female/pregnant, consider ultrasound or MRI as alternatives.

**CRITICAL - Check both `exam_name` AND report content before requesting additional imaging:** If the returned study's `exam_name` or the report text already covers the region you planned to request separately, do NOT request a separate study. For example, "CT ABD & PELVIS WITH CONTRAST" covers both abdomen and pelvis. Even a study named "CT ABDOMEN W/CONTRAST" may include a "PELVIS:" section in the report text. Always scan the full report for section headings (e.g., "PELVIS:", "BONE WINDOWS:") that describe the region you intend to image. Requesting a redundant study wastes a step and returns no new information.

### 5. Critical Interpretation of Imaging - Avoid Anchoring Bias

- **Always identify where the radiologist explicitly localizes the primary inflammatory process.** The report's stated center of inflammation takes precedence over the initial clinical impression.
- **Report only findings that are actually stated in the imaging report.** Do not describe imaging findings that the report does not contain, even when the clinical picture suggests they should be present. If the report says the pancreas is unremarkable, it is unremarkable - do not add peripancreatic inflammation to the diagnosis justification.
- **Findings described as 'stable since prior examination' or 'unchanged from prior'** represent chronic/pre-existing changes. They provide anatomic context but are not the basis for the acute diagnosis. Focus on new or progressive inflammatory findings when identifying the acute pathology.
- **Common incidental findings do not confirm the diagnosis.** Gallstones are prevalent in the general population; their presence on CT or ultrasound does NOT establish cholecystitis unless supporting inflammatory signs are present.
- **Ultrasound criteria for acute cholecystitis:** Gallstones/sludge alone are insufficient. Classic US findings include: GB wall thickening >3 mm, pericholecystic fluid, GB distension (>3 cm), positive sonographic Murphy's sign, and/or a non-mobile (impacted) stone in the gallbladder neck. A non-mobile stone in the neck is a strong supporting finding because it represents the obstructing mechanism for cystic duct obstruction. If the US shows mobile stones but explicitly reports NO wall thickening, NO pericholecystic fluid, NO distension, and no impacted neck stone, the diagnosis is **biliary colic (symptomatic cholelithiasis)**, not acute cholecystitis.
- If the CT localizes inflammation to a different structure (e.g., hepatic flexure diverticula, a different bowel segment), the diagnosis should follow the imaging. Key mimics to consider:
  - Right-sided or hepatic flexure diverticulitis can present with RUQ pain, fever, and leukocytosis, mimicking cholecystitis or appendicitis.
  - Cecal diverticulitis can mimic appendicitis.
  - Epiploic appendagitis: CT shows a focal oval fat-density lesion (typically 1-4 cm) with surrounding stranding and sometimes a central dot (thrombosed vessel). It mimics diverticulitis (left-sided) or appendicitis (right-sided). When CT explicitly describes this finding and the appendix/diverticula are normal, the diagnosis is epiploic appendagitis.
  - Colitis, Crohn's, or other bowel pathology can mimic adjacent-organ disease.
- **Post-surgical patients and expected findings:**
  - Pneumobilia (air in the biliary tree) is **expected and normal** after biliary-enteric anastomosis (Roux-en-Y gastrojejunostomosis, choledochojejunostomosis, hepaticojejunostomosis). It does not indicate a new complication or leak. Do not interpret it as evidence of a new problem.
  - A prior surgical complication (e.g., anastomotic leak) increases pre-test probability for recurrence, but **current imaging that does not demonstrate the complication (no extraluminal contrast extravasation, no new free air, no new fluid collection) should not support the diagnosis of recurrence.** Trust current imaging over historical anchoring.
  - An outside hospital report describing findings as "concerning for" a condition is a preliminary impression, not a definitive diagnosis. The receiving hospital's definitive imaging takes precedence.
  - **Post-cholecystectomy CBD:** Mild CBD dilation (up to ~10 mm) can be a normal post-cholecystectomy finding due to loss of the gallbladder reservoir. Do not rely on CBD size alone to diagnose obstruction in these patients; correlate with intrahepatic ductal dilation, LFT pattern (elevated direct bilirubin + ALP + transaminases), and clinical context.
- **Cross-check with labs:**
  - If LFTs are normal (normal bilirubin, ALP, transaminases) and the gallbladder shows only mobile stones without inflammatory signs, the diagnosis is biliary colic, not cholecystitis or obstructive pathology.
  - **Markedly elevated transaminases (AST/ALT >3x ULN) with normal total bilirubin** and CBD at the upper limit of normal suggest transient choledocholithiasis (passed stone) or another hepatocellular process (ischemic, drug-induced). Cholecystitis alone rarely causes transaminases this high. Do not attribute this pattern to cholecystitis without supporting US/CT inflammatory findings.
  - If bilirubin is elevated along with ALP, true obstructive biliary pathology (choledocholithiasis, stricture) is more likely.
  - **CBD size as a clue for recent stone passage:** A CBD at or near the upper limit of normal (e.g., 7-9 mm), especially if a prior measurement was larger and it is now smaller, supports recent biliary stone passage even when LFTs have normalized. In the context of acute pancreatitis with gallstones, this finding strongly favors biliary etiology.
  - Normal LFTs with CT-confirmed pancreatic stranding and elevated lipase support non-biliary acute pancreatitis (alcohol, drugs, hypertriglyceridemia, idiopathic). However, if gallstones are present and CBD is at the upper limit of normal, biliary etiology (transient stone passage) remains the leading diagnosis despite normal LFTs.

### 6. Synthesis and Diagnosis

- Combine clinical picture with imaging for the diagnosis.
- When CT is definitive (e.g., 7 mm hyperemic appendix with fat stranding, no competing pathology), appendicitis is the primary diagnosis even if some atypical history features are present.
- When CT localizes inflammation to a structure other than the one suggested by the clinical presentation, trust the imaging localization and reconsider the diagnosis.
- **When US shows mobile gallstones but no inflammatory signs (no wall thickening, no pericholecystic fluid, no distension, no impacted neck stone), do NOT diagnose cholecystitis.** The appropriate diagnosis is biliary colic. Management is conservative.
- **Acute pancreatitis diagnosis** requires 2 of 3: (1) characteristic abdominal pain, (2) lipase >=3x ULN, (3) characteristic imaging findings (peripancreatic stranding, pancreatic enlargement). The diagnosis can be established on pain + lipase alone without imaging confirmation. When imaging is available and shows an unremarkable pancreas, note that the diagnosis rests on the first two criteria only - do not cite imaging support that is not present.
- **Post-surgical anchoring check:** A patient's prior surgical complication (e.g., prior anastomotic leak) is a strong cognitive anchor. Before diagnuing recurrence, confirm that current imaging actually demonstrates the complication (extraluminal contrast, new free air, new fluid collection). If current imaging is negative for the prior complication but a lab finding (e.g., lipase >=3x ULN with epigastric pain) points to an alternative diagnosis, follow the current evidence.
- **Normal pancreas on contrast CT + alternative explanation for lipase:** A normal-appearing pancreas on CT does not exclude early or mild acute pancreatitis, especially on non-contrast CT. However, when a **contrast-enhanced CT** explicitly describes homogeneous pancreatic enhancement without stranding, enlargement, or peripancreatic fluid, AND the patient has a condition that independently elevates lipase (e.g., ESRD), lipase alone should NOT be accepted as meeting the 2-of-3 criterion. In this setting, seek an alternative diagnosis that explains the full clinical picture (e.g., mesenterial inflammation, infection, medication effect).
- Atypical features (chronic diarrhea, weight loss) may warrant follow-up or broader workup after the acute issue is resolved.
- **Older patients** (especially >50) with appendicitis have a higher rate of perforation and atypical presentation; CT findings of mucosal irregularity may warrant surgical awareness for possible underlying neoplasm, but do not change the acute management (appendectomy).

### 7. Treatment

- **Uncomplicated acute appendicitis:** Surgical consultation for appendectomy + IV antibiotics covering gram-negatives and anaerobes (e.g., ceftriaxone + metronidazole, or piperacillin-tazobactam).
- **Complicated appendicitis (perforation/abscess):** Source control (percutaneous drain for abscess) + IV antibiotics; interval appendectomy may be considered.
- **Diverticulitis (any location):** IV antibiotics covering gram-negatives and anaerobes; surgical consultation if complicated (perforation, abscess, microperforation). Right-sided diverticulitis management is analogous to left-sided. For uncomplicated diverticulitis without complications, outpatient oral antibiotics may be appropriate; reserve IV antibiotics and surgical consultation for complicated cases.
- **Epiploic appendagitis:** Conservative management with NSAIDs for 1-2 weeks. Self-limiting; resolves spontaneously. No antibiotics or surgery required unless symptoms persist or worsen beyond 2 weeks.
- **Acute cholecystitis (US/CT confirmed with inflammatory signs):** IV antibiotics + surgical consultation for cholecystectomy. **If the radiologist raises a specific anatomic concern or syndrome** (e.g., possible Mirizzi's syndrome, variant biliary anatomy, complex obstruction) in the imaging report, explicitly flag this in the surgical consultation or treatment plan. The primary diagnosis follows the inflammatory findings, but the radiologist's anatomic differential may alter the operative approach and should not be omitted.
- **Biliary colic (symptomatic cholelithiasis without cholecystitis):** Pain control (NSAIDs or antiemetics), supportive care. Elective cholecystectomy may be discussed for recurrent symptoms. No emergent surgical consultation or IV antibiotics required.
- **Acute pancreatitis (2 of 3 criteria met):** Aggressive IV fluid resuscitation, NPO/bowel rest, pain control (IV opioids), monitor for complications (necrosis, ARDS, pseudocyst). **Biliary etiology is the most common cause** and should be strongly suspected when gallstones are present, even if LFTs are normal at presentation (a transiently impacted stone may have already passed, normalizing LFTs). CBD at or near the upper limit of normal - especially if previously larger - supports recent stone passage.
  - **Gallbladder in situ, mild biliary pancreatitis without ongoing obstruction:** Arrange **cholecystectomy during the same admission** to prevent recurrence.
  - **Post-cholecystectomy patient with biliary pancreatitis:** Cholecystectomy is not available. If there is evidence of ongoing biliary obstruction (persistent elevated direct bilirubin and/or ALP, intrahepatic ductal dilation, or concurrent cholangitis), recommend **ERCP with sphincterotomy and stone extraction during the same admission.** Absence of a stone on ultrasound does not exclude a CBD stone (US sensitivity for distal CBD stones is ~50-70%); the lab pattern and ductal dilation are sufficient to proceed.
  - **No evidence of ongoing obstruction:** Supportive care alone; no ERCP or surgery indicated. Consider outpatient MRCP or EUS if biliary etiology is uncertain.
  - If no gallstones and LFTs are normal, consider other etiologies (hypertriglyceridemia, alcohol, drugs, idiopathic).

### Limits

- This skill guides the workup sequence; it does not replace clinical judgment about atypical presentations.
- A single case does not establish universal thresholds (e.g., 6 mm is a common cutoff but not absolute; 3 mm wall thickening is a common US cutoff but not absolute; lipase >=3x ULN is a common diagnostic threshold but mild elevations can still be clinically significant in context).
- Always consider the full differential when imaging is equivocal or findings are atypical.
- The absence of a specific finding on one modality does not exclude pathology; correlate with clinical context.
