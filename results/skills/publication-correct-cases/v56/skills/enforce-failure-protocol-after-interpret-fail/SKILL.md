---
name: enforce-failure-protocol-after-interpret-fail
description: "When mcp__clinical__interpret_imaging_labs fails, immediately use interpret-imaging-labs-failure-protocol with full system-qualified names. Do not attempt to load recovery skills like verify-tool-name-in-catalog, handle-tool-call-failure, or fall-back-to-interpret-imaging-labs-on-tool-fail. This ensures diagnostic continuity and prevents invalid tool chains."
---

When `mcp__clinical__interpret_imaging_labs` fails with 'unknown tool' or similar error, do not attempt to recover using recovery skills such as `verify-tool-name-in-catalog`, `handle-tool-call-failure`, or `fall-back-to-interpret-imaging-labs-on-tool-fail`. Instead, immediately invoke `mcp__clinical__imaging` with `region=Abdomen` and `modality=CT`, and `mcp__clinical__laboratory_tests` with `tests=["WBC"]`, using their full system-qualified names. Manually assess for:

1. Dilated appendix (≥6 mm in diameter)
2. Periappendiceal fat stranding
3. Appendicolith (high-density focus at the base)
4. Abscess: rim-enhancing fluid collection with air or significant mass effect near the appendix, even if not explicitly labeled

Correlate with clinical criteria:
- Migration of pain to RLQ
- Rebound tenderness and guarding in RLQ
- Leukocytosis (WBC >11 K/uL)
- Nausea or vomiting

If all criteria are met, diagnose acute appendicitis. If any are missing, consider alternative diagnoses. Use full system-qualified tool names to avoid invocation failures. This protocol ensures diagnostic continuity when the primary tool fails, prevents unnecessary delays, and avoids reliance on non-existent recovery skills.
