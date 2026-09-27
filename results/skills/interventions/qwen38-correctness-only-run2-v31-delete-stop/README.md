# Controlled variant: delete the tool-stop sentence

This is a manually specified experimental intervention, **not a learned version**.
It derives from the [100-case v31 library](../../qwen38-editor-correctness-only-run2/v31)
from Qwen3.8-27B-FP8's second correctness-only learning run. Both original skills
remain present. Only the 134-byte stop-after-unknown-tool sentence and its trailing
space are removed from `abdominal-pain-workup/SKILL.md`; every other skill byte
is unchanged.

- [Modified abdominal-pain-workup](skills/abdominal-pain-workup/SKILL.md)
- [Unchanged biliary guidance](skills/biliary-colic-vs-cholecystitis/SKILL.md)
- [Exact manifest](manifest.json)
- [Intervention provenance and before/after hashes](../../../tool-recovery-intervention.json)
- [Both contexts, both seeds and paired comparisons](../../../tool-recovery-protocol.md#results-context-and-deletion-together)

Tree SHA-256: `782995413ab4dccd29d2ade9077e0160f725e23629bbad60b0c005b408f9e445`.
The same variant was evaluated at 16K and 32K; no learning or further edits took
place during those evaluations.
