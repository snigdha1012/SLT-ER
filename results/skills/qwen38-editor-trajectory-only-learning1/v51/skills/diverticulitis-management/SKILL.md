---
name: diverticulitis-management
description: "When CT is being interpreted for suspected diverticulitis, verify ACTIVE diverticular inflammation before applying. If imaging is unavailable, do not commit to diverticulitis without confirming a competing diagnosis is less likely. Distinguishes contained microperforation from pericolic abscess from free perforation with explicit CT criteria for each."
---

## Diverticulitis: Contained vs. Free Perforation

**Verification gate (MANDATORY):**
- CT must show ACTIVE inflammation at a diverticular segment: pericolic stranding, mural thickening, pericolic collection, or microperforation at a segment with diverticula.
- **Diverticula present on CT does NOT equal diverticulitis.** If CT explicitly states 'no evidence of diverticulitis,' that is decisive. If inflammation is at a different site, redirect to the actual finding.
- **CT says 'colitis,' not 'diverticulitis':** If the radiologist characterizes the finding as colitis (especially with a colonoscopy recommendation for IBD workup), the diagnosis is IBD/inflammatory colitis, NOT diverticulitis. Continuous segmental involvement >5 cm favors IBD. Air 'in diverticula' is normal diverticulosis. Do not override the radiologist's 'colitis' label.

### When Imaging Is Unavailable
If no cross-sectional imaging report is available, the verification gate CANNOT be passed. Do NOT commit to diverticulitis as the primary diagnosis based on clinical presentation alone. Actively weigh competing diagnoses using available data. Recommend CT to confirm or exclude diverticulitis in the treatment plan.

### CT Pattern Recognition (once active diverticulitis confirmed)
- **Asymmetric/focal mural thickening** + pericolic stranding: classic diverticulitis.
- **Circumferential/segmental mural thickening** + diverticulosis: raises concern for malignancy. Include radiologist's follow-up recommendation in treatment plan.

### Perforation Classification (CT-based)

**Contained microperforation** (small pericolic air <3 cm, NO intra-abdominal free gas, NO extraluminal feces, stable patient): IV antibiotics + NPO + serial exams. NOT surgical emergency.

**Pericolic abscess** (localized fluid collection with air, confined pericolic): <3 cm stable → antibiotics first. >=3-4 cm stable → percutaneous drainage. Deteriorating → surgical consult.

**Free perforation** (surgical emergency) — any one of:
- Extraluminal feces or heterogeneous soft-tissue in peritoneal cavity
- Moderate-to-large intra-abdominal free gas beyond a small pericolic focus
- Diffuse pneumoperitoneum or large gas collection (>3-4 cm) extending beyond pericolic space
- Clinical deterioration (sepsis, instability, intubation) — upgrades ANY perforation to surgical emergency regardless of initial CT characterization.

Management: Emergent surgery (Hartmann's procedure for fecal contamination + sepsis). IV broad-spectrum antibiotics (pip-tazo or meropenem).

**Uncomplicated** (no air, no abscess): Outpatient oral antibiotics.

### Key Rules
1. "Contained" vs "free" is determined by CT anatomy, NOT initial clinical stability. Intra-abdominal free gas or extraluminal feces = free perforation regardless of whether the patient was initially stable.
2. Re-read the full CT report for intra-abdominal gas or extraluminal material before finalizing classification; an initial "contained" descriptor may understate severity.
3. Fluid collection with air = abscess, not microperforation.
4. Include explicit radiologist follow-up recommendations.
5. Without imaging confirmation, diverticulitis is a clinical suspicion only.

### Limits
- Deterioration warrants escalation. Immunocompromised: lower threshold for escalation.
- Submit one primary diagnosis and treatment in JSON format.
