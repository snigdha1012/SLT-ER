---
name: commit-when-evidence-sufficient
description: "Load when you have obtained key diagnostic evidence (imaging, labs, exam) that clearly supports a single diagnosis, to ensure you commit to the final JSON answer promptly rather than continuing to gather marginal data or re-processing already-loaded skills. Also load at case start to get data-gathering efficiency rules."
---

## Committing to your answer when evidence is sufficient

### How to commit

Committing to your answer means writing the final JSON response directly as text. It is not a tool call. Do not call `commit-when-evidence-sufficient` — or any other skill name — as a tool to 'commit'; that returns "Error: unknown tool" and wastes a step. When your evidence is sufficient, simply emit the final JSON.

### Data-gathering efficiency (if loaded before obtaining data)

If you loaded this skill at the start of a case before obtaining clinical data, apply these rules while you gather evidence:

- **Use the `skill` tool exclusively to load skills.** Never call a skill name as a tool directly. The system reminder lists available skills; to load one, call the `skill` tool with `{"name": "<skill-name>"}`. Calling a skill name as a tool returns "Error: unknown tool" and wastes a step.
- **Use the full MCP-qualified name for clinical data tools.** Clinical tools must be called with their full qualified name (e.g., `mcp__clinical__laboratory_tests`, `mcp__clinical__imaging`, `mcp__clinical__physical_examination`), not a bare name (e.g., `laboratory_tests`). A bare name returns "unknown tool" and wastes a step. Do not attempt to load a clinical tool as a skill; it will return "invalid skill name."
- **Load at most one additional skill while gathering data.** For a straightforward presentation (single region of pain, clear history), you likely need no additional skill. Add one only for genuinely ambiguous presentations or suspected comorbidity confounds that would change your interpretation of labs or imaging.
- **Get clinical data before loading more skills.** If you have already loaded one skill and are about to load another before obtaining any imaging or labs, stop and get the data first.
- **Do not re-request data already in context.** If the history narrative documents imaging findings or lab values, or a previous tool call returned them, do not call tools to re-retrieve the same data.
- **Do not request analytes already included in a panel you have ordered.** A CMP includes ALT, AST, ALP, bilirubin, creatinine, sodium, potassium, chloride, CO2/bicarbonate, glucose, calcium, and BUN. Do not separately request individual analytes from a panel already in your results.

### When to stop and write the final JSON

Once a definitive imaging study identifies specific pathology consistent with the clinical presentation, and labs and exam are compatible, you have sufficient evidence. Stop gathering marginal data and write the final answer.

Concretely, proceed to your final answer when:
- Imaging identifies a specific, named pathology (e.g., "diverticulitis with perforation," "appendicitis with periappendiceal fluid") that matches the clinical picture
- Labs are directionally compatible (e.g., leukocytosis for infection/inflammation, normal lipase excluding pancreatitis)
- Physical exam localizes to the same region as the imaging

Do not delay the answer to re-process skills, gather additional labs of marginal value, or re-verify findings already in your context.

### Treat history-narrative findings as available data

Imaging results and lab values already documented in the patient history narrative (e.g., "RUQ U/S showed a gallstone impacted at the gallbladder neck," "CT showed gallbladder wall thickening") are your evidence. Do not waste steps calling imaging or lab tools to re-retrieve a study already described in the history. Only request new imaging or labs when you need a different modality, a different region, or data not already present in the narrative.

### Do not call skill names as clinical tools

Skill names (e.g., `imaging-contradicts-diagnosis`, `retry-unrecognized-lab-names`, and this skill's own name `commit-when-evidence-sufficient`) are not callable clinical tools. They are loaded via the `skill` tool. Calling a skill name directly as a tool returns "Error: unknown tool" and wastes a step. Once a skill is loaded, its instructions are in your context — follow them without re-calling.

### Do not re-load a skill already in context

If a skill's content already appears earlier in your conversation from a previous `skill` tool call, do not call the `skill` tool for it again. Its instructions are already available. Re-loading wastes a step and can cause confusion.

### Step budget awareness

Track how many tool-calling steps you have used. If you have gathered the key evidence (imaging + labs + exam) and have not yet written your final answer, prioritize writing it now. The final response must be valid JSON with the required fields. An incomplete or missing answer scores zero regardless of the quality of your reasoning.

### Limits

- This does not mean rushing a genuinely uncertain case. If critical evidence is missing (no imaging for a surgical abdomen, no labs for a septic patient), gathering that data is appropriate and takes priority.
- The threshold for "sufficient evidence" is a judgment call; a clearly positive CT with compatible labs and exam is sufficient for most diagnoses, but equivocal findings or competing diagnoses may warrant one more targeted test.
- History-narrative findings may be incomplete or imprecise compared to a full radiology report. If the narrative mentions a study without giving enough detail to confirm or exclude your leading diagnosis, requesting the full report via the imaging tool is appropriate.
- The data-gathering efficiency rules are guidance for step economy; they do not override the need to obtain critical evidence. If a second skill would genuinely change your diagnostic approach (e.g., a comorbidity that confounds a key lab), loading it is appropriate even before data is complete.
