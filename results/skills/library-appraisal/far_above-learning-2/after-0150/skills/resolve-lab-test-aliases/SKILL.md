---
name: resolve-lab-test-aliases
description: "Use when a lab test request fails due to unrecognized name; map common aliases to standard names and retry immediately. Apply after every failed test request, even if the original name was attempted."
---

When the `mcp__clinical__laboratory_tests` tool returns 'Not available or name not recognized' for a requested test, invoke this skill to resolve the name. Use the following mapping: 'CRP' → 'C reactive protein', 'c reactive protein' → 'C reactive protein', 'high sensitivity crp' → 'C reactive protein', 'C reactive protein crp' → 'C reactive protein', 'Lipase' → 'Lipase', 'i' → 'Lipase', 'l' → 'Lipase'. If the suggested name is still not recognized, retry the original request with the resolved name. Apply this skill immediately after a failed test request, even if the original name was previously attempted. Do not skip the skill just because the original request failed; it is designed to resolve known alias issues. Always use the resolved name in the next `mcp__clinical__laboratory_tests` call. This ensures all lab test requests are robust to naming variations.
