"""Continue training in stages, pausing for two-seed frozen holdout evaluations."""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.experiments.repeat import server_command, verify_model_files


def option_path(name, path):
    # Resolving a venv Python symlink changes sys.prefix and loses its packages.
    return path.absolute() if name in {"harness_python", "serving_python", "vllm_bin"} else path.resolve()


def read(path):
    return json.loads(path.read_text())


def run(command, log, env=None):
    log.parent.mkdir(parents=True, exist_ok=True)
    log.with_suffix(".command.json").write_text(json.dumps(command, indent=2) + "\n")
    with log.open("w") as stream:
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=stream,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        log.with_suffix(".process.json").write_text(json.dumps({"pid": process.pid, "started_unix": time.time()}) + "\n")
        try:
            code = process.wait()
        except BaseException:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
            raise
        if code:
            raise subprocess.CalledProcessError(code, command)


def wait_free(gpus):
    deadline = time.monotonic() + 3600
    while True:
        output = subprocess.check_output(["nvidia-smi", "--query-gpu=index,memory.used", "--format=csv,noheader,nounits"], text=True)
        memory = {int(row.split(',')[0]): int(row.split(',')[1]) for row in output.splitlines()}
        busy = [g for g in gpus if memory[g] > 256]
        if not busy:
            return
        if time.monotonic() > deadline:
            raise RuntimeError(f"Requested GPUs remain occupied: {busy}; checkpoint preserved")
        print(json.dumps({"phase": "waiting-for-gpus", "gpus": busy}), flush=True)
        time.sleep(30)


@contextmanager
def serving(options, seed, gpus, context, sequences, logs):
    wait_free(gpus)
    logs.mkdir(parents=True, exist_ok=False)
    template = options.reference["serving"]["servers"][0]
    processes = []
    endpoints = [f"http://127.0.0.1:{8011 if len(gpus) == 1 else 8000 + gpu}/v1" for gpu in gpus]
    try:
        for gpu in gpus:
            argv = server_command(template, seed, options.reference["settings"]["model"],
                                  options.serving_python, options.vllm_bin, options.model_root)
            for flag, value in {"--port": 8011 if len(gpus) == 1 else 8000 + gpu,
                                "--max-model-len": context, "--max-num-seqs": sequences}.items():
                argv[argv.index(flag) + 1] = str(value)
            env = {**os.environ, "CUDA_VISIBLE_DEVICES": str(gpu),
                   "PATH": str(options.vllm_bin.parent) + os.pathsep + os.environ["PATH"]}
            cuda_home = options.cuda_home or template.get("cuda_home")
            if cuda_home:
                env["CUDA_HOME"] = str(cuda_home)
            env.pop("VLLM_BIN", None)
            with (logs / f"gpu{gpu}.log").open("w") as stream:
                processes.append(subprocess.Popen(argv, env=env, cwd=ROOT, stdout=stream,
                                                   stderr=subprocess.STDOUT, start_new_session=True))
        (logs / "owned-processes.json").write_text(json.dumps({"pids": [p.pid for p in processes],
            "gpus": gpus, "seed": seed, "context": context, "max_num_seqs": sequences}, indent=2) + "\n")
        deadline = time.monotonic() + 900
        pending = set(range(len(processes)))
        while pending:
            for index in list(pending):
                if processes[index].poll() is not None:
                    raise RuntimeError(f"Model server exited; inspect {logs}")
                try:
                    with urlopen(endpoints[index] + "/models", timeout=2) as response:
                        models = {r["id"] for r in json.load(response)["data"]}
                    if options.reference["settings"]["model"] in models:
                        pending.remove(index)
                except OSError:
                    pass
            if time.monotonic() > deadline:
                raise TimeoutError("Model servers did not become ready")
            if pending:
                time.sleep(2)

        def validate(index):
            path = logs / f"validation-gpu{gpus[index]}.json"
            command = [str(options.harness_python), "scripts/serving/check.py", "--model", options.reference["settings"]["model"],
                       "--endpoint", endpoints[index], "--requests", "4", "--concurrency", str(sequences), "--output", str(path)]
            with (logs / f"validation-gpu{gpus[index]}.log").open("w") as stream:
                subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
            report = read(path)
            if any("error" in r or "usage" not in r for r in report["requests"]):
                raise RuntimeError(f"Inference HTTP validation failed: {path}")
            # Preserve known exact-answer errors in the repeated-word preflight.
            return path

        with ThreadPoolExecutor(max_workers=len(gpus)) as pool:
            validations = list(pool.map(validate, range(len(gpus))))
        model_manifest = logs / "model-manifest.json"
        model_manifest.write_text(json.dumps(options.reference["serving"]["model_manifest"], indent=2) + "\n")
        manifest = logs / "serving-manifest.json"
        run([str(options.serving_python), "scripts/serving/record.py", "--model", options.reference["settings"]["model"],
             "--model-manifest", str(model_manifest), "--validation", *map(str, validations), "--output", str(manifest),
             "--no-thinking", "--engine-seed", str(seed), "--gpu-ids", *map(str, gpus)], logs / "record.log",
            {**os.environ, "PYTHONPATH": str(ROOT / "src")})
        yield manifest, endpoints
    finally:
        for process in processes:
            if process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
        for process in processes:
            try:
                process.wait(timeout=45)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--parent", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline-runs", nargs=2, type=Path, required=True, help="Existing empty baselines for seeds 0 and 1")
    parser.add_argument("--milestones", nargs="+", type=int, default=[250, 500, 1000])
    parser.add_argument("--config", type=Path, default=Path("configs/learning.toml"))
    parser.add_argument("--feedback-config", type=Path, default=Path("configs/feedback-64k.toml"))
    parser.add_argument("--training-gpu", type=int, default=1)
    parser.add_argument("--evaluation-gpus", nargs="+", type=int, default=list(range(6)))
    parser.add_argument("--harness-python", type=Path, default=ROOT / ".venv-harness/bin/python")
    parser.add_argument("--serving-python", type=Path, default=ROOT / ".venv-serving/bin/python")
    parser.add_argument("--vllm-bin", type=Path, default=ROOT / ".venv-serving/bin/vllm")
    parser.add_argument("--model-root", type=Path, default=ROOT / "models")
    parser.add_argument("--cuda-home", type=Path)
    options = parser.parse_args()
    def interrupted(_signal, _frame):
        raise KeyboardInterrupt("Continuation interrupted; committed checkpoints are preserved")
    signal.signal(signal.SIGTERM, interrupted)
    for key in ("archive", "split", "parent", "output", "config", "feedback_config", "harness_python", "serving_python", "vllm_bin", "model_root"):
        setattr(options, key, option_path(key, getattr(options, key)))
    options.baseline_runs = [p.resolve() for p in options.baseline_runs]
    options.reference = read(options.baseline_runs[0] / "manifest.json")
    from clinical_skill_loop.experiments.config import load_config
    feedback = load_config(options.feedback_config)
    planned = len(read(options.split)["train"])
    if options.milestones != sorted(set(options.milestones)) or options.milestones[-1] != planned:
        parser.error("Milestones must increase and end at the planned training size")
    if options.training_gpu not in range(6) or not options.evaluation_gpus or len(set(options.evaluation_gpus)) != len(options.evaluation_gpus) or not set(options.evaluation_gpus) <= set(range(6)):
        parser.error("This runner may only allocate the project's GPUs 0 through 5")
    verify_model_files(options.model_root, options.reference["settings"]["model"], options.reference["serving"]["model_manifest"])
    for milestone in options.milestones:
        steps_path = options.output / "steps.json"
        completed = len(read(steps_path)) if steps_path.exists() else read(options.parent / "summary.json")["training_cases"]
        if completed > milestone:
            continue
        stage = options.output / "logs" / f"through-{milestone:04d}" / str(time.time_ns())
        if completed < milestone:
            print(json.dumps({"phase": "training", "completed": completed, "target": milestone}), flush=True)
            with serving(options, 1, [options.training_gpu], feedback.agent.context_window, 1, stage / "training-server") as (manifest, endpoints):
                command = [str(options.harness_python), "-m", "clinical_skill_loop.experiments.learning", str(options.archive),
                           "--split", str(options.split), "--continue-from", str(options.parent), "--config", str(options.config),
                           "--feedback-config", str(options.feedback_config), "--endpoint", endpoints[0],
                           "--serving-manifest", str(manifest), "--stop-after", str(milestone), "--output", str(options.output)]
                if (options.output / "manifest.json").exists():
                    command.append("--resume")
                run(command, stage / "training.log")
        audit = [str(options.harness_python), "scripts/evaluation/audit_learning.py", str(options.output), str(options.archive),
                 "--split", str(options.split)]
        if milestone < planned:
            audit.append("--partial")
        run(audit, stage / "audit.log")
        version = read(options.output / "steps.json")[-1]["version_after"]
        print(json.dumps({"phase": "holdout", "training_cases": milestone, "version": version}), flush=True)
        if version == 0:
            print("Library remains empty; reuse the original baselines.", flush=True)
            continue
        for seed in (0, 1):
            with serving(options, seed, options.evaluation_gpus, options.reference["settings"]["context_window"], 4,
                         stage / f"evaluation-seed{seed}") as (manifest, endpoints):
                run([str(options.harness_python), "scripts/experiments/evaluate_checkpoints.py", str(options.output), str(options.archive),
                     "--split", str(options.split), "--config", str(options.config), "--versions", str(version),
                     "--baseline-run", str(options.baseline_runs[seed]), "--serving-manifest", str(manifest), "--endpoints", *endpoints],
                    stage / f"evaluation-seed{seed}.log")
        run([str(options.harness_python), "scripts/evaluation/compare_skills.py", str(options.output)], stage / "comparison.log")
    print(json.dumps({"phase": "complete", "training_cases": planned, "run": str(options.output)}), flush=True)


if __name__ == "__main__":
    main()
