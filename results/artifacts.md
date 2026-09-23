# Inspect prompts, tools, skills and local artifacts

[Back to the main results](../README.md#results)

| What you want to inspect or change | Where |
| --- | --- |
| Diagnosis system prompt | [agent/prompts/system.md](../src/clinical_skill_loop/agent/prompts/system.md) |
| Skill-update system prompt | [agent/prompts/reflection.md](../src/clinical_skill_loop/agent/prompts/reflection.md) |
| Learning and reflection settings | [configs/learning.toml](../configs/learning.toml), [configs/feedback.toml](../configs/feedback.toml) |
| Model, revision, reasoning mode, solve budgets | [configs/baseline.toml](../configs/baseline.toml); [configuration usage](../configs/README.md) |
| Clinical tool behavior and descriptions | [agent/tools.py](../src/clinical_skill_loop/agent/tools.py), [agent/mcp.py](../src/clinical_skill_loop/agent/mcp.py) |
| Tool allowlist and Harness plugins | [agent/patch.py](../src/clinical_skill_loop/agent/patch.py) |
| Case execution through DeepSeek Harness | [agent/harness.py](../src/clinical_skill_loop/agent/harness.py) |
| Skill snapshots | [agent/skills.py](../src/clinical_skill_loop/agent/skills.py); saved per case |

```bash
# See the current prompt, tool names, model, and budgets.
.venv/bin/clinical-loop inspect-config

# Find runs by model, seed, score, and skill mode.
.venv/bin/clinical-loop list-runs

# See what a particular case actually used, including its skill hashes and log paths.
.venv/bin/clinical-loop inspect-run runs/baseline-400 --case 0
```

Every experiment has its own directory under `runs/`. New runs save:

```text
runs/<experiment>/
  manifest.json           Model/source versions and artifact hashes
  config.toml             Original configuration
  resolved_config.json    Effective agent settings
  prompt.md               Effective system prompt
  progress.jsonl          Case progress
  summary.json            Scores and aggregate metrics
  cases/0000/
    patch.yml             Actual Harness configuration
    trace.md              Readable complete model messages and tool interactions
    events.jsonl          Original event stream
    tools.json            Actual tool schemas exposed to the model
    .runtime/             Internal Harness home and workspace
    result.json           Raw outcome, usage, and session ID
    prediction.json       Scored outcome
    working-skills/       Skills visible to this case
    skills-before/        Snapshot before the case
    skills-after/         Snapshot after the case
```

The earlier baselines retain their original layout: use `inspect-run` to read the
prompt from `patch.yml`. Their server/console logs remain under `artifacts/`;
seed-1 logs are in `artifacts/repeats/<experiment>/`. New repeat runs keep those
logs inside `runs/<experiment>/logs/`. Current baseline skill snapshots are empty;
sequential learning saves versioned libraries in its own experiment directory.

Learning runs additionally provide a linked **`index.md`** for browsing:

```text
runs/<learning-experiment>/
  index.md                 Links to every case, prompt, tool catalog, and skill diff
  training.md              Version chronology and incorrect-case learning decisions
  solve-prompt.md           Fixed diagnosis prompt for this run
  reflection-prompt.md      Fixed skill-update prompt for this run
  steps.json               Case order and skill version before/after each reflection
  checkpoints.json         Cutoffs, library hashes, and evaluation reuse
  skills/vN/               Version manifest and complete skill files
  steps/0000/
    solve/                 Prompt, tools.json, events, trajectory, score, skill copies
    reflection/            Prompt, tools.json, events, evidence reads, final proposal
    proposal.json          The validated proposal selected for publication
    reflection/attempts/   Every candidate, validation error, and Harness load test
    reflection/selected.json  The exact passing candidate submitted by the agent
    step.json              Accepted, unchanged, or rejected update and reason
    skills.diff            Exact difference between active versions
```

See [learning configuration and commands](../configs/README.md#sequential-skill-learning).
