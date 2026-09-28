---
name: lab-test-name-standardization
description: "Use when a lab test request fails due to unrecognized name or unavailable status. Standardize test names using catalog suggestions and retry with corrected nomenclature. Apply when testing for C. difficile, tuberculosis, or other conditions with multiple common names. Do not proceed to diagnosis until a valid test is requested."
---

# When a requested lab test returns 'Not available or name not recognized' and catalogs provide suggestions:

- Extract the list of suggested test names from the error response.
- Match the intended test to the most likely correct name using clinical context (e.g., 'C difficile PCR' is commonly requested for CDI).
- Reissue the test request using the corrected name.
- Use the `resilient-lab-request` skill if multiple attempts are needed.
- If no match is found after reviewing suggestions, proceed with clinical diagnosis based on history, exam, and imaging, but document the test failure.
- Avoid repeating the same invalid name.
- Do not proceed to diagnosis without a confirmed test result if the test is critical (e.g., C. difficile in a patient with diarrhea and recent antibiotics).
- Use this skill to prevent diagnostic delay caused by naming inconsistencies in the lab catalog.
- This skill is not a substitute for missing data but ensures robust test request execution.
