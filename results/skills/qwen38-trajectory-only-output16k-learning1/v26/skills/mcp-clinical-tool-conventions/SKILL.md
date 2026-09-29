---
name: mcp-clinical-tool-conventions
description: "When calling clinical tools (physical exam, labs, imaging) in this MCP environment, use the correct naming prefix, select the appropriate imaging modality for the clinical question, handle unavailable results efficiently, and avoid redundant imaging when a CT has already covered the relevant organs or regions."
---

## Tool naming

- All clinical tools in this environment use the `mcp__clinical__` prefix. Examples:
  - `mcp__clinical__physical_examination`
  - `mcp__clinical__laboratory_tests`
  - `mcp__clinical__imaging`
- If a call returns "unknown tool," retry immediately with the correct prefix.

## Lab test name handling

- The `mcp__clinical__laboratory_tests` tool accepts a `tests` array of test names.
- If a requested name returns status "Not available or name not recognized," it returns a `catalog_suggestions` list. Try **at most one** alternative from that list, and never re-try a suggestion you have already attempted (the list can repeat itself or loop).
- If that single alternative also fails, stop and proceed without the test. Do not cycle through further synonyms or re-issue the same test name. Each wasted retry costs a model step.
- A single unavailable lab (e.g., CRP, lipase) does not change the diagnostic plan when other evidence (imaging, exam findings, other labs) is sufficient to support or exclude a diagnosis. Move on rather than spending extra turns chasing an unavailable test.

## Imaging

- `mcp__clinical__imaging` takes `region` and `modality` parameters.
- Select the modality based on the primary clinical question:
  - **Suspected biliary pathology** (cholecystitis, choledocholithiasis, gallstones, biliary colic): right upper quadrant **ultrasound** is the preferred first-line modality.
  - **Suspected appendicitis or other acute abdominal pathology** where biliary disease is not the primary concern: CT abdomen/pelvis with contrast is the definitive first-line modality.
- **Avoid redundant imaging after a definitive CT:** A CT abdomen/pelvis with contrast covers the gallbladder, pancreas, kidneys, bowel, and other abdominal/pelvic organs. If the CT provides a definitive finding for the primary concern AND explicitly reports other organs in the differential as unremarkable (e.g., "gallbladder unremarkable"), do not order additional targeted imaging for those organs. Reserve follow-up imaging for cases where the CT was equivocal, the clinical picture is inconsistent with the imaging, or a specific finding requires better characterization (e.g., a small non-calcified gallstone not well seen on CT).
- **Multi-region exam names:** When a CT report's `exam_name` explicitly covers multiple regions (e.g., "CT ABD & PELVIS WITH CONTRAST"), ALL regions named in the exam are already covered by that single study. Do not call imaging for any of those regions separately (e.g., do not call region "Pelvis" after already receiving a "CT ABD & PELVIS" report). The findings for all covered regions are in the report text you already have.
- **Fallback when imaging is unavailable:** If an imaging call returns "No further report available for this region and modality," try an alternative modality that is appropriate to the clinical question before proceeding to a final diagnosis. For example, if CT abdomen is unavailable for a biliary workup, try ultrasound of the RUQ. If no imaging can be obtained, state that explicitly in your reasoning and rely on the strongest available clinical and laboratory evidence.
- Do not re-call imaging for a region/modality whose report is already visible in the conversation. The report text remains in context; apply your interpretation directly without re-fetching.
