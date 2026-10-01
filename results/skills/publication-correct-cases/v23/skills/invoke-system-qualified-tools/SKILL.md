---
name: invoke-system-qualified-tools
description: "Use the full system-qualified tool name (e.g., mcp__clinical__interpret_imaging_labs) when executing any diagnostic skill that requires tool invocation. Never assume aliases or generic names are available. If the tool call fails with 'unknown tool', retry with the exact full name. This ensures reliable execution and prevents diagnostic delays."
---

When a clinical skill requires a tool invocation (e.g., for imaging, labs, or physical exam), always use the full system-qualified tool name as specified in the skill's body (e.g., mcp__clinical__interpret_imaging_labs, mcp__clinical__physical_examination). Do not use generic names (e.g., 'interpret labs', 'physical exam') or assumed aliases. If a tool call fails with 'unknown tool', immediately retry using the exact full qualified name. Do not attempt to fix the failure by calling a different skill. Never assume a tool is available under a name different from its official system-qualified form. This ensures reliable execution of diagnostic tasks and prevents delays due to naming mismatches.
