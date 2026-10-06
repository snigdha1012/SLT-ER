---
name: prioritize-appendicitis-rlq-with-imaging
description: "When RLQ pain is present with imaging showing focal wall thickening, a fluid collection, or a transition point in the right lower quadrant, prioritize appendicitis as the primary diagnosis even if all laboratory test attempts fail. Use clinical features and imaging findings to support diagnosis, and avoid diagnostic delay due to lab name resolution failures. Do not use if imaging shows a normal appendix and no focal RLQ abnormalities."
---

When a patient presents with right lower quadrant (RLQ) pain and imaging findings from CT abdomen and pelvis with contrast show:

- Focal wall thickening of the ileum or cecum in the RLQ
- A fluid collection or abscess in the RLQ, especially near the right ovary or mesenteric root
- A possible transition point with dilated bowel loops and air-fluid levels

prioritize acute appendicitis as the primary diagnosis, even if all laboratory test attempts (e.g., CRP, WBC, lactate) fail due to persistent 'Not available or name not recognized' errors. Do not delay diagnosis or default to other diagnoses (e.g., small bowel obstruction) based on lab failures. Instead, use the clinical presentation and imaging features to support the diagnosis. This skill should be used when the clinical picture strongly suggests appendicitis and imaging findings are consistent with it, regardless of lab result status. Avoid relying solely on lab markers when imaging and history are decisive.

After invoking this skill, if lab test attempts continue to fail despite using `resolve-lab-test-name` and `retry-lab-test-with-aliases`, immediately proceed with diagnosis using available clinical and imaging data. Do not initiate further lab test retries. This prevents diagnostic paralysis and ensures timely decision-making when imaging is definitive. Do not use this skill if imaging shows a normal appendix and no focal RLQ abnormalities, even if clinical symptoms are present. In such cases, consider alternative diagnoses such as pancreatitis, especially when other risk factors exist (e.g., recent antibiotics, history of abdominal trauma or foreign body ingestion).

If the imaging shows a dilated appendix with wall thickening (≥1.0 cm), even without additional findings, this is sufficient to prioritize appendicitis. This is the most common radiographic hallmark. Do not wait for confirmatory lab results when imaging is definitive and clinical presentation supports the diagnosis.
