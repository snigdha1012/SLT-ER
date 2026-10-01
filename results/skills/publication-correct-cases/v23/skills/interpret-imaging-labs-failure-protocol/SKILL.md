---
name: interpret-imaging-labs-failure-protocol
description: "When the tool mcp__clinical__interpret_imaging_labs fails, manually assess CT imaging for dilated appendix with fat stranding, appendicolith, and clinical correlation with RLQ pain, leukocytosis, and nausea. Use full system-qualified tool names to retrieve data. Proceed with diagnosis if all criteria are met."
---

When the tool `mcp__clinical__interpret_imaging_labs` fails with 'unknown tool' or similar error, do not retry generic tool skills. Instead, manually evaluate the CT imaging report for:

1. Dilated appendix (≥6 mm in diameter)
2. Periappendiceal fat stranding
3. Appendicolith (high-density focus at base)
4. Absence of perforation signs (no free air or rim-enhancing fluid)

Correlate these findings with clinical criteria:
- Migration of pain to RLQ
- Rebound tenderness and guarding in RLQ
- Leukocytosis (WBC >11 K/uL)
- Nausea or vomiting

If all imaging and clinical criteria are met, diagnose acute appendicitis with abscess. If any criterion is missing, consider alternative diagnoses. Use full system-qualified tool names (e.g., `mcp__clinical__imaging`, `mcp__clinical__laboratory_tests`) to retrieve data. Avoid repeating failed tool calls. This protocol ensures diagnostic continuity when the primary tool fails.
