---
name: skill-usage-protocol
description: "When using a diagnostic skill for validation, apply its logic directly after loading it via `skill`. Never invoke the skill as a tool, as this causes a runtime error. Load the skill to access its instructions, then follow the reasoning to validate data. This prevents unknown tool errors and ensures correct execution."
---

When a diagnostic skill (e.g., `lab-value-validation-for-etiologic-diagnosis`) is required for validation, first load it using the `skill` tool. Then, follow its instructions directly to validate the data (e.g., check if lab value exceeds reference range). Do not call the skill as a tool. This prevents runtime errors such as 'unknown tool'. Use the skill's logic only—do not invoke it. This applies to all skills used for reasoning, not just lab validation. Use this protocol when a skill is needed to validate data, even if it is designed for diagnostic use.
