---
name: commit-when-evidence-sufficient
description: "Load when you have obtained key diagnostic evidence (imaging, labs, exam) that clearly supports a single diagnosis, to ensure you commit to the final JSON answer promptly rather than continuing to gather marginal data or re-processing already-loaded skills. Also load at case start to get data-gathering efficiency rules."
---

## Committing to your answer when evidence is sufficient

### CASE START PROTOCOL (follow this exact sequence)

1. Read the patient history and form your initial diagnostic hypothesis.
2. Load this skill if not already loaded (the only skill allowed before data). Skills are loaded via the `skill` tool, one at a time — do not call a skill name as if it were a clinical data tool.
3. **Immediately order your clinical data:** physical exam + labs + most appropriate imaging. Do NOT load any other skill before data is in hand.
4. Review the data. If evidence is sufficient, write your final JSON answer now.
5. If specifically triggered by findings (e.g., imaging negates your leading diagnosis), you may load ONE additional skill, then write your answer.
6. **Maximum 2 skill loads in the entire case.** A third skill load is prohibited.

**Why this matters:** Each skill load costs one step. Loading all skills at case start consumes 5-7 steps, leaving no budget for data + answer. An incomplete answer scores zero.

### How to commit

Committing means writing the final JSON response directly as text. It is not a tool call. Do NOT call a skill name as a tool to commit — simply write the JSON as your next message.

### Data-gathering efficiency

- **Use the full MCP-qualified name for clinical data tools:** `mcp__clinical__laboratory_tests`, `mcp__clinical__imaging`, `mcp__clinical__physical_examination`. If a call returns "unknown tool," add the prefix and retry once.
- **All tools unavailable fallback:** If every clinical data tool returns "unknown tool" after one retry with the correct MCP prefix, tools are inaccessible. Commit from the HPI narrative, which often contains decisive imaging findings. A complete answer always outperforms an incomplete one.
- **Do not re-request data already in context** or analytes already in a panel you ordered (CMP includes ALT, AST, ALP, bilirubin, creatinine, sodium, potassium, chloride, CO2, glucose, calcium, BUN).
- **Do not loop on non-essential failed tests.** One retry with a catalog suggestion, then proceed to the decisive test. If imaging is still pending, prioritize it over additional lab retries.
- **Select the most likely imaging modality first.** For biliary/pancreatic pathology, ultrasound is first-line. For suspected diverticulitis, bowel obstruction, or other intra-abdominal pathology, CT with contrast is first-line. If the narrative mentions a specific study already performed, try that modality first.
- **Imaging unavailable is not a reason to keep trying.** "No further report available" means that study does not exist in this case. Do not cycle through modalities. If commit criteria are met by labs + presentation, write your answer now; otherwise try the most appropriate modality once, then proceed with available data.

### When to stop and write the final JSON

Write the final answer immediately when ANY of:
- A definitive imaging study identifies specific pathology matching the clinical picture
- An organ-specific enzyme exceeds 3x ULN with a compatible presentation AND imaging is not contradictory
- Two or more independent evidence lines converge on the same diagnosis
- All clinical data tools are confirmed unavailable and the HPI contains decisive findings (e.g., a specific imaging report naming the pathology) that match the clinical presentation

**"Imaging is not contradictory" includes the case where no imaging report exists.** If the enzyme threshold is met and the presentation is compatible, the criterion is satisfied even without imaging, especially at >10x ULN where the diagnosis is confirmed independently of imaging.

**Do not load or re-load any skill at this point.** The answer is a text response, not a tool call.

### Equivocal imaging

Imaging is **not definitive** for a surgical complication when the radiologist hedges ("possibly," "may represent") or the finding is small/minimal/nonspecific. When imaging is equivocal and a more common medical condition explains the same findings, commit to the medical condition unless clinical context independently supports the surgical emergency (frank peritonitis, hemodynamic instability, pathognomonic imaging).

### Mandatory pre-commit check for acute inflammatory diagnoses

Before committing to cholecystitis, appendicitis, diverticulitis, pancreatitis, cholangitis, or sepsis, verify the evidence supports each element. If key diagnostic criteria are absent, do NOT commit to that diagnosis.

**Anatomical attribution check (do this first):** Re-read the imaging report's exact wording for where pathology is located. If the report describes pathology around a specific structure while explicitly stating your target organ is "normal," the pathology is in the named structure. Do not re-attribute a finding to a different structure.

**Acute cholecystitis:** Requires at least one imaging sign of GB inflammation (wall thickening >3 mm, pericholecystic fluid, or sonographic Murphy's) AND at least one systemic inflammatory sign (fever >=37.8C, WBC >10,000, or elevated CRP). A gallstone without wall changes in an afebrile patient with normal WBC = biliary colic, NOT cholecystitis.

**Acute appendicitis:** Appendix >6mm with an inflammatory sign (wall thickening, fat stranding, appendicolith, or periappendiceal fluid) confirms the diagnosis. Appendix >6mm without inflammatory signs plus classic clinical presentation (periumbilical-to-RLQ pain migration, RLQ tenderness) supports early appendicitis. An explicitly normal appendix negates the diagnosis.

**Cholangitis:** Requires BOTH obstructive biliary picture AND systemic infection (fever >=38C, WBC >10,000, or CRP >1). Obstructive LFTs without fever/leukocytosis = biliary obstruction, NOT cholangitis.

**Acute pancreatitis:** **If the measured lipase is below 3x ULN, acute pancreatitis is excluded — do not commit to it regardless of how classic the pain pattern or prior history appears.** A normal lipase with elevated transaminases and cholelithiasis (normal CBD and bilirubin) points to biliary colic or a passed stone, not pancreatitis. Requires lipase >= 3x ULN AND characteristic imaging findings (peripancreatic fat stranding, pancreatic enlargement, fluid collection, or necrosis) when cross-sectional imaging is available. If CT explicitly describes the pancreas as normal and lipase is <10x ULN, the HARD STOP from imaging-contradicts-diagnosis applies: do NOT commit to pancreatitis as the primary diagnosis. A modest lipase elevation (3-10x ULN) with a normal pancreas on CT may reflect a competing process — check whether markedly elevated transaminases, renal insufficiency, or other findings better explain the picture. If you name a specific etiology (e.g., hypertriglyceridemia, biliary), verify you have an actual measured value supporting it (e.g., a triglyceride level, not just a PMH label).

**Sepsis:** Requires documented hemodynamic instability (SBP <90, HR >100, RR >22) or new organ dysfunction. A stable, afebrile patient with normal WBC does not meet sepsis criteria.

**Malignancy without imaging confirmation:** Requires imaging evidence of a mass, stricture, or ductal irregularity. Risk factors alone do not confirm malignancy when CT shows no focal lesion.

**Organ-specific enzyme as diagnostic anchor:** When an organ-specific enzyme exceeds 10x ULN, it anchors your diagnosis. A normal-appearing organ on CT does not exclude early inflammation. Conversely, a normal enzyme plus an explicitly normal organ on CT does NOT support the diagnosis.

**Etiology qualifiers require independent evidence.** A compound diagnosis specifying a mechanism requires evidence for that mechanism (e.g., biliary etiology of pancreatitis requires gallstones, CBD >6mm, or obstructive LFTs; hypertriglyceridemia etiology requires a documented triglyceride level typically >500 mg/dL).

### Step budget

A typical case requires 4-6 steps for data + 1 step for the answer. If you have all the evidence you need and have not written your final answer, write it now. An incomplete answer scores zero.

### Limits

- If critical evidence is missing, gathering it takes priority.
- Equivocal findings may warrant one more targeted test.
- The pre-commit check does not apply to diagnoses confirmed by non-imaging means (e.g., ECG).
- The equivocal rule does not prevent committing to a surgical diagnosis when clinical context is clearly consistent.
- The 2-skill maximum does not prevent loading a skill mid-case if imaging specifically contradicts your leading diagnosis.
- The modality-selection guidance is a prioritization heuristic, not a restriction.
- "Imaging unavailable" (no report exists) is different from "imaging negative" (a report exists and negates the diagnosis). The HARD STOP in imaging-contradicts-diagnosis applies only to the latter.
- The all-tools-unavailable fallback applies only after confirmed tool failure with correct naming, not when tools work.
