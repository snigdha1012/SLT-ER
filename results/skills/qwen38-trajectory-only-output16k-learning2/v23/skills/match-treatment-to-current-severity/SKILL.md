---
name: match-treatment-to-current-severity
description: "Load when writing the treatment field of your final JSON answer for a critically ill or surgical patient. Ensures the treatment plan reflects the current documented clinical severity rather than using conditional language that assumes a less severe or future state."
---

## Matching treatment urgency to current clinical severity

When writing the treatment field for a critically ill patient, the treatment plan must reflect the **current documented severity**, not a hypothetical milder state or a future worsening.

### Core rule

If a sign of a surgical or septic emergency is **already documented** in the patient's current data (exam, imaging, labs), the corresponding intervention must be part of the **immediate treatment plan**, not a conditional future action.

### Pattern to watch for

A red flag in your own treatment text: you wrote "antibiotics if X worsens" or "surgery if Y develops" where X or Y is **already present in the documented findings**. This is backwards. Revise to name the intervention as an immediate action.

Examples:
- **Peritonitis already documented on exam** → surgical consultation and IV broad-spectrum antibiotics are part of the immediate plan, not "antibiotics if peritonitis worsens."
- **Free air on imaging** → emergent surgical intervention, not "monitor for worsening."
- **Hemodynamic instability (hypotension despite fluid resuscitation) with a surgical abdomen** → urgent surgical exploration + resuscitation, not "close monitoring."
- **Sepsis with organ failure** → vasopressors + source control + antibiotics as the immediate plan.

### How to apply

1. Before finalizing the treatment field, identify the **most severe documented finding** (e.g., "diffuse peritonitis," "lactate 6," "hypotension despite 3 L fluids").
2. Scan your draft treatment for conditional phrases ("if X worsens," "if signs of Y develop," "monitor for Z").
3. For each conditional, ask: "Is the condition already met by the current documented findings?" If yes, convert that intervention to an immediate action in the treatment plan.
4. Name the specific intervention (e.g., "urgent surgical exploration," "IV broad-spectrum antibiotics," "vasopressor support") rather than a generic monitoring plan when the documented findings already meet the threshold.

### SBO-specific note

In small bowel obstruction, the presence of **peritonitis, hemodynamic instability, or a high lactate that fails to improve with resuscitation** shifts management from a conservative trial (NPO, NGT, observation) toward **urgent surgical intervention**. A partial SBO without these danger signs may appropriately be managed conservatively; the same obstruction with peritonitis should not be.

### Limits

- This does not mean every treatment must be maximally aggressive. If findings are genuinely equivocal and no emergency threshold is met, a conservative plan with monitoring is appropriate.
- Supportive measures (NPO, IV fluids, NGT) remain appropriate alongside surgical intervention; they are not mutually exclusive and should still be listed.
- This skill addresses **treatment framing**, not diagnosis selection. Use the diagnostic skills to determine the correct diagnosis first; this skill ensures the treatment matches the severity you have documented.
