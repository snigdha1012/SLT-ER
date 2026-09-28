---
name: prevent-diagnosis-with-missing-labs
description: "Before finalizing any diagnosis, if key laboratory tests (e.g., amylase, CRP) remain unavailable after two or more attempts with corrected names, explicitly state the diagnostic limitation and prohibit diagnosis commitment. Do not proceed to diagnosis until the absence of these tests is documented and acknowledged."
---

1. After two or more failed attempts to order key lab tests (e.g., amylase, CRP) using corrected names from catalog suggestions, verify that the 'handle-lab-test-failure' skill has been invoked and its output is acknowledged.
2. Explicitly state: 'I have attempted to order [test name] twice with corrected names, but it remains unavailable. The [test name] test could not be obtained, and the diagnosis is limited by missing laboratory evidence.'
3. Only after this explicit acknowledgment, may you proceed to finalizing a diagnosis.
4. If the failure is acknowledged but clinical and imaging findings are inconsistent (e.g., no peripancreatic stranding, normal pancreas on CT), do not commit to a diagnosis of acute pancreatitis or similar condition.
5. Recommend follow-up testing, repeat imaging, or consultation before confirming a diagnosis based on incomplete evidence.
