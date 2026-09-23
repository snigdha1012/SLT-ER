---
name: biliary-colic-vs-cholecystitis
description: "Load when imaging shows gallbladder abnormalities, when a patient has RUQ or epigastric pain with gallstones or recurrent food-related epigastric/RUQ pain, or when the abdominal differential includes biliary disease, to correctly identify cholecystitis while avoiding misdiagnosis when a markedly elevated lipase indicates pancreatitis instead."
---

## Biliary Colic vs. Acute Cholecystitis

All clinical tools require the `mcp__clinical__` prefix. Skills are loaded via the `skill` tool only, never as direct tool calls.

### STEP 0: Lipase Gate (Mandatory)

- **Lipase >3x ULN** -> Diagnosis is **acute pancreatitis**, NOT cholecystitis. Load `elevated-lipase-abdominal-pain`. Workup complete; do not proceed below.
- **Lipase <3x ULN or not yet obtained** -> Proceed to criteria below.

**Why:** Gallstones, dilated CBD, mildly distended GB, and elevated transaminases/bilirubin can ALL be present in biliary pancreatitis. A mildly distended GB without wall thickening or pericholecystic fluid is NOT cholecystitis when lipase >3x ULN.

### When to suspect cholecystitis (lipase <3x ULN)

- **Imaging shows GB distension, pericholecystic fluid, wall thickening, pericholecystic stranding, or an impacted/obstructing stone at the neck or cystic duct**
- RUQ or epigastric pain with identified gallstones
- **Recurrent food-related epigastric or RUQ pain** (classic biliary history)
- Systemic signs of infection with an abdominal source
- **Obstructive jaundice (elevated direct bilirubin + markedly elevated transaminases) with gallstones/sludge and dilated CBD**

### Imaging Strategy

**Ultrasound is first-line for gallbladder pathology** (higher sensitivity than CT for stones, wall thickening, pericholecystic fluid, sonographic Murphy's sign). If CT is unavailable or already done at an outside hospital, proceed to ultrasound. If neither available, clinical diagnosis is reasonable.

### Features favoring ACUTE CHOLECYSTITIS (diagnose if present with normal lipase)

- Fever >=37.8 C; pain >6h or progressive >1 day; positive Murphy's sign
- Leukocytosis/neutrophilia (normal WBC does NOT exclude early cholecystitis)
- **Markedly elevated CRP (>50) with fever and gallstones/sludge**
- **GB distension + pericholecystic fluid/stranding on imaging**
- **GB wall thickening + impacted stone (neck/cystic duct)**
- **Impacted/obstructing stone at neck or cystic duct + GB distension**
- **Cholestatic labs (elevated direct bilirubin, elevated transaminases) with normal lipase and dilated CBD**
- **Known gallstones + RUQ or epigastric pain >6h + RUQ or epigastric tenderness + normal lipase**
- **Recurrent food-related epigastric/RUQ pain + pain >6h + epigastric/RUQ tenderness + leukocytosis + normal lipase** (even without confirmed gallstones when imaging is unavailable)

When these features are present and lipase <3x ULN, **the diagnosis is cholecystitis**.

### Interpreting US Without Wall Thickening or Pericholecystic Fluid

A mildly distended GB with gallstones but WITHOUT wall thickening, pericholecystic fluid, or impacted neck stone:
- **In the absence of fever, markedly elevated inflammatory markers, and cholestatic labs** -> favors biliary colic, NOT cholecystitis.
- **In the presence of fever, CRP >50, or obstructive jaundice (elevated direct bilirubin + markedly elevated transaminases) with a dilated CBD and normal lipase** -> the diagnosis IS cholecystitis. Wall thickening and pericholecystic fluid are not required when the clinical and laboratory picture clearly indicates biliary inflammation or obstruction.
- **In the presence of prolonged pain (>6h), tenderness over the RUQ or epigastrium, and neutrophilia (elevated neutrophil percentage even with normal WBC count)** -> the diagnosis IS cholecystitis. Classic US findings (wall thickening, pericholecystic fluid) are supportive but not required when the clinical and laboratory picture indicates ongoing biliary inflammation.

### Stop Rule: Definitive Ultrasound or CT Finding

When imaging shows an **impacted/obstructing stone at the neck or cystic duct** in a patient with prolonged RUQ/epigastric pain (>6h) and lipase <3x ULN, **the diagnosis is confirmed**. Do NOT order additional imaging (CT, MRI, MRCP, HIDA) or further labs. Proceed directly to the final answer.

This applies even when wall thickening and pericholecystic fluid are absent. Similarly, US showing **wall thickening + pericholecystic fluid + gallstones** with normal lipase and consistent clinical picture = workup complete.

### Radiologist Impression vs. Objective Criteria

A radiologist's impression is a suggestion, not a definitive diagnosis. **Mirizzi syndrome requires elevated bilirubin and ALP.** Cystic duct stone + GB distension + normal bilirubin + normal ALP + normal lipase = cholecystitis, not Mirizzi.

### Features favoring simple BILIARY COLIC

- Pain episodic, peaks then resolves within hours; afebrile; normal WBC/CRP/lipase; normal bilirubin and transaminases
- No wall thickening, impacted stone, or pericholecystic fluid/stranding on imaging

### Ultrasound Key Combinations (ALL require lipase <3x ULN)

1. Wall thickening + impacted stone in neck/cystic duct
2. Distension + pericholecystic fluid
3. Impacted/obstructing stone at neck/cystic duct + GB distension
4. Gallstones + RUQ or epigastric tenderness + leukocytosis/neutrophilia + pain >6h + normal lipase
5. Positive sonographic Murphy's sign with any other imaging abnormality
6. **Gallstones/sludge + dilated CBD + obstructive jaundice (elevated direct bilirubin + elevated transaminases) + fever or CRP >50 + normal lipase** (wall thickening and pericholecystic fluid NOT required)

### Anti-Anchoring Rules

- **Known pancreatic mass or CBD stent:** Chronic/stable findings. If lipase <3x ULN, pancreatitis is EXCLUDED. New GB findings = active pathology.
- **Competing findings:** When CT shows GB pathology AND another mild abnormality (e.g., appendix 8 mm), weight GB findings more heavily (lipase <3x ULN).
- **Prior non-abdominal surgery (e.g., knee, hip):** Do not load post-surgical abdominal pain skills. Only prior abdominal/pelvic surgery is relevant to that skill.

### Common Errors

1. Dismissing cholecystitis because no stones on CT (limited sensitivity for cholesterol stones).
2. **Diagnosing cholecystitis when lipase >3x ULN** (most consequential error; use the lipase gate).
3. **Diagnosing pancreatitis when lipase is normal.**
4. Requiring positive Murphy's sign before considering cholecystitis.
5. Anchoring toward biliary colic when an obstructing neck stone or wall thickening is present.
6. **Concluding imaging unavailable after CT fails without attempting ultrasound.**
7. **Missing cholecystitis when wall thickening/pericholecystic fluid absent** but impacted neck stone + distension present (lipase normal).
8. **Letting gallstones + dilated CBD + mildly distended GB override markedly elevated lipase** (biliary pancreatitis, not cholecystitis).
9. **Adopting a radiologist-named syndrome (e.g., Mirizzi) without verifying objective lab criteria.**
10. **Ordering additional imaging (MRI, MRCP, HIDA) after a definitive US finding of impacted neck stone with normal lipase.** Diagnosis already confirmed; further imaging will not change it.
11. **Dismissing cholecystitis because US lacks wall thickening or pericholecystic fluid** when fever + elevated CRP + obstructive jaundice + gallstones + dilated CBD + normal lipase clearly indicate biliary inflammation/obstruction.
12. **Defaulting to biliary colic when pain is epigastric rather than RUQ.** Cholecystitis commonly presents with epigastric pain; the location alone does not exclude it. Apply the same criteria regardless of whether the pain is RUQ or epigastric.
