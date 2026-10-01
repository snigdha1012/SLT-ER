---
name: require-imaging-confirmation
description: "Before applying any imaging-based diagnosis skill, verify that a complete and relevant imaging report is available. If no report exists or is incomplete, do not proceed with the diagnosis. Instead, request or verify imaging before finalizing the diagnosis."
---

Before applying any skill that depends on imaging findings (e.g., 'diagnose-diverticulitis-with-microperforation', 'diagnose-appendicitis-with-microperforation'), explicitly check that a complete imaging report for the relevant region and modality is available. If the system returns 'No further report available' or similar, do not proceed with the diagnosis. Instead, initiate a follow-up request to confirm whether imaging was performed, or clarify the status. Never assume imaging was done or interpret absent data as negative. This prevents diagnostic errors due to missing or unreported imaging, which is a critical error in patient safety. Apply this step immediately after a tool call returns no imaging report, even if the skill has been loaded.
