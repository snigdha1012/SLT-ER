"""Selected deidentified evidence; never exports patient identifiers or treatment."""
from pathlib import Path
import json,tarfile,hashlib,csv
import argparse
parser=argparse.ArgumentParser(description='Extract selected below-baseline errors from verified case archives.')
parser.add_argument('--runs-root',type=Path,required=True)
parser.add_argument('--output',type=Path,default=Path('results/below-baseline-examples.json'))
args=parser.parse_args()
if not __debug__:
 raise RuntimeError('Do not disable archive assertions with -O')
old=args.runs_root
name='moe-feedback-correctness-only-r02-trainseed2-ctx64k'
rows=[]
for n,pos,skill in [(50,16,'classic-imaging-interpretation'),(100,166,'appendicitis-early-ct-interpretation')]:
 for seed in (0,1):
  r=old/name/f'evaluations/after-{n:04d}-seed{seed}'
  idx=json.loads((r/'archive-index.json').read_text())
  rec=idx[f'cases/{pos:04d}']; archive=r/rec['archive']
  assert hashlib.sha256(archive.read_bytes()).hexdigest()==rec['sha256']
  with tarfile.open(archive) as t:
   raw=t.extractfile(next(z for z in t.getnames() if z.endswith('/events.jsonl'))).read()
  ev=[json.loads(x) for x in raw.splitlines()]
  calls={e['data']['callId']:e['data'] for e in ev if e['type']=='tool/call'}
  read=False; imaging=[]
  for e in ev:
   if e['type']!='tool/result':continue
   m=e['data']['message']; c=calls.get(m['source'].get('callId'),{})
   for block in m['content']:
    for b in block.get('content',[]):
     txt=b.get('text','')
     if c.get('name')=='skill' and f'<skill_content name="{skill}">' in txt and not block.get('isError'): read=True
     if c.get('name','').endswith('__imaging'):
      j=json.loads(txt)
      if 'text' in j:imaging.append(j['text'])
  base=list(csv.DictReader((old/f'local-empty-moe-seed{seed}-localdisk'/'case_results.csv').open()))[pos]
  scored=list(csv.DictReader((r/'case_results.csv').open()))[pos]
  assert int(base['position']) == int(scored['position']) == pos
  assert base['admission_id'] == scored['admission_id']
  assert base['correct']=='True' and scored['correct']=='False' and scored['status']=='completed'
  # Exact diagnosis is in final assistant text, not scorer's mapped label.
  texts=[b['text'] for e in ev if e['type']=='assistant/message' for b in e['data']['message']['content'] if b['type']=='text']
  diagnosis=json.loads(texts[-1])['diagnosis']
  if pos==16:
   excerpt='There is mild heterogeneous enhancement of the pancreatic\\nhead, though without suggestion of mass lesion.'
  else:
   excerpt='There is moderate thickening of the wall of the distal descending colon, with\\nadjacent pericolonic fat stranding and fascial thickening, likely representing\\ncolitis versus ____.'
  assert any(excerpt.replace("\\n", "\n") in s for s in imaging)
  rows.append(dict(training_cases=n,library='v20' if n==50 else 'v40',position=pos,seed=seed,gold=scored['expected_label'],baseline_correct=True,diagnosis=diagnosis,status=scored['status'],skill=skill,successful_skill_read=read,imaging_excerpt=excerpt.replace('\\n','\n'),archive_sha256=rec['sha256'],events_sha256=hashlib.sha256(raw).hexdigest()))
args.output.write_text(json.dumps({'source_run':name,'scope':'Selected completed errors in both seeds, with correct empty-library answers in both seeds. Positions are zero-based; excerpts retain upstream masking. Skill exposure is not causal attribution.','records':rows},indent=2)+'\n')
print([(r['position'],r['seed'],r['diagnosis'],r['successful_skill_read']) for r in rows])
