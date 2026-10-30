"""Run the eight distinct selected three-role prefix/model combinations with a new rule cap.

Defaults to 120 retained rules. Each condition starts with an empty library and
runs 100 training + 400 main-agent-only holdout cases on existing GPU 6/7 services.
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

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_agent_matrix import ROOT, write

GROUPS = (
    ('mixed', None, ('s8-l8-t8','s8-l4-t8','s8-l8-t4')),
    ('prefix-25', 25, ('s8-l8-t4','s8-l8-t8')),
    ('prefix-50', 50, ('s8-l4-t4','s8-l4-t8')),
    ('prefix-75', 75, ('s8-l8-t8',)),
)


def commands(root, cap, resume=False, thinking=True, skill_snapshots=True):
    result=[]
    for name,prefix,configs in GROUPS:
        folder=root/name
        cmd=[sys.executable,str(ROOT/'scripts/run_agent_matrix.py'),
             '--configs',*configs,'--max-skills',str(cap),'--output',str(folder),
             '--gpu-4b','7','--gpu-8b','6']
        cmd += ['--skill-snapshots' if skill_snapshots else '--no-skill-snapshots']
        cmd += ['--thinking' if thinking else '--no-thinking']
        if prefix is not None:cmd+=['--listener-prefix',str(prefix)]
        if resume and folder.exists():cmd+=['--resume']
        result.append(dict(group=name,prefix=prefix,configurations=list(configs),output=str(folder),command=cmd))
    return result


def collect(root, cap):
    rows=[]
    for group,_,_ in GROUPS:
        file=root/group/'comparison.csv'
        if not file.exists():continue
        for row in csv.DictReader(file.open()):
            row.update(group=group,max_skills=cap)
            rows.append(row)
    fields=['group','configuration','listener_prefix','max_skills','final_active_rules',
            'status','holdout_correct','holdout_cases','holdout_accuracy','train_correct','train_cases',
            'published_rules','skipped_updates','exit_code','run']
    with (root/'comparison.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore')
        writer.writeheader();writer.writerows(rows)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill-snapshots',action=argparse.BooleanOptionalAction,default=True)
    parser.add_argument('--max-skills',type=int,default=120)
    parser.add_argument('--thinking',action=argparse.BooleanOptionalAction,default=True,
                        help='Thinking on for all roles by default; --no-thinking turns it off for all')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    if not 4 <= args.max_skills <= 120 or args.max_skills % 4:
        parser.error('--max-skills must be a multiple of four from 4 to 120')
    if args.resume and args.output is None:parser.error('--resume requires --output')
    tag=datetime.now(ZoneInfo('America/Chicago')).strftime('%Y%m%d-%H%M%S')
    root=(args.output or ROOT/'runs'/f'selected-rules{args.max_skills}-{tag}').resolve()
    plan=commands(root,args.max_skills,args.resume,args.thinking,args.skill_snapshots)
    if args.dry_run:
        expanded=[]
        for entry in plan:
            result=subprocess.run(entry['command']+['--dry-run'],cwd=ROOT,check=True,capture_output=True,text=True)
            expanded.append(dict(group=entry['group'],prefix=entry['prefix'],matrix=json.loads(result.stdout)))
        print(json.dumps(dict(output=str(root),max_skills=args.max_skills,total=sum(len(configs) for _,_,configs in GROUPS),groups=expanded),indent=2));return
    for entry in plan:
        subprocess.run(entry['command']+['--dry-run'],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    root.mkdir(parents=True,exist_ok=args.resume)
    with (root/'retention.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        settings=dict(protocol='windowed-teacher-rule-store-v3',thinking=args.thinking,skill_snapshots=args.skill_snapshots,max_skills=args.max_skills,groups=[dict(group=e['group'],prefix=e['prefix'],configurations=e['configurations']) for e in plan])
        manifest=root/'retention-manifest.json'
        if args.resume:
            if json.loads(manifest.read_text())!=settings:raise ValueError('Resume settings differ')
        else:write(manifest,settings)
        current=None
        try:
            for entry in plan:
                current=entry['group'];rows=collect(root,args.max_skills)
                write(root/'progress.json',dict(status='running',current_group=current,max_skills=args.max_skills,
                    finished=sum(r['status']=='complete' for r in rows),total=sum(len(configs) for _,_,configs in GROUPS),
                    matrix_progress=str(Path(entry['output'])/'matrix-progress.json')))
                print('Running',current,'with',args.max_skills,'retained rules',flush=True)
                with (root/f'{current}.log').open('a') as log:
                    code=subprocess.run(entry['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
                rows=collect(root,args.max_skills)
                if code:raise RuntimeError(f'{current} failed; inspect {root / (current + ".log")}')
            write(root/'progress.json',dict(status='complete',max_skills=args.max_skills,finished=len(rows),total=sum(len(configs) for _,_,configs in GROUPS),comparison=str(root/'comparison.csv')))
        except BaseException as exc:
            rows=collect(root,args.max_skills)
            write(root/'progress.json',dict(status='stopped',current_group=current,max_skills=args.max_skills,
                finished=sum(r['status']=='complete' for r in rows),total=sum(len(configs) for _,_,configs in GROUPS),error=str(exc)))
            raise
    print('Comparison:',root/'comparison.csv')


if __name__=='__main__':main()
