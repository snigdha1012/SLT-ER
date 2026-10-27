"""Run independent same-prefix listener experiments without starting model servers.

By default runs 25%, 50%, and 75% in separate model-matrix directories. Matrix
options (--configs, --all, endpoints, split, etc.) are forwarded unchanged.
Each prefix/configuration starts with empty skills. Holdout uses only the speaker.
"""
import argparse
from datetime import datetime
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

# Works both as a standalone script and when imported by tests.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_agent_matrix import ROOT, write


def main():
    parser=argparse.ArgumentParser(description=__doc__, epilog='Example: --configs s4-l4-t8-r4; use --all for all 48 prefix/model combinations.')
    parser.add_argument('--prefixes',type=int,nargs='+',choices=[25,50,75],default=[25,50,75])
    parser.add_argument('--output',type=Path)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--continue-on-error',action='store_true')
    args,forwarded=parser.parse_known_args()
    if any(x.split('=')[0]=='--listener-prefix' for x in forwarded):
        parser.error('Use --prefixes instead of --listener-prefix')
    if len(set(args.prefixes))!=len(args.prefixes):parser.error('Duplicate prefixes')
    if args.resume and args.output is None:parser.error('--resume requires --output')
    tag=datetime.now(ZoneInfo('America/Chicago')).strftime('%Y%m%d-%H%M%S')
    root=(args.output or ROOT/'runs'/f'same-prefix-{tag}').resolve()
    commands=[]
    for prefix in args.prefixes:
        folder=root/f'prefix-{prefix}'
        command=[sys.executable,str(ROOT/'scripts/run_agent_matrix.py'),
                 '--listener-prefix',str(prefix),'--output',str(folder),*forwarded]
        if args.resume and folder.exists():command+=['--resume']
        if args.continue_on_error:command+=['--continue-on-error']
        commands.append(dict(prefix=prefix,output=str(folder),command=command))
    if args.dry_run:
        plans=[]
        for entry in commands:
            result=subprocess.run(entry['command']+['--dry-run'],cwd=ROOT,check=True,capture_output=True,text=True)
            plans.append(dict(prefix=entry['prefix'],matrix=json.loads(result.stdout)))
        print(json.dumps(dict(output=str(root),experiments=plans),indent=2));return
    # Validate forwarded options without contacting model servers or creating files.
    for entry in commands:
        subprocess.run(entry['command']+['--dry-run'],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    root.mkdir(parents=True,exist_ok=args.resume)
    with (root/'same-prefix.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        settings=dict(prefixes=args.prefixes,matrix_arguments=forwarded)
        manifest=root/'same-prefix-manifest.json'
        if args.resume:
            if json.loads(manifest.read_text())!=settings:raise ValueError('Resume requires original prefixes and matrix arguments')
        else:write(manifest,settings)
        finished=[]
        try:
            for entry in commands:
                write(root/'progress.json',dict(status='running',prefix=entry['prefix'],finished=finished,total=len(commands),matrix_progress=str(Path(entry['output'])/'matrix-progress.json')))
                print('Running same-prefix experiment:',entry['prefix'],flush=True)
                with (root/f"prefix-{entry['prefix']}.log").open('a') as log:
                    code=subprocess.run(entry['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
                finished.append(dict(prefix=entry['prefix'],exit_code=code))
                if code and not args.continue_on_error:raise RuntimeError(f"Prefix {entry['prefix']} failed; inspect its log before resuming")
            write(root/'progress.json',dict(status='complete' if all(x['exit_code']==0 for x in finished) else 'finished_with_failures',finished=finished,total=len(commands)))
        except BaseException as exc:
            write(root/'progress.json',dict(status='stopped',finished=finished,total=len(commands),error=str(exc)));raise
    print('Results:',root)


if __name__=='__main__':main()
