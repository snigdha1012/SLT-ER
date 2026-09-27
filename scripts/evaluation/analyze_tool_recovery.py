"""Post-hoc tool-name recovery counts; inputs must have completed artifact audits."""
from pathlib import Path
from collections import Counter
import json,hashlib
import argparse
parser=argparse.ArgumentParser(description='Describe tool-name recovery in four audited checkpoint pairs.')
parser.add_argument('--runs-root',required=True,type=Path)
parser.add_argument('--evaluation-plan',required=True,type=Path)
parser.add_argument('--output',required=True,type=Path)
options=parser.parse_args()
base=options.runs_root
plan=json.loads(options.evaluation_plan.read_text())
output={'scope':'Post-hoc descriptive tool-name recovery analysis; not a causal intervention.','runs':[],'paired_pancreatitis_candidates':[]};allrows={}
known={'physical_examination','laboratory_tests','imaging'}
for t in sorted(plan['tasks'],key=lambda x:(x['cutoff'],x['seed'])):
 root=base/t['alias'];audit=json.loads((root/'audit.json').read_text());rows=[]
 for i in range(400):
  path=root/'cases'/f'{i:04d}';data={}
  for name in ['events.jsonl','prediction.json']:
   data[name]=(path/name).read_bytes();assert hashlib.sha256(data[name]).hexdigest()==audit['artifact_sha256'][f'cases/{i:04d}/{name}']
  prediction=json.loads(data['prediction.json']);calls={};unknown=set();corrected=set();recognized=set();loaded=[]
  for line in data['events.jsonl'].splitlines():
   e=json.loads(line);d=e.get('data',{})
   if e['type']=='tool/call':
    calls[d['callId']]=d
    n=d['name']
    if n.startswith('mcp__clinical__') and n.removeprefix('mcp__clinical__') in unknown:corrected.add(n.removeprefix('mcp__clinical__'))
   if e['type']=='tool/result':
    call=calls.get(d.get('message',{}).get('source',{}).get('callId'),{});name=call.get('name','')
    if d.get('error',{}).get('code')=='UNKNOWN_TOOL' and name in known:unknown.add(name)
    if name.startswith('mcp__clinical__') and not d.get('error'):recognized.add(name.removeprefix('mcp__clinical__'))
    if name=='skill' and '<skill_content ' in json.dumps(d.get('message',{}).get('content',[])):
     args=call.get('arguments',{});args=json.loads(args) if isinstance(args,str) else args;loaded.append(args.get('name'))
  rows.append(dict(position=i,label=prediction['expected_label'],correct=prediction['score']['correct'],prediction=prediction['score']['predicted_label'],status=prediction['status'],unknown=sorted(unknown),corrected=sorted(corrected),recognized=sorted(recognized),loaded=loaded))
 def summarize(group):
  return dict(cases=len(group),correct=sum(x['correct'] for x in group),unknown_clinical_name=sum(bool(x['unknown']) for x in group),unknown_lab_name=sum('laboratory_tests' in x['unknown'] for x in group),lab_corrected_after_unknown=sum('laboratory_tests' in x['corrected'] for x in group),unknown_lab_without_corrected_name=sum('laboratory_tests' in x['unknown'] and 'laboratory_tests' not in x['corrected'] for x in group),recognized_lab_result=sum('laboratory_tests' in x['recognized'] for x in group))
 output['runs'].append(dict(cutoff=t['cutoff'],seed=t['seed'],all=summarize(rows),pancreatitis=summarize([x for x in rows if x['label']=='pancreatitis'])))
 allrows[t['cutoff'],t['seed']]=rows
for seed in [0,1]:
 for a,b in zip(allrows[50,seed],allrows[100,seed]):
  if a['label']=='pancreatitis' and a['correct'] and not b['correct'] and 'laboratory_tests' in b['unknown'] and 'laboratory_tests' not in b['corrected']:
   output['paired_pancreatitis_candidates'].append(dict(seed=seed,position=b['position'],before=a,after=b))
options.output.write_text(json.dumps(output,indent=2)+'\n')
for row in output['runs']:print(json.dumps(row),flush=True)
print('paired_candidates',len(output['paired_pancreatitis_candidates']))
