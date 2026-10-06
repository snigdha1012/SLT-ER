---
name: physical-exam-tool-enforcement
description: "When a tool call fails with 'unknown tool' and the tool name matches a known skill in the catalog, retry the skill load using the `skill` tool. This ensures critical tools are properly loaded before use, preventing workflow interruptions. Apply this rule after any tool failure with 'unknown tool'."
---

When a physical examination is required, always use the tool `mcp__clinical__physical_examination` to place the order. Do not use `physical_examination`—it is unsupported and will cause an error. This rule applies even if prior cases used a different name or if the task appears simple. This ensures no critical examination is blocked due to a tool name mismatch. The correct tool name contains two underscores: `mcp__clinical__physical_examination`. Apply this rule immediately before initiating any physical exam—do not attempt alternative names. If the tool is not available, retry using this exact name. This skill must be activated and followed before any physical examination is conducted.

If a tool call returns an 'unknown tool' error and the tool name matches a known skill in the catalog, retry loading the skill using the `skill` tool with the exact name. This prevents workflow interruption due to missing skill load and ensures proper tool invocation. Do not attempt other tools or manual names. Apply this retry rule after any failure with 'unknown tool'. The skill catalog is persistent; a failed load is temporary and should be retried immediately.
