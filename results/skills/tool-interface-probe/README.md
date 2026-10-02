# Exact libraries for the tool-interface deletion experiment

These are frozen experimental outputs, not endorsed clinical guidance.
The [fixed protocol](../../tool-interface-factorial-protocol.md) tests two
documents separately and together. No learning occurs during evaluation.

| Condition | Exact snapshot | Deleted directories |
| --- | --- | --- |
| Intact | [Original all-case v78](../publication-all-cases/v78) | None |
| Remove tool protocol | [Snapshot](remove-tool-protocol) | `tool-invoke-protocol` |
| Remove loading rule | [Snapshot](remove-loading-rule) | `skill-usage-clarification` |
| Remove both | [Snapshot](remove-both) | Both named above |

Every retained file is byte-identical to the original snapshot. Each directory
contains its complete `skills/` tree and a hash manifest. The
[intervention record](intervention.json) records original and resulting hashes
and exact removals. There are 12, 11, 11 and 10 skills, respectively; no new
document fills a freed slot.

The source is the final library after 250 training cases in the
[all-case publication trajectory](../../publication-policy-results.md).
Deleting instructions changes both their content and the amount of available
text; the probe does not isolate those two effects. Expanded evaluation traces
remain in the local `runs/tool_interface_*_seed*` directories on scratch.
