# Frozen-library ablation copies

These are post-hoc diagnostic probes, not additional learning checkpoints.
Only the named documents were removed; every retained file preserves its source
bytes. The original learned libraries remain in their original directories.

| Deletion snapshot | Source library | Retained skills |
| --- | --- | ---: |
| [Without procedural trio](without-procedural-trio) | [R02 correctness-only v91](../self-update-correctness-only-r02/v91) | 9 |
| [Without skill-use protocol](without-skill-usage-protocol) | [R02 correctness-only v91](../self-update-correctness-only-r02/v91) | 11 |
| [Without lipase-priority rule](gt-v44-without-lipase-rule) | [R01 GT v44](../self-update-gold/v44) | 11 |

See [the mechanism report](../../skill-mechanisms.md) for results, limitations,
and the [audited probe data](../../skill-mechanisms-probes.json) for hashes and
exact removed-file lists. These libraries were inspected on reused holdouts;
they are not validated replacements or clinical guidelines.
