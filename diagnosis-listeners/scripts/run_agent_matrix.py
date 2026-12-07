"""Run independent 4B/8B role configurations sequentially on existing Miata services.

Default: five comparisons. --all selects all eight speaker/listener/teacher
assignments. All three training listeners share the listener model. Holdout uses
only the speaker. --list and --dry-run never contact servers or start a run.
"""
import argparse
import csv
from datetime import datetime
import fcntl
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
MODELS = {'4': 'Qwen/Qwen3-4B', '8': 'Qwen/Qwen3-8B'}
ROLE_NAMES = ('speaker', 'listener', 'teacher')
DEFAULTS = ('s4-l4-t8', 's4-l4-t4', 's4-l8-t8', 's8-l4-t8', 's8-l8-t8')


def configurations():
    return {f's{s}-l{l}-t{t}': dict(zip(ROLE_NAMES, (s,l,t)))
            for s,l,t in itertools.product(('4','8'), repeat=3)}


def write(path, value):
    temporary=path.with_name('.'+path.name+'.tmp')
    temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(path)


def command_for(name, config, args, output, records, max_inflight, resume=False):
    def endpoint(size):return args.endpoint_4b if size=='4' else args.endpoint_8b
    command=[sys.executable,'-m','diagnosis_listeners.full_dataset',
        '--clinical-repo',str(args.clinical_repo),'--archive',str(args.archive),'--split',str(args.split),
        '--case-scope','split','--evaluation-listeners','none','--feedback-mode','gold-supervised',
        '--window-size',str(args.window_size),'--case-workers',str(args.case_workers),
        '--listener-workers','3','--max-inflight',str(max_inflight),'--seed',str(args.seed),
        '--max-tokens',str(getattr(args, 'max_tokens', 2048)),'--teacher-max-tokens','2048',
        '--max-skills',str(getattr(args, 'max_skills', 120)),'--output',str(output)]
    command += ['--skill-snapshots' if getattr(args, 'skill_snapshots', True) else '--no-skill-snapshots']
    command += ['--thinking' if getattr(args, 'thinking', True) else '--no-thinking']
    for role in ROLE_NAMES:
        size=config[role]
        prefix='' if role=='speaker' else role+'-'
        command += ['--'+prefix+'model',MODELS[size],'--'+prefix+'endpoint',endpoint(size),
                    '--'+prefix+'serving-record',str(records[size])]
    if getattr(args, 'listener_prefix', None) is not None:
        command += ['--listener-prefix', str(args.listener_prefix)]
    if args.limit is not None:command+=['--limit',str(args.limit)]
    if resume:command+=['--resume']
    return command


def record_services(args, root, resume, required_sizes=None):
    result={}
    required_sizes=set(MODELS) if required_sizes is None else set(required_sizes)
    for size,endpoint,gpu in [('4',args.endpoint_4b,args.gpu_4b),('8',args.endpoint_8b,args.gpu_8b)]:
        if size not in required_sizes:
            continue
        path=root/f'service-{size}b.json'
        command=[sys.executable,str(ROOT/'scripts/record_existing_service.py'),
                 '--endpoint',endpoint,'--model',MODELS[size],'--gpu',str(gpu),'--output']
        if resume:
            with tempfile.TemporaryDirectory(prefix='diag-service-check-') as d:
                candidate=Path(d)/'service.json'
                subprocess.run(command+[str(candidate)],cwd=ROOT,check=True)
                old=json.loads(path.read_text());new=json.loads(candidate.read_text())
                if any(old[k]!=new[k] for k in ('model','endpoint','gpu','argv')):
                    raise ValueError('Service settings changed; use a fresh matrix output directory')
        else:
            subprocess.run(command+[str(path)],cwd=ROOT,check=True)
        result[size]=path
    return result


def comparison_row(name, config, run, exit_code):
    manifest_path=run/'manifest.json'
    prefix=json.loads(manifest_path.read_text()).get('arguments',{}).get('listener_prefix') if manifest_path.exists() else None
    row=dict(configuration=name,listener_prefix=prefix if prefix is not None else 'mixed',**{role:MODELS[size] for role,size in config.items()},
             status='failed',exit_code=exit_code,run=str(run))
    if not (run/'complete.json').exists() or not (run/'audit.json').exists():return row
    audit=json.loads((run/'audit.json').read_text())
    if not audit['passed'] or exit_code!=0:return row
    summary=json.loads((run/'fraction-summary.json').read_text())
    row.update(max_skills=json.loads((run/'manifest.json').read_text())['max_skills'],
               final_active_rules=len(json.loads((run/'final-skills.json').read_text())),
               status='complete',train_correct=summary['main_agent']['train']['correct'],
               train_cases=summary['main_agent']['train']['cases'],
               holdout_correct=summary['main_agent']['holdout']['correct'],
               holdout_cases=summary['main_agent']['holdout']['cases'],
               holdout_accuracy=summary['main_agent']['holdout']['accuracy'],
               skipped_updates=summary['skipped_window_updates'],published_rules=summary['published_skill_rules'])
    for f in ('25','50','75'):
        key=f if prefix is None else str(('25','50','75').index(f)+1)
        row['train_listener_'+key+'_accuracy']=summary['fractions'][f]['train']['accuracy']
    return row


def save_comparison(root, rows):
    fixed=bool(rows) and rows[0]['listener_prefix']!='mixed'
    listener_keys=('1','2','3') if fixed else ('25','50','75')
    fields=['configuration','listener_prefix',*ROLE_NAMES,'status','exit_code','train_correct','train_cases',
            'holdout_correct','holdout_cases','holdout_accuracy','max_skills','final_active_rules',
            *['train_listener_'+key+'_accuracy' for key in listener_keys],'skipped_updates','published_rules','run']
    with (root/'comparison.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def main():
    choices=configurations()
    p=argparse.ArgumentParser(description=__doc__)
    select=p.add_mutually_exclusive_group()
    select.add_argument('--configs',nargs='+',choices=choices)
    select.add_argument('--all',action='store_true',help='All eight role assignments; each is a separate 500-case run')
    p.add_argument('--list',action='store_true',help='List configurations and exit without launching anything')
    p.add_argument('--dry-run',action='store_true',help='Print planned commands; no files, server checks, or experiments')
    p.add_argument('--output',type=Path)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--continue-on-error',action='store_true')
    p.add_argument('--clinical-repo',type=Path,default=ROOT.parent)
    p.add_argument('--archive',type=Path,default=ROOT.parent/'data/mimic-cdm.zip')
    p.add_argument('--split',type=Path,default=ROOT.parent/'splits/pilot-seed42.json')
    p.add_argument('--endpoint-4b',default='http://127.0.0.1:20977/v1')
    p.add_argument('--endpoint-8b',default='http://127.0.0.1:8108/v1')
    p.add_argument('--gpu-4b',type=int,default=7)
    p.add_argument('--gpu-8b',type=int,default=6)
    p.add_argument('--listener-prefix',type=int,choices=[25,50,75],
                   help='All three listeners receive this prefix; default uses mixed 25/50/75')
    p.add_argument('--window-size',type=int,default=2)
    p.add_argument('--case-workers',type=int,default=2)
    p.add_argument('--max-inflight',type=int,default=4,help='Shared cap per model endpoint; also limited by server capacity')
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--max-tokens',type=int,default=2048,help='Speaker/listener output token limit (includes thinking)')
    p.add_argument('--thinking',action=argparse.BooleanOptionalAction,default=True,
                   help='Thinking on for all roles by default; --no-thinking turns it off for all')
    p.add_argument('--skill-snapshots',action=argparse.BooleanOptionalAction,default=True,
                   help='Write per-case/window skill snapshots; disable to store each distinct version once')
    p.add_argument('--max-skills',type=int,default=120,
                   help='Balanced active rule cap (4..120, multiple of four); default 30 per class')
    p.add_argument('--limit',type=int,help='Optional preflight case limit; omit for 100 train + 400 holdout')
    args=p.parse_args()
    args.endpoint_4b=args.endpoint_4b.rstrip('/')
    args.endpoint_8b=args.endpoint_8b.rstrip('/')
    if args.list:
        print('Configuration       Speaker   Listeners   Teacher')
        for name,c in choices.items():
            print(f'{name:20s} '+ '   '.join(c[r]+'B' for r in ROLE_NAMES)+('  * preset' if name in DEFAULTS else ''))
        return
    names=list(choices) if args.all else list(args.configs or DEFAULTS)
    if len(names)!=len(set(names)):p.error('Duplicate configurations')
    if min(args.window_size,args.case_workers,args.max_inflight,args.max_skills)<1 or (args.limit is not None and args.limit<1):
        p.error('Worker/window/limit settings must be positive')
    if args.max_skills > 120 or args.max_skills % 4:
        p.error('--max-skills must be a multiple of four from 4 to 120')
    if args.max_tokens < 256:
        p.error('--max-tokens must be at least 256')
    if args.resume and args.output is None:p.error('--resume requires --output')
    tag=datetime.now(ZoneInfo('America/Chicago')).strftime('%Y%m%d-%H%M%S')
    root=(args.output or ROOT/'runs'/f'matrix-{tag}').resolve()
    records={size:root/f'service-{size}b.json' for size in MODELS}
    plan=[dict(configuration=name,roles=choices[name],command=command_for(name,choices[name],args,
          root/name/'experiment',records,args.max_inflight)) for name in names]
    if args.dry_run:
        print(json.dumps(dict(output=str(root),configurations=plan),indent=2));return
    root.mkdir(parents=True,exist_ok=args.resume)
    with (root/'matrix.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        settings={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()
                  if k not in {'resume','dry_run','list','continue_on_error','output'}}
        manifest_path=root/'matrix-manifest.json'
        if args.resume:
            saved=json.loads(manifest_path.read_text())
            if saved['settings']!=settings or saved['configurations']!=names:
                raise ValueError('Matrix settings changed; resume requires the original configuration list and arguments')
        required_sizes={size for name in names for size in choices[name].values()}
        records=record_services(args,root,args.resume,required_sizes)
        capacity=min([args.max_inflight]+[json.loads(path.read_text()).get('max_num_seqs') or args.max_inflight
                                         for path in records.values()])
        if not args.resume:write(manifest_path,dict(settings=settings,configurations=names,max_inflight=capacity,started_unix=time.time()))
        elif saved['max_inflight']!=capacity:raise ValueError('Server concurrency capacity changed during resume')
        rows=[]
        try:
            for name in names:
                config=choices[name];folder=root/name;folder.mkdir(exist_ok=args.resume)
                run=folder/'experiment';exitfile=folder/'exit.json'
                if args.resume and exitfile.exists() and json.loads(exitfile.read_text())['exit_code']==0:
                    row=comparison_row(name,config,run,0)
                    if row['status']=='complete':rows.append(row);continue
                command=command_for(name,config,args,run,records,capacity,resume=run.exists())
                write(root/'matrix-progress.json',dict(status='running',current=name,finished=len(rows),total=len(names)))
                write(folder/f'command-{time.time_ns()}.json',command)
                print('Running',name,'->',run,flush=True)
                with (folder/'runner.log').open('a') as log:
                    code=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
                write(exitfile,dict(exit_code=code,ended_unix=time.time()))
                row=comparison_row(name,config,run,code);rows.append(row);save_comparison(root,rows)
                if row['status']=='complete' and args.limit is None:
                    with (folder/'report.log').open('a') as log:
                        report=subprocess.run([sys.executable,str(ROOT/'scripts/report_run.py'),'--run',str(run),
                            '--output-dir',str(folder/'reports')],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                    if report.returncode!=0:print('Report generation failed; inspect',folder/'report.log',flush=True)
                if row['status']!='complete' and not args.continue_on_error:
                    raise RuntimeError(f'{name} failed; inspect {folder / "runner.log"}. Other configurations were not started.')
            save_comparison(root,rows)
            write(root/'matrix-progress.json',dict(status='complete' if all(r['status']=='complete' for r in rows) else 'finished_with_failures',
                finished=len(rows),total=len(names),comparison=str(root/'comparison.csv')))
        except BaseException as exc:
            write(root/'matrix-progress.json',dict(status='stopped',current=name,finished=len(rows),total=len(names),error=str(exc)))
            raise
    print('Comparison:',root/'comparison.csv')


if __name__=='__main__':main()
