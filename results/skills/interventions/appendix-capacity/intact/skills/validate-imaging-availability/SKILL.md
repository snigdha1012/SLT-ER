---
name: validate-imaging-availability
description: "Before applying any imaging-based diagnostic skill, confirm the imaging report is available using mcp__clinical__imaging. If unavailable, do not apply the skill and instead request the imaging or use alternative clinical findings. Do not assume imaging was performed or that findings exist."
---

Before applying any skill that depends on imaging findings—such as fat stranding, wall thickening, or fluid collections—first confirm that a report is available using the `mcp__clinical__imaging` tool. If the report status is 'No further report available' or equivalent, do not apply the skill. Instead, request the imaging or base diagnosis on clinical, laboratory, or physical exam findings. This rule prevents false-positive diagnoses based on missing or unconfirmed data. Apply this skill before any imaging-based diagnosis, including those for pancreatitis, cholecystitis, diverticulitis, and abscess. It is especially critical when a skill name is invoked directly or when a diagnosis is proposed without confirming imaging availability. Never assume imaging was performed or that findings are present based on user mention alone.
