# Case experience search

This independent experiment retains DeepSeek Harness and the existing clinical
observation tools. It adds `search_experience`; it does not learn or load skills.
Diagnosis and experience summaries both use the pinned Qwen3-30B-A3B-Instruct-2507-FP8.
Diagnosis uses 16K context; post-answer summaries use 64K. Other model budgets
remain explicit in the two TOML files.

Process the first 800 cases of `splits/train1000-holdout400-seed42.json` in order,
starting with an empty experience library. Freeze libraries after 100, 200, 400,
and 800 cases, and evaluate each on all 400 saved holdouts with engine seeds 0 and 1.
Never append holdout experience. Failed summaries retain the previous entries;
failed diagnoses remain in the evaluation denominator.

The mechanism is adapted from [DxEvolve](https://github.com/yhao-wang/DxEvolve),
commit `64f6e5d9715dcbb77c21b835a56e01788fa31a24`: summarize a completed case into
an experience pattern, test-ordering experience, and diagnostic-decision experience;
embed its pattern and retrieve up to ten full experiences. This is a mechanism
comparison within our Harness, not a reproduction of the complete DxEvolve system.
No PubMed, guidelines, additional clinician orders, or process-scoring feedback
are supplied. The adapted prompts are in `src/clinical_skill_loop/experience/prompts/`.

BGE-large-en-v1.5 runs on CPU in a separate local service. Exact normalized dot
products replace FAISS indexing for this small library; rankings are equivalent
to squared Euclidean search over normalized vectors except numerical ties.
Each snapshot records the embedding revision and hashes its contents. Retrieval
logs identify the query, snapshot, source training positions, and returned text.
All clinical experience and trajectories remain local.

Entrypoints:

- `python -m clinical_skill_loop.experience.embedding_server --help`
- `python -m clinical_skill_loop.experience.runner --help`

Pass the authorized dataset archive, fixed split, serving manifest, embedding
identity file, local model endpoint, and output directory explicitly. Run a
separate disposable pilot before formal learning. Model services for the two
experimental arms must remain independent; the total GPU allocation is six.

The window controller is `python -m scripts.experiments.experience_window --help`.
It preserves one resident training service and uses two separate single-GPU
evaluation services, one per seed, at each checkpoint. The three allocated GPUs
are disjoint from the other running experiment. It records a wall-time deadline,
prioritizes checkpoints 100 and 200, and attempts 400 and 800 only when projected
training plus evaluation fits. Scheduling never uses measured diagnosis accuracy.
Training is idle while the two holdout seeds run.

Use `python -m clinical_skill_loop.experience.audit RUN --split SPLIT` to verify
the saved run. Passing this audit does not imply every model session succeeded.
The separate pilot gate additionally requires completed diagnoses, actual search
calls, and successful experience publication before formal training begins.
