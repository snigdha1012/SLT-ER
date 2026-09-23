# Searchable case experience: results and protocol

[Back to the main results](../README.md#results)

This separate experiment asks whether the same MoE benefits from searching
past training cases instead of loading learned skills. It still uses DeepSeek
Harness and the same clinical observation tools and diagnosis scorer.

**Solve a case → receive score and gold diagnosis → summarize the full trace →
append an experience → search earlier experiences in the next fresh session.**

- **Model:** Qwen3-30B-A3B-Instruct-2507-FP8 handles both diagnosis and summaries,
  with thinking off. Diagnosis context is 16K; summary context is 64K.
- **Memory:** Each experience contains a clinical pattern, test-ordering advice,
  and diagnostic-decision advice. The new `search_experience` tool embeds a query
  with BGE-large-en-v1.5 and returns up to ten earlier training experiences.
  The diagnosis prompt asks the agent to search before answering; no learned
  skills are loaded in this condition.
- **Data:** Start empty and process at most the first 800 training patients in
  the saved order. Freeze libraries at **100, 200, 400, and 800 cases**; evaluate
  each completed checkpoint on the same **400 holdouts with seeds 0 and 1**.
  Holdouts cannot add experiences or update the frozen library.
- **Scheduling:** Within the current eight-hour window, prioritize complete
  100- and 200-case evaluations. Attempt 400 and 800 only when projected time
  permits, reserving at least two hours for evaluation. Scheduling uses elapsed
  time, not accuracy.

The experience mechanism is adapted from [DxEvolve](https://github.com/yhao-wang/DxEvolve),
not its complete system. This condition changes the memory, update procedure,
and search instructions together; it does not isolate retrieval alone.
**The first 100-case checkpoint is complete and audited.** All conditions below
use the same MoE diagnosis model, ordered training prefix, and 400 holdout patients.
The skill-learning rows are the previously reported 64K-from-case-one experiments.

| Memory learned after 100 cases | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | ---: | ---: |
| MoE updates skills | 85.75% | 86.00% | 85.875% |
| Qwen3.8 updates skills | 89.25% | 91.25% | 90.250% |
| MoE writes searchable case experiences | 91.00% (364/400) | 91.00% (364/400) | **91.000%** |

Searchable experience is **5.125 percentage points above MoE self-updated skills**
at this checkpoint and 0.750 points above Qwen3.8-updated skills. These are observed
differences from one learning trajectory per condition, not evidence that one
method will consistently win. Memory capacity and update procedures differ;
the skill libraries have a 12-skill/32,000-byte cap, while retrieval searches all
100 experiences and returns up to ten. Hardware and request scheduling also
differ. Two inference seeds on the same patients are not independent replications
of learning.

The run published 100 experiences with no rejected summaries. All 400 diagnosis
sessions completed in each holdout seed; seed 1 included one invalid-format
answer, counted as incorrect. Search was actually called in 398 and 395 cases,
respectively, despite the prompt asking for it before every final answer. Training
and both holdout runs passed artifact audits, including training-only memory,
chronology, frozen retrieval contents, scoring, and recorded source/configuration.

| Experience-search stage | Hardware used | Model parallelism and concurrency | Time |
| --- | --- | --- | ---: |
| First 100 training cases | 1 A6000 48GB | TP=1; sequential solve then summary | 20.8 min |
| Holdout seed 0 | 1 A6000 48GB | TP=1; one case at a time | 41.3 min |
| Holdout seed 1 | 1 A6000 48GB | TP=1; one case at a time | 41.2 min |

The two holdout seeds ran concurrently on separate GPUs. The training service
remained resident on a third GPU and received no training requests during
evaluation. Embeddings ran on CPU. Times exclude model startup and audits;
training time sums case processing. Earlier skill-learning deployments are
specified in [the stronger-editor report](stronger-editor.md), so these timings are not hardware-normalized speed comparisons.
The 200-case checkpoint is also complete: 200 published experiences, no rejected
summaries, and 42.1 minutes of cumulative training-case processing. Training and
both evaluations passed artifact audits. Each seed completed all 400 sessions
and took 43.5 minutes using one A6000, TP=1 and one case at a time; the two seeds
ran concurrently as at case 100.

| Training cases | Experiences | Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 100 | 91.00% (364/400) | 91.00% (364/400) | 91.000% |
| 200 | 200 | 90.75% (363/400) | 90.75% (363/400) | 90.750% |

Doubling the experience library did not improve mean accuracy at this checkpoint:
the difference is -0.250 percentage points, or one fewer correct answer per seed.
The next planned checkpoints remain 400 and 800, subject to the recorded time
window. Further work is currently waiting for GPU availability. After the
case-200 evaluation and the stronger-editor seed-0 evaluation, model-service
handoff encountered another user's GPU allocations. The attempted stronger-editor
seed-1 servers failed during initialization before any cases ran. The experience
training service was also stopped during recovery cleanup. All completed runs
remain intact; continuation must record a new serving instance and inference-RNG
restart at case 201. The priority on recovery is the stronger-editor seed 1,
followed by the remaining time-feasible experience checkpoints.

| Inspect or run | Entry point |
| --- | --- |
| Diagnosis and summary prompts | [Diagnosis](../src/clinical_skill_loop/experience/prompts/diagnosis.md), [summary](../src/clinical_skill_loop/experience/prompts/summarize.md) |
| Settings and protocol | [Experience configuration](../configs/experience/README.md) |
| Search tool and saved libraries | [MCP tool](../src/clinical_skill_loop/experience/mcp.py), [experience store](../src/clinical_skill_loop/experience/store.py) |
| Sequential training and frozen evaluation | [Runner](../src/clinical_skill_loop/experience/runner.py) |
| Verify and report complete checkpoints | [Audit](../src/clinical_skill_loop/experience/audit.py), [aggregate report](../scripts/evaluation/report_experience.py) |
