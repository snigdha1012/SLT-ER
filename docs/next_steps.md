# Next implementation steps

Local inference, the restricted DeepSeek Harness adapter, clinical tools, the
fixed primary-diagnosis scorer, and the 400-case baseline runner are implemented.
The [baseline protocol](baseline_protocol.md) records their validated configuration.
The next development milestone is skill learning, beginning with synthetic data
and then training-only cases. Baseline holdout outcomes must not guide skill edits.

1. **Exercise skills with synthetic text.** Load a skill, edit its body, reload it,
   add/remove a skill, and start a new session with only the revised library.
   Verify that old case history and snapshot storage cannot be read. During
   evaluation, verify writes fail and snapshot hashes remain unchanged.
2. **Implement a bounded skill-update transaction.** Enable editing only after
   persisting the training prediction. Validate frontmatter, paths, file count,
   and byte limits; save before/after diffs. Reject invalid revisions and retain
   the prior snapshot. Keep the writer stopped during snapshot creation.
3. **Implement sequential binary feedback.** Give the agent only correct/incorrect
   feedback, continue the current training session for bounded reflection, then
   pass only the resulting skill library into the next fresh session. Distinguish
   infrastructure errors from scored incorrect answers.
4. **Run a training-only pilot.** Start with one case and then a short sequence.
   Inspect skill changes, scope enforcement, failure recovery, and reproducible
   checkpoint restoration. Do not use holdout errors as feedback.
5. **Freeze the learning protocol.** Set reflection budgets, skill limits,
   invalid-revision policy, and checkpoint schedule before the 100-case training
   run. Evaluate saved checkpoints on the fixed holdouts after training finishes.

The baseline already freezes solve budgets, reasoning/sampling, tool semantics,
and answer parsing. Any later scorer revision must receive a new metric version
and be reported explicitly; preserve the original baseline artifacts. Treatment
quality and original-paper information-gathering metrics remain separate work.
