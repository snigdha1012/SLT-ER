---
name: validate-lab-threshold
description: "Always call this skill before diagnosing acute pancreatitis to confirm serum lipase is elevated >3\u00d7 the upper reference limit. Do not assume the threshold is met based on raw values. This skill must be loaded before any lab or diagnostic step involving lipase."
---

In a patient with epigastric or right upper quadrant (RUQ) abdominal pain and a history of biliary disease, alcohol use, or prior pancreatic disease, always validate the lipase elevation threshold before diagnosing acute pancreatitis. Use this skill to confirm that the measured lipase value exceeds three times the upper reference limit of the lab. Do not diagnose pancreatitis based on unvalidated lab data. If the validation confirms the threshold is exceeded, proceed with the diagnosis. If not, do not diagnose acute pancreatitis unless other criteria are met. This skill is required before calling `diagnose-pancreatitis-with-elevated-lipase`. Do not skip or assume the threshold; always validate it first. Call this skill immediately after retrieving lipase results, even if the value appears elevated. Do not proceed with diagnosis without successful validation.
