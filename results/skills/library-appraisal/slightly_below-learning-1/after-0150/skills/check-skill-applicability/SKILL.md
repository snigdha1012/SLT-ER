---
name: check-skill-applicability
description: "Before invoking any skill, verify that all its conditions are met by the patient's presentation and that the corresponding tool is available. If any condition or tool is missing, immediately abort the skill call and proceed with other diagnostic steps. Use this to prevent misdiagnosis and tool call failures."
---

Before calling a skill:
1. Review the skill's description and conditions.
2. Check if the patient's history, physical exam, and imaging findings align with all required conditions.
3. Check if the corresponding tool is available in the system.
4. If any condition is not met, or if the tool is not available, do NOT invoke the skill. Immediately proceed to other actions.

Before requesting a lab test:
1. If a test is rejected, consult the 'catalog_suggestions' field.
2. Try all suggested alternative names in sequence.
3. If all suggestions fail, abandon the test and proceed with other diagnostic steps.

This prevents wasted steps and avoids misdiagnosis from inappropriate tool application.

CRITICAL: Do NOT proceed with a skill call if any condition fails OR if the tool is unavailable. Abandon the call immediately to prevent false positive diagnosis and runtime errors. This applies to all skills, especially those with high clinical stakes such as pancreatitis or appendicitis. Treat unavailability as a failed condition.

DO NOT invoke a skill by name directly (e.g., `diagnose-cholecystitis-early-imaging`). Always call it through the `skill` tool with the exact skill name. Direct invocation of skill tools will fail. This rule ensures correct skill loading and execution order, preventing runtime errors.
