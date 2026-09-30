---
name: match-treatment-to-current-severity
description: "Load when writing the treatment field of your final JSON answer for a critically ill or surgical patient. Ensures the treatment plan reflects the current documented clinical severity and state (including already-completed interventions visible on imaging) rather than using conditional language or proposing procedures already performed. Also verifies treatment-disease consistency."
---

## Matching treatment urgency to current clinical severity

When writing the treatment field for a critically ill patient, the treatment plan must reflect the **current documented severity and state**, not a hypothetical milder state or a future worsening.

### Core rule

If a sign of a surgical or septic emergency is **already documented** in the patient's current data (exam, imaging, labs), the corresponding intervention must be part of the **immediate treatment plan**, not a conditional future action.

### Recognizing already-completed interventions in imaging

When imaging shows a device or catheter in situ related to the acute process (e.g., percutaneous cholecystostomy tube, percutaneous drain, chest tube), that intervention has **already been performed**. Do not list it as a new treatment action. Acknowledge the current state, list ongoing medical management, and specify the planned definitive intervention with timing. Only apply when the device is anatomically related to the acute diagnosis.

### Pattern to watch for

A red flag: you wrote "antibiotics if X worsens" or "surgery if Y develops" where X or Y is **already present in the documented findings**. Revise to name the intervention as an immediate action.

### How to apply

1. Identify the **most severe documented finding** (e.g., "diffuse peritonitis," "lactate 6").
2. Scan your draft treatment for conditional phrases ("if X worsens," "monitor for Z").
3. For each conditional, ask: "Is the condition already met?" If yes, convert to an immediate action.
4. **Check imaging for in-situ devices** related to the acute process. If found, adjust treatment to acknowledge the completed intervention and describe the next planned step.

### Treatment appropriateness checks

Before finalizing, verify each proposed intervention is supported by documented evidence:

- **Antibiotics in acute pancreatitis:** Do NOT recommend prophylactic antibiotics based on elevated CRP, WBC, or peripancreatic inflammation alone — these are expected features of the disease itself. Antibiotics are indicated only for: (1) confirmed/suspected infected necrosis (gas in a collection, positive culture, or deterioration after initial improvement with new fever), or (2) documented concurrent infection. If the patient is afebrile with uniform enhancement and no necrosis on CT, omit antibiotics.
- **Invasive procedures without indication:** If imaging explicitly negates the prerequisite finding (e.g., no CBD dilation, no gallstone), do not list the procedure even conditionally — it implies an unsupported etiology.
- **Diagnosis-treatment consistency:** The treatment must address the conditions named in your diagnosis. If you find yourself recommending treatment for a condition not in your diagnosis (e.g., "antibiotics for presumed cholangitis" when the diagnosis is cholecystitis), verify that condition is independently supported by the documented evidence (fever, leukocytosis, rising LFTs, positive imaging). If supported, add it to the diagnosis; if not, remove it from the treatment. Do not introduce new conditions in the treatment field without diagnostic support.

### SBO-specific note

In SBO, **peritonitis, hemodynamic instability, or a high lactate that fails to improve with resuscitation** shifts management from conservative trial toward **urgent surgical intervention**.

### Limits

- This does not mean every treatment must be maximally aggressive. If findings are genuinely equivocal, a conservative plan with monitoring is appropriate.
- This skill addresses **treatment framing**, not diagnosis selection.
- A device unrelated to the current acute process does not trigger the already-completed intervention rule.
- The antibiotic rule does not prevent recommending antibiotics when a concurrent infection is independently documented.
