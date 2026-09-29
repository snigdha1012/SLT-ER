---
name: trust-imaging-over-classic-presentation
description: "When definitive imaging (CT/MRI) explicitly negates the clinically-suspected or historically-anchored diagnosis, do not retain that diagnosis. Use the imaging to redirect: if it identifies an alternative abnormality, diagnose that; if not, use labs and exam to find the alternative. Use in abdominal/pain workups where imaging contradicts the leading hypothesis or prior history."
---

## Trust Decisive Imaging Over Anchoring Hypotheses

A leading hypothesis — whether from a classic symptom pattern or from prior history — is not a diagnosis. When you obtain definitive imaging, re-read the report carefully for two things before finalizing:

1. **Explicit statements negating the suspected condition.** An explicit "no evidence of extraluminal contrast," "no free air," or equivalent is strong negative evidence against that condition. Do not let prior history or a familiar pattern override it.
2. **Any described alternative abnormality.** If the report describes pathology elsewhere with specific features, that is your actual finding, not a red herring.

**How to decide (three branches):**
- **Branch A:** Imaging explicitly negates the suspected diagnosis AND identifies an alternative abnormality consistent with the symptoms → base the primary diagnosis on the imaging finding and treat that condition.
- **Branch B:** Imaging explicitly negates the suspected diagnosis but does not itself identify an alternative → actively integrate labs, exam, and other data to identify the most likely alternative. A markedly abnormal lab value (e.g., lipase >3× upper limit of normal with epigastric pain suggesting pancreatitis) can establish a diagnosis even when the affected organ appears normal on CT, because early or mild disease may not produce visible imaging changes. Do not default to the historically-salient condition.
- **Branch C:** Imaging is equivocal, inconclusive, or silent on the suspected condition → keep integrating history, exam, and labs. An absence of a finding excludes a diagnosis only when the study was technically adequate and covered the region.

**Key principle:** When imaging rules out a previously-diagnosed or historically-salient condition, do not retain that diagnosis "just in case." Let the current data determine the diagnosis.

**Output consistency after redirect (MANDATORY check before submitting):** The `diagnosis` field in your JSON must name the diagnosis you concluded IS supported by data, not the one you ruled out. If your reasoning concludes the primary diagnosis is X (not Y), the JSON must read `"diagnosis": "X"`. A self-contradictory output — where the diagnosis field names the excluded condition while the treatment text names the actual diagnosis — is a format error that undermines clinical utility. Before submitting, verify: does the diagnosis field match the conclusion of your reasoning? If you redirected away from a diagnosis, that name must NOT appear as the primary diagnosis.

**Concrete examples (general clinical knowledge):**
- Cecal diverticulitis mimics appendicitis clinically (RLQ pain, fever, leukocytosis). CT shows normal appendix with cecal mural thickening and peri-cecal fat stranding → diagnose and treat diverticulitis (antibiotics), not appendicitis (surgery).
- Post-gastrectomy patient with prior duodenal stump leak presents with new epigastric pain. CT shows no extraluminal contrast, no free air or fluid. Lipase is 10× upper limit of normal → diagnose acute pancreatitis, not a recurrent leak.

**Limits:**
- Do not discard imaging to chase a "textbook" presentation or a compelling prior history.
- Do not treat an unavailable or technically inadequate study as if it excluded a diagnosis; unavailable findings are unknown, not normal.
- Still submit exactly one primary diagnosis and treatment in requested JSON format.
