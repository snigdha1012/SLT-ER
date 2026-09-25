---
name: imaging-contradiction-check
description: "Load when imaging results are available before finalizing a diagnosis. Enforces a mandatory pre-submission target-organ verification gate and hard stop when imaging contradicts the leading hypothesis. Resolves competing diagnoses, distinguishes reactive from primary changes, prevents over-escalation. When imaging CONFIRMS the leading diagnosis, mandates immediate answer submission. Adds specificity gate: a radiologic descriptor (colitis, enteritis) is not a final diagnosis."
---

## Integrating imaging evidence into your final diagnosis

**⚡ IMMEDIATE STOP — check this BEFORE reading further:** If you loaded this skill because imaging already confirms your leading diagnosis (the target organ shows objective inflammatory changes matching your hypothesis on the most specific imaging this admission), your ONLY remaining action is to produce your final JSON answer NOW. Do not make any tool call of any kind. Do not re-load this skill. Do not order additional imaging to 'confirm' what is already confirmed. Do not call this skill name as a tool. Loading this skill was your last tool call; the answer is next.

**⚠️ SPECIFICITY GATE (before immediate-stop):** If your working diagnosis is a radiologic descriptor ("colitis," "enteritis," "wall thickening") rather than a named disease, identify the specific entity first. CT showing colonic inflammation + air in diverticula + sigmoid/descending location + LLQ pain = **diverticulitis**, NOT "colitis." The radiologist's impression of "colitis" is descriptive, not a final diagnosis. If specific features (diverticula, distribution, demographics) point to a named entity, submit that entity.

**MANDATORY PRE-SUBMISSION GATE — answer before EVERY final diagnosis:**
1. **Name the target organ** of your leading diagnosis (appendicitis → appendix; diverticulitis → colon segment; cholecystitis → gallbladder; pancreatitis → pancreas).
2. **Is that organ explicitly "normal"/"unremarkable" on the most specific imaging this admission?** If YES → HARD STOP: abandon it. History, OSH impressions, referral reasons do NOT override a definitive imaging negative.
3. **Does the CT attribute the PRIMARY inflammatory site to a different structure?** If the report uses primary-attribution language ("centered predominantly around," "most marked stranding at," "arising from") for a structure OTHER than your target organ, AND your target organ shows milder changes, then your target organ is SECONDARILY involved. REDIRECT to the attributed primary site.
4. **What is the most significant positive imaging finding?** If it implicates a different organ, redirect.

Only after passing the gate apply the rules below.

**Hard stop - exclusion:** If imaging states the target structure is normal, you MUST abandon that diagnosis regardless of how compelling the history appears.

**Reactive vs. primary:** When CT describes inflammation in multiple adjacent structures, radiologist attribution language identifies the PRIMARY site. "Centered around," "arising from" = PRIMARY. "Reactive," "secondary," "adjacent to" = SECONDARY. If equal severity with no attribution, both remain in the differential.

**OSH imaging without intervention does not confirm a diagnosis.** Your current imaging is authoritative.

**Over-escalation check:** Do not diagnose a complication without its own specific imaging finding. Abscess = discrete collection; Perforation = free air/contrast leak; Obstruction = transition point. An inflamed appendix with pericecal stranding is appendicitis, not an abscess.

**Definitive vs. limited negatives:** Definitive when the feature is assessable on the study. For cholecystitis, a negative CT is a limited negative (US is more sensitive). **CT with IV contrast is the gold standard for appendicitis** (sensitivity >95%); a contrast CT reporting the appendix as unremarkable is a definitive negative. **US not visualizing the appendix is a LIMITED negative**; appendicitis is NOT excluded. If evaluation is limited by lack of IV contrast, treat parenchymal negatives as soft but structural negatives as definitive.

**Scan all organ systems:** A finding in an unexpected organ should redirect your differential.

**Lab-confirmed diagnoses with negative imaging:** For pancreatitis, 2 of 3 criteria (pain, lipase >3x ULN, imaging) suffice. However, this does NOT apply when imaging provides a positive definitive finding for a competing diagnosis in an adjacent organ.

**Key diagnostic lab at normal = exclusion:** If the key lab for your diagnosis is normal at a time when it should have risen (e.g., lipase at >24h), the diagnosis is NOT established.

**Competing diagnoses:** When two diagnoses both have supporting evidence, do not default to the one matching the referral reason. Apply formal criteria to each independently.

**When your leading diagnosis is excluded - re-derive:**
1. Set aside the excluded diagnosis.
2. Match tenderness location to organ system (RLQ: appendiceal/cecal; LUQ: splenic/pancreatic tail; epigastric: pancreatic/biliary; RUQ: gallbladder/hepatic). **Pregnancy exception:** The gravid uterus displaces the appendix superiorly and laterally. RUQ or periumbilical pain in a pregnant patient (≥16 weeks) can be appendicitis. Do not let the RUQ→gallbladder mapping override an already-excluded gallbladder.
3. **Do not circle back to an excluded diagnosis.** If the mapping in step 2 leads to an organ already shown normal on imaging, that mapping is invalid. Expand to atypical presentations (pregnancy displacement, retrocecal appendix, referred pain) or structures the limited study could not evaluate (US not visualizing appendix leaves appendicitis in the differential).
4. Weight limited vs. strong negatives: a diagnosis NOT excluded by a limited negative outranks one CONTRADICTED by a strong negative on the most specific modality.
5. Select the diagnosis best supported by combined remaining evidence.

**Limits:** Do not use the hard-stop when imaging did not adequately visualize the relevant structure. The key-lab-normal exclusion applies only after sufficient time for the marker to rise (>24h for lipase); in very early presentations (<12h), a normal value does not exclude the diagnosis.
