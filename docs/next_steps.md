# Next implementation steps

The foundation is intentionally complete at the metadata/tooling level. The next
milestone is one synthetic solve-feedback-edit-new-session round trip, followed
by one real training case. Do not start the 100/400 experiment yet.

1. **Validate one model server.** Create an isolated inference environment; record
   its exact dependency lock and CUDA requirements. Select one permitted A6000,
   run the launch template, and record kernels, memory, startup errors, and latency.
   If TP1 fails on memory, try TP2. Preserve the official checkpoint. Test plain
   text, structured tool calls, tool results, reasoning replay, and truncation.
   The existing smoke command covers only plain text completion.
2. **Build one minimal Harness composition.** Pin the inspected or subsequently
   tested SDK/runtime revision. Configure a custom local Qwen provider, SDK
   JSON-RPC, the skill registry/provider/tool, and narrowly scoped clinical and
   skill-edit tools. Disable unrelated providers, personal/bundled skills,
   unrestricted shell, web, and session-history access. Verify the effective
   catalog and model request payload instead of trusting config labels.
3. **Exercise skills with synthetic text.** Load a skill, edit its body, reload it,
   add/remove a skill, and start a new session with only the revised library.
   Assert that old case history and snapshot storage cannot be read. During
   evaluation, assert writes fail and snapshot hashes remain unchanged. The
   filesystem sandbox's read behavior makes this a required integration check.
4. **Implement the clinical case boundary.** Separate observations and answers;
   add physical-examination, laboratory, and imaging tools with deterministic
   missing-data behavior. Implement one final-diagnosis format and evaluator.
   Inspect the original evaluator before making any benchmark-equivalence claim.
5. **Implement the sequential binary-feedback runner.** One training case first,
   then a short training-only pilot. Add bounded reflection, skill validation,
   before/after diffs, failure recovery, and immutable run configuration.
6. **Freeze and run the experiment.** Keep the existing split or make an explicit
   pre-outcome design revision. Lock all remaining protocol choices, run 100
   training cases, and then evaluate the fixed checkpoints on the 400 holdouts.

Open protocol choices to settle during training-only development: tool call and
token budgets; reasoning mode/sampling; four-class answer parsing; skill count
and byte limits; invalid-revision handling; and whether to reproduce treatment
and information-gathering metrics in a later phase.
