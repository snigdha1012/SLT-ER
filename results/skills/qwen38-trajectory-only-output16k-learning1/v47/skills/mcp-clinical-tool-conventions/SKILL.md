---
name: mcp-clinical-tool-conventions
description: "When calling clinical tools (physical exam, labs, imaging) in this MCP environment, use the correct naming prefix, select the appropriate imaging modality for the clinical question (including pregnancy-specific guidance), handle unavailable results efficiently, avoid redundant calls, and recognize that panel results already contain their component values."
---

## Tool naming

- All clinical tools use the `mcp__clinical__` prefix (e.g., `mcp__clinical__physical_examination`, `mcp__clinical__laboratory_tests`, `mcp__clinical__imaging`). If a call returns "unknown tool," retry with the correct prefix.

## Lab test name handling

- `mcp__clinical__laboratory_tests` accepts a `tests` array. If a name returns "Not available or name not recognized," it returns `catalog_suggestions`. Try **at most one** alternative; never re-try a suggestion already attempted.
- If that also fails, stop and proceed without the test. A single unavailable lab does not change the diagnostic plan when other evidence is sufficient.
- **Panel results contain their component values.** A CMP result already includes individual bilirubin, ALP, AST, ALT, sodium, potassium, chloride, bicarbonate, glucose, calcium, BUN, and creatinine. Do not re-request individual tests that were already returned as part of a panel in the same session. Check the panel response before making additional lab calls.

## Imaging

- `mcp__clinical__imaging` takes `region` and `modality` parameters. Select modality by clinical question:
  - **Suspected biliary pathology:** RUQ **ultrasound** first-line.
  - **Suspected appendicitis or acute abdominal pathology** (non-pregnant): CT abdomen/pelvis with contrast.
  - **Reproductive-age patient with possible pregnancy and abdominal/pelvic pain:** pelvic **ultrasound** is preferred over CT (avoids radiation, better for early ectopic). Obtain quantitative beta-hCG as the most important lab. A stable patient without US confirmation of ectopic needs OB/GYN consult + serial beta-hCG, not emergent surgery.
- **Avoid redundant imaging after a definitive CT:** A CT abdomen/pelvis with contrast covers gallbladder, pancreas, kidneys, bowel, and pelvic organs. If the CT provides a definitive finding AND explicitly reports other organs as unremarkable, do not order additional targeted imaging. Reserve follow-up for equivocal CT, inconsistent clinical picture, or a finding requiring better characterization.
- **Multi-region exam names:** If the `exam_name` covers multiple regions (e.g., "CT ABD & PELVIS WITH CONTRAST"), all named regions are covered.
- **Fallback when imaging is unavailable:** If a call returns "No further report available," try an alternative modality appropriate for the clinical question. If no imaging can be obtained, state this explicitly and rely on clinical/laboratory evidence.
- **Imaging findings in the patient history are valid evidence.** Apply them even when the full report is not retrievable.
- Do not re-call imaging for a region/modality whose report is already visible in the conversation.
