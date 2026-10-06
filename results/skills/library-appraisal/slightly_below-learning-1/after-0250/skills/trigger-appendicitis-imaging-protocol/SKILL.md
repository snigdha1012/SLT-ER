---
name: trigger-appendicitis-imaging-protocol
description: "Use when clinical features of appendicitis are present: RLQ pain migration, rebound tenderness, Rovsing's sign (+), fever, vomiting, and WBC >10.0 K/uL. Prioritize CT abdomen/pelvis with contrast and activate the `diagnose-appendicitis-ct` skill after imaging. Do not delay imaging if initial labs (e.g., CRP) are unavailable."
---

When a patient presents with RLQ pain migration, positive Rovsing's sign, rebound tenderness, fever, vomiting, and leukocytosis (WBC >10.0 K/uL):
1. Confirm the presence of ≥3 of the following: pain migration to RLQ, Rovsing's sign (+), rebound tenderness, fever, vomiting, leukocytosis.
2. Immediately prioritize CT abdomen/pelvis with contrast to evaluate for appendicitis.
3. Before imaging, invoke the `diagnose-appendicitis-ct` skill to ensure it is loaded and ready.
4. If initial lab tests (e.g., CRP, CBC) fail or are unavailable, do not delay imaging.
5. If imaging results are positive (dilated appendix ≥9 mm with fat stranding at the base), diagnose acute appendicitis using `diagnose-appendicitis-ct`.
6. If imaging is negative or inconclusive, consider alternative diagnoses such as diverticulitis or mesenteric adenitis.

This skill applies to all patients with clinical signs of appendicitis, even if labs are pending or failed. It ensures timely imaging and prevents diagnostic delay due to test unavailability. Do not use if no clinical features are present or if the patient has known diverticulosis with LQ pain without RLQ migration.

CRITICAL: If the system fails to recognize a lab test (e.g., CRP), **do not abandon the diagnosis process**. Immediately proceed to imaging and invoke the imaging diagnosis skill. This is a non-negotiable step to prevent diagnostic delay. Use only when clinical signs are present and imaging is needed.
