---
name: cholecystitis-imaging-confirmation-required
description: "When RUQ pain is present, do not load cholecystitis skills unless imaging shows gallstones, wall thickening, or pericholecystic fluid. If imaging is missing, re-request RUQ ultrasound immediately. After confirming pathology, invoke `imaging-interpretation-tool-activation`."
---

When a patient presents with right upper quadrant (RUQ) abdominal pain, do not load any cholecystitis-specific diagnostic skill unless imaging shows gallbladder stones, wall thickening (>3 mm), pericholecystic fluid, or sonographic Murphy's sign. If imaging is unavailable or shows no pathology, immediately re-request imaging with region 'Right Upper Quadrant' and modality 'Ultrasound'. Do not proceed with diagnosis unless confirmed pathology is found. After confirming pathology, immediately invoke `imaging-interpretation-tool-activation` to finalize the diagnosis without re-requesting imaging or escalating. This prevents overdiagnosis and ensures diagnostic certainty.
