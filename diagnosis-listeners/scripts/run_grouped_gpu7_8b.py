"""Run mixed and all-25% 8B/8B/8B conditions sequentially on GPU 7 only.

Fixed protocol: patient-grouped 1000/1400 split, 60 balanced rules (15/class),
no before/after skill files, thinking disabled, and independent empty libraries.
"""
import argparse
import csv
from datetime import datetime
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
GROUPS=(('mixed',None),('prefix-25',25))


def write(path,value):
    temporary=path.with_name('.'+path.name+'.tmp')
    temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(path)


def command_for(folder,prefix,resume=False):
    cmd=[sys.executable,str(ROOT/'scripts/run_agent_matrix.py'),'--configs','s8-l8-t8',
         '--clinical-repo',str(ROOT.parent),'--archive',str(ROOT.parent/'data/mimic-cdm.zip'),
         '--split',str(ROOT.parent/'splits/train1000-holdout1400-grouped-seed42.json'),
         '--max-skills','60','--no-skill-snapshots','--no-thinking','--seed','42',
         '--max-tokens','2048','--window-size','2','--case-workers','2','--max-inflight','4',
         '--gpu-8b','7','--endpoint-8b','http://127.0.0.1:20977/v1','--output',str(folder)]
    if prefix is not None:cmd+=['--listener-prefix',str(prefix)]
    if resume:cmd+=['--resume']
    return cmd


def collect(root):
    rows=[]
    for name,_ in GROUPS:
        p=root/name/'comparison.csv'
        if p.exists():
            with p.open() as stream:rows.extend(dict(row,group=name) for row in csv.DictReader(stream))
    fields=['group','configuration','status','train_correct','train_cases','holdout_correct',
            'holdout_cases','holdout_accuracy','max_skills','final_active_rules','skipped_updates','run']
    with (root/'comparison.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore')
        writer.writeheader();writer.writerows(rows)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.resume and args.output is None:parser.error('--resume requires --output')
    tag=datetime.now(ZoneInfo('America/Chicago')).strftime('%Y%m%d-%H%M%S')
    root=(args.output or ROOT/'runs'/f'gpu7-8b60-grouped-{tag}').resolve()
    jobs=[dict(group=name,prefix=prefix,command=command_for(root/name,prefix,args.resume and (root/name).exists())) for name,prefix in GROUPS]
    plans=[]
    for job in jobs:
        result=subprocess.run(job['command']+['--dry-run'],cwd=ROOT,check=True,capture_output=True,text=True)
        plans.append(dict(group=job['group'],matrix=json.loads(result.stdout)))
    if args.dry_run:
        print(json.dumps(dict(output=str(root),groups=plans),indent=2));return
    root.mkdir(parents=True,exist_ok=args.resume)
    with (root/'batch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        manifest=dict(protocol='windowed-teacher-rule-store-v3',gpu=7,configuration='s8-l8-t8',
            max_skills=60,rules_per_class=15,skill_snapshots=False,thinking=False,
            train_cases=1000,holdout_cases=1400,groups=[dict(group=n,prefix=p) for n,p in GROUPS],
            initial_skills='empty-per-condition')
        path=root/'batch-manifest.json'
        if args.resume:
            if json.loads(path.read_text())!=manifest:raise ValueError('Batch settings changed')
        else:write(path,manifest)
        current=None
        try:
            for job in jobs:
                current=job['group'];rows=collect(root)
                write(root/'progress.json',dict(status='running',current_group=current,
                    finished=sum(r['status']=='complete' for r in rows),total=2,
                    matrix_progress=str(root/current/'matrix-progress.json')))
                print('Running',current,'on GPU 7',flush=True)
                with (root/f'{current}.log').open('a') as log:
                    code=subprocess.run(job['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
                rows=collect(root)
                if code:raise RuntimeError(f'{current} failed; see {root / (current + ".log")}')
            write(root/'progress.json',dict(status='complete',finished=len(rows),total=2,comparison=str(root/'comparison.csv')))
        except BaseException as exc:
            rows=collect(root)
            write(root/'progress.json',dict(status='stopped',current_group=current,
                finished=sum(r['status']=='complete' for r in rows),total=2,error=str(exc)))
            raise


if __name__=='__main__':main()
