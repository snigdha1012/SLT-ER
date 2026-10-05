"""Execute a frozen library-appraisal queue on three independent GPUs.

Clinical records stay outside Git. Each new trajectory gets a fresh engine;
workers finish all queued training assignments before taking ready evaluations.
This entrypoint refuses an existing partial task: resume requires an explicit
recovery plan rather than overwriting evidence or changing its recorded GPU.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time

from scripts.experiments.prepare_library_appraisal import APPRAISALS, verify_prepared
from scripts.experiments.stronger_editor_window import ready, stop


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def training_tasks():
    return [{'condition': condition, 'seed': seed,
             'name': f'moe_gt_library_appraisal_{condition}_seed{seed}'}
            for seed in (1, 2) for condition in APPRAISALS]


def evaluation_tasks():
    return [dict(kind='evaluation', training_name=train['name'],
                 training_cases=cutoff, seed=seed,
                 name=f"{train['name']}_after{cutoff:04d}_holdout_seed{seed}")
            for train in training_tasks() for cutoff in (50, 100, 150, 250)
            for seed in (0, 1)]


class Window:
    def __init__(self, plan):
        self.plan = plan
        self.root = Path(plan['repo'])
        self.control = Path(plan['control'])
        self.local = Path(plan['local'])
        self.durable = Path(plan['durable'])
        self.python = self.root / '.venv-harness/bin/python'
        self.serving_python = self.root / '.venv-serving/bin/python'
        self.env = dict(os.environ, **plan['environment'],
                        PYTHONPATH=str(self.root / 'src') + ':' + str(self.root))
        self.lock = threading.Lock()
        self.claimed = set()
        self.failed = False
        if plan['evaluations'] != evaluation_tasks():
            raise ValueError('Evaluation queue differs from the fixed protocol')
        if plan['training'] != training_tasks():
            raise ValueError('Training queue differs from the fixed protocol')
        if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=self.root, text=True).strip() != plan['source_commit']:
            raise ValueError('Frozen source checkout changed')
        for relative, digest in plan['source_hashes'].items():
            if hashlib.sha256((self.root / relative).read_bytes()).hexdigest() != digest:
                raise ValueError(f'Frozen source changed: {relative}')
        for seed in (1, 2):
            verify_prepared(self.root, self.control / 'configs' / f'seed{seed}', seed)
        if not (self.control / 'pilot-approved.json').exists():
            raise ValueError('Real-case pilot has not been approved')

    def checked(self, command, log):
        with Path(log).open('w') as stream:
            subprocess.run(list(map(str, command)), cwd=self.root, env=self.env,
                           stdout=stream, stderr=subprocess.STDOUT, check=True)

    def mirror(self, source, target):
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run(['rsync', '-a', '--exclude=.runtime/', str(source) + '/', str(target) + '/'], check=True)

    def stage(self, task):
        return self.control / ('training' if task['kind'] == 'training' else 'evaluations') / task['name']

    def next_task(self):
        with self.lock:
            if self.failed or time.time() >= self.plan['allocation_end'] - 3600:
                return None
            for i, original in enumerate(self.plan['training']):
                task = dict(original, kind='training', short=f'lg{i:02d}')
                if task['name'] not in self.claimed and not (self.stage(task) / 'verified.json').exists():
                    self.claimed.add(task['name'])
                    return task
            waiting = False
            for i, task in enumerate(self.plan['evaluations']):
                if task['name'] in self.claimed or (self.stage(task) / 'verified.json').exists():
                    continue
                parent = self.control / 'training' / task['training_name'] / 'verified.json'
                if not parent.exists():
                    waiting = True
                    continue
                self.claimed.add(task['name'])
                return dict(task, short=f'le{i:02d}')
            return 'wait' if waiting else None

    def execute(self, task, gpu):
        training = task['kind'] == 'training'
        stage = self.stage(task)
        if stage.exists():
            raise ValueError(f'Existing partial task needs explicit recovery: {stage}')
        stage.mkdir(parents=True)
        output, target = self.local / 'runs' / task['short'], self.durable / task['name']
        if output.exists() or target.exists():
            raise ValueError('Refusing to overwrite experiment records')
        server = None
        process = None
        try:
            self.checked([self.python, 'scripts/serving/start_local.py', 'solve',
                          '--gpu-ids', gpu, '--port', 8100 + gpu, '--seed', task['seed'],
                          '--cache', self.local / 'hf', '--output', stage / 'server',
                          '--cuda-graphs', '--context-window', 65536 if training else 32768,
                          '--max-num-seqs', 1 if training else 4, '--memory', '.92'], stage / 'start.log')
            server = read(stage / 'server/process.json')
            ready([server])
            serving = stage / 'serving.json'
            self.checked([self.serving_python, 'scripts/serving/record.py',
                          '--model', server['model'], '--model-manifest', self.control / 'model.json',
                          '--validation', self.control / 'pilot-approved.json', self.control / 'plan.json',
                          '--output', serving, '--engine-seed', task['seed'], '--gpu-ids', gpu,
                          '--no-thinking'], stage / 'serving-record.log')
            command = [self.python, '-m', 'clinical_skill_loop.experiments.' + ('learning' if training else 'baseline'),
                       self.plan['archive'], '--split', self.root / 'splits/train1000-holdout400-seed42.json',
                       '--config', self.root / 'configs/learning.toml', '--serving-manifest', serving,
                       '--output', output]
            if training:
                command += ['--feedback-config', self.control / 'configs' / f"seed{task['seed']}" / task['condition'] / 'feedback.toml',
                            '--feedback-mode', 'score-gold-trajectory', '--endpoint', server['endpoint'],
                            '--stop-after', 250, '--checkpoints', 0, 50, 100, 150, 250,
                            '--stop-file', stage / 'stop-after-current-case']
            else:
                parent = read(self.control / 'training' / task['training_name'] / 'verified.json')
                parent_root = Path(parent['runtime'])
                step = read(parent_root / 'steps.json')[task['training_cases'] - 1]
                snapshot = parent_root / 'skills' / f"v{step['version_after']}"
                command += ['--partition', 'holdout', '--endpoints', server['endpoint'],
                            '--workers-per-endpoint', 4, '--skills-snapshot', snapshot]
            command = list(map(str, command))
            with (stage / 'console.log').open('w') as log:
                process = subprocess.Popen(command, cwd=self.root, env=self.env, stdout=log,
                                           stderr=subprocess.STDOUT, start_new_session=True)
            write(stage / 'process.json', {'pid': process.pid, 'argv': command, 'gpu': gpu, 'unix': time.time()})
            output.mkdir(parents=True, exist_ok=True)
            timer = None
            if not training:
                with (stage / 'timer.log').open('w') as log:
                    timer = subprocess.Popen([str(self.python), 'scripts/experiments/time_run.py', str(output),
                                              '--pid', str(process.pid)], cwd=self.root, env=self.env,
                                             stdout=log, stderr=subprocess.STDOUT)
            last_mirror = time.monotonic()
            while process.poll() is None:
                if training and time.time() >= self.plan['allocation_end'] - 2400:
                    (stage / 'stop-after-current-case').touch()
                if time.monotonic() - last_mirror >= 300:
                    self.mirror(output, target)
                    last_mirror = time.monotonic()
                time.sleep(15)
            if process.returncode != 0:
                raise RuntimeError(f'Experiment process failed: {process.returncode}')
            if timer is not None and timer.wait(timeout=30) != 0:
                raise RuntimeError('Timing recorder failed')
            audit = [self.python, 'scripts/evaluation/' + ('audit_learning.py' if training else 'audit.py'),
                     output, self.plan['archive'], '--split', self.root / 'splits/train1000-holdout400-seed42.json']
            if training:
                audit += ['--partial']
            self.checked(audit, stage / 'audit.log')
            self.mirror(output, target)
            result = {'task': task, 'gpu': gpu, 'runtime': str(output), 'expanded': str(target), 'unix': time.time()}
            if training and len(read(output / 'steps.json')) != 250:
                write(stage / 'paused.json', result)
                self.failed = True
            else:
                write(stage / 'verified.json', result)
        finally:
            if server is None and (stage / 'server/process.json').exists():
                server = read(stage / 'server/process.json')
            if server is not None and (process is None or process.poll() is not None):
                stop([server])

    def worker(self, gpu):
        while True:
            task = self.next_task()
            if task is None:
                return
            if task == 'wait':
                time.sleep(20)
                continue
            try:
                self.execute(task, gpu)
            except BaseException as error:
                self.failed = True
                write(self.control / f'worker-{gpu}-error.json', {'task': task, 'error': repr(error), 'unix': time.time()})
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    args = parser.parse_args()
    window = Window(read(args.plan))
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(window.worker, range(3)))
    write(window.control / 'window-finished.json', {
        'training_verified': len(list((window.control / 'training').glob('*/verified.json'))),
        'evaluations_verified': len(list((window.control / 'evaluations').glob('*/verified.json'))),
        'unix': time.time(), 'failed_or_paused': window.failed})


if __name__ == '__main__':
    main()
