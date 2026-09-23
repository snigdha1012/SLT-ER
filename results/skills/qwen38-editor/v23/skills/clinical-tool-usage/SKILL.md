---
name: clinical-tool-usage
description: "Load when calling any clinical tool (physical exam, labs, imaging) to use correct naming and avoid wasted retries on unavailable tests."
---

## Clinical Tool Naming

All clinical tools use the prefix `mcp__clinical__`. Always call them with the full name:
- `mcp__clinical__physical_examination`
- `mcp__clinical__laboratory_tests`
- `mcp__clinical__imaging`

Do not call them without the prefix (e.g., `physical_examination` will error).

## Lab Test Name Fallback Strategy

When a requested lab test returns "Not available or name not recognized":
1. Check the returned `catalog_suggestions` for a plausible alternative name.
2. Try at most one alternative from the suggestions.
3. If that also fails, stop retrying that test and proceed to the next diagnostic step (e.g., imaging). Do not loop through multiple suggestions.

This avoids wasting steps on tests that may simply not be available in the current environment.

## General Efficiency

- Batch related lab tests in a single `mcp__clinical__laboratory_tests` call (e.g., `["CBC", "CMP", "Lipase"]`).
- If the clinical picture strongly suggests a specific diagnosis and imaging is available, do not delay imaging to exhaust unavailable lab tests.
- CRP may not be available; rely on WBC count and clinical findings when it cannot be obtained.
