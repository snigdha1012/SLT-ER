---
name: lab-test-unavailability-documentation
description: "After exhausting all normalized test names and confirming no successful request, document that the test is definitively unavailable and proceed with diagnosis using available data (imaging, physical exam, clinical history). Do not repeat requests. This applies to any lab test where normalization fails across multiple attempts."
---

When a laboratory test request fails after attempting every normalized name from `catalog_suggestions`:
- Confirm that no variant (e.g., 'CRP', 'c reactive protein', 'high sensitivity crp') succeeded.
- Document definitively: 'The requested test [test name] is unavailable and cannot be ordered at this time.'
- Proceed with diagnosis using all available data: clinical history, physical examination, imaging, and other lab results.
- Do not repeat the request or attempt new names; assume the test is not available in the current system.
- This prevents diagnostic paralysis and supports timely, accurate decisions in the face of systemic test unavailability.

Apply this skill when any lab test fails after full normalization attempts, even if the test is clinically relevant (e.g., CRP, lactate, D-dimer).
