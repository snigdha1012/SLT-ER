---
name: abandon-incorrect-diagnosis-path
description: "When a diagnostic skill's criteria are not met (e.g., lab/imaging thresholds not met), explicitly abandon that diagnosis path, re-evaluate all available evidence, and re-apply the 'integrate-clinical-evidence' skill before finalizing the diagnosis. Do not persist with a diagnosis when key criteria are unmet."
---

When a diagnostic skill is invoked and its required criteria are not fully satisfied—such as when lipase is not elevated (>3× ULN), CBD is not dilated (>10 mm), or imaging findings are absent—explicitly abandon that diagnostic path. Do not attempt to force a diagnosis. Instead, pause, acknowledge the mismatch, and re-evaluate all available clinical, lab, and imaging data. Then, re-apply the 'integrate-clinical-evidence' skill to integrate the full clinical picture. This step prevents diagnostic anchoring on a misapplied framework. Only after this re-evaluation may a new diagnosis be considered. Apply this skill immediately after a diagnostic skill fails to meet its thresholds.
