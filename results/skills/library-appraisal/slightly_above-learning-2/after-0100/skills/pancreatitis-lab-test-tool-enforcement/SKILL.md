---
name: pancreatitis-lab-test-tool-enforcement
description: "When a pancreatitis-related skill is active and lab testing is needed, always use the exact tool name mcp__clinical__laboratory_tests (with double underscore). This ensures test order is processed correctly."
---

When a pancreatitis-related skill (e.g., `pancreatitis-lipase-10x-uln-with-risk-factors`, `pancreatitis-lipase-early-evaluation`, `pancreatitis-lipase-elevated-post-surgical`) is loaded, and a laboratory test is required to confirm diagnosis (e.g., lipase, amylase), always use the `mcp__clinical__laboratory_tests` tool to place the order. Do not use `laboratory_tests`—it is unsupported and will cause an error. This rule applies even if the task context appears simple or similar to prior cases. This ensures no critical test is blocked due to a tool invocation error. The correct tool must be used to maintain diagnostic validity in pancreatitis cases with risk factors. **The tool name contains two underscores: `mcp__clinical__laboratory_tests` (not `mcp__clinical__laboratory_tests` or any variant).**
