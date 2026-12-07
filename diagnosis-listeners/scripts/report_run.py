"""Build Word/CSV reports using the saved split sizes, including main-agent-only holdouts."""
import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run',type=Path,help='Completed run directory; defaults to the latest launched job')
parser.add_argument('--output-dir',type=Path,default=root/'reports')
args=parser.parse_args()
if args.run:
 run=args.run.resolve()
else:
 job=max((root/'runs').glob('job-*/runner.json'),key=lambda p:p.stat().st_mtime)
 command=json.loads(job.read_text())['command']
 run=Path(command[command.index('--output')+1])
m=json.loads((run/'manifest.json').read_text());complete=json.loads((run/'complete.json').read_text())
audit=json.loads((run/'audit.json').read_text());summary=json.loads((run/'fraction-summary.json').read_text())
records=[json.loads((run/'cases'/item['case']/'record.json').read_text()) for item in m['plan']]
expected_partitions=Counter(item['partition'] for item in m['plan'])
train_count=expected_partitions['train'];holdout_count=expected_partitions['holdout'];total_count=len(m['plan'])
assert audit['passed'] and len(records)==total_count
assert Counter(r['partition'] for r in records)==expected_partitions
windows=[json.loads(p.read_text()) for p in sorted((run/'windows').glob('*/result.json'))]
roles=[(p,json.loads(p.read_text())) for p in run.glob('cases/*/*/result.json')]
corrections=Counter()
for p,r in roles:
 corrections[p.parent.name]+=len(r.get('quote_corrections',[]))
assert sum(r['status']!='not_run' for p,r in roles)==total_count+audit['scheduled_listeners']
prefixes=m.get('fractions',[25,50,75])
fixed_prefix=len(set(prefixes))==1
listener_names=[f'Listener {i+1} ({f}% prefix)' for i,f in enumerate(prefixes)]
output_names=['Main agent']+listener_names+['Consensus']
short_names=[f'L{i+1}' for i in range(3)] if fixed_prefix else ['L25','L50','L75']
outputs=['main']+(['listener_1','listener_2','listener_3'] if fixed_prefix else ['listener_25','listener_50','listener_75'])+['consensus']
labels=['appendicitis','cholecystitis','diverticulitis','pancreatitis']
codes=dict(zip(labels,['A','C','D','P']))
def predictions(r):
 return [r.get('source_label')]+[x.get('answer',{}).get('disease_class') if x['status']=='completed' else None for x in r['listeners']]+[r['consensus']['disease_class']]
def rows_for(split):return [r for r in records if split=='all' or r['partition']==split]
def applicable(r,i):
 return i==0 or (r['listeners'][i-1]['status']!='not_run' if i<4 else r['consensus'].get('status')!='not_run')
def eligible(rows,i):return [r for r in rows if applicable(r,i)]
def correct(rows,i):return sum(predictions(r)[i]==r['gold'] for r in rows)
def percent(n,d):return f'{n/d:.2%}' if d else 'N/A'
def score(rows,i):
 selected=eligible(rows,i)
 return f'{correct(selected,i)}/{len(selected)} ({percent(correct(selected,i),len(selected))})' if selected else 'N/A (not run)'
def cell(r,i):
 if not applicable(r,i):return 'N/A'
 value=predictions(r)[i]
 return codes[value]+(' +' if value==r['gold'] else ' -') if value in codes else ('ABST' if i==4 else 'FAIL')
def stamp(t):return datetime.fromtimestamp(t,ZoneInfo('America/Chicago')).strftime('%b %d, %Y, %I:%M:%S %p %Z')
for i,f in enumerate(['25','50','75']):
 for group in ['all','train','holdout']:
  assert correct(rows_for(group),i+1)==summary['fractions'][f][group]['correct']
assert correct(records,0)==summary['source_correct'] and correct(records,4)==summary['consensus_correct']

outdir=args.output_dir;outdir.mkdir(parents=True,exist_ok=True)
tag=run.parent.name if run.name=='experiment' else run.name.removeprefix('full-')
csv_path=outdir/f'RUN_{tag}_CASES.csv'
fields=['case','split','gold']
for name in outputs:fields.extend([name,name+'_correct'])
fields+=['consensus_abstained','case_update_status','training_window','window_update_status','record_path']
with csv_path.open('w',newline='') as stream:
 writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
 for r in records:
  row=dict(case=r['case'],split=r['partition'],gold=r['gold'],
   consensus_abstained=r['consensus']['disease_class'] is None if applicable(r,4) else '',case_update_status=r['skill_update']['status'],
   training_window=f'{int(r["case"])//m["window_size"]:05d}' if r['partition']=='train' else '',
   window_update_status=windows[int(r['case'])//m['window_size']]['status'] if r['partition']=='train' else 'disabled',
   record_path=str(run/'cases'/r['case']/'record.json'))
  for i,(name,value) in enumerate(zip(outputs,predictions(r))):
   row[name]=(value or ('ABSTAIN' if i==4 else 'FAILED')) if applicable(r,i) else 'N/A'
   row[name+'_correct']=value==r['gold'] if applicable(r,i) else ''
  writer.writerow(row)

ns='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
parts=[]
def para(text,style=None):
 prop=f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ''
 return f'<w:p>{prop}<w:r><w:t xml:space="preserve">{escape(str(text))}</w:t></w:r></w:p>'
def p(text,style=None):parts.append(para(text,style))
def h(text):p(text,'Heading1')
def page():parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
def table(headers,rows,widths=None,small=False):
 widths=widths or [9360//len(headers)]*len(headers)
 out=['<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblBorders>']
 for edge in ['top','left','bottom','right','insideH','insideV']:out.append(f'<w:{edge} w:val="single" w:sz="4" w:color="D8E0E8"/>')
 out.append('</w:tblBorders><w:tblCellMar><w:top w:w="45" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="45" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>')
 out.extend(f'<w:gridCol w:w="{w}"/>' for w in widths);out.append('</w:tblGrid>')
 for i,row in enumerate([headers]+rows):
  out.append('<w:tr><w:trPr><w:cantSplit/>'+('<w:tblHeader/>' if i==0 else '')+'</w:trPr>')
  for value,w in zip(row,widths):
   out.append(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>'+('<w:shd w:fill="E6EEF5"/>' if i==0 else '')+'</w:tcPr>'+para(value,'TableHeader' if i==0 else ('CaseCell' if small else 'TableText'))+'</w:tc>')
  out.append('</w:tr>')
 out.append('</w:tbl>');parts.append(''.join(out))

holdout=rows_for('holdout');training=rows_for('train')
main_only=not eligible(holdout,1)
p('Diagnostic listener experiment','Title');p(f'Final results and all {total_count:,} cases','Subtitle')
p('Run: '+run.name,'Small')
teacher_updates=m.get('protocol') in {'windowed-teacher-update-v2','windowed-teacher-rule-store-v3'}
h('Completion and scope')
p(f'The run completed exactly {train_count:,} training cases and {holdout_count:,} held-out cases from the saved split. The artifact audit passed, and the runner exited with code 0.')
p('Split manifest: '+str(m.get('arguments',{}).get('split','Recorded in the run manifest.')),'Small')
p('Started: '+stamp(m['started_unix'])+'\nCompleted: '+stamp(complete['completed_unix'])+'\nElapsed: '+str(datetime.fromtimestamp(complete['completed_unix'])-datetime.fromtimestamp(m['started_unix'])).split('.')[0],'Small')
h(f'Primary results: {holdout_count:,}-case frozen holdout')
table(['Output','Correct / cases','Accuracy'],[[name,f'{correct(holdout,i)}/{len(eligible(holdout,i))}' if eligible(holdout,i) else 'Not run',percent(correct(holdout,i),len(eligible(holdout,i)))] for i,name in enumerate(output_names)],[3900,2700,2760])
if main_only:
 p(f'Only the main agent ran on the {holdout_count:,} holdout cases, using the final frozen skills. Listeners, consensus, and skill-learning agents were not run during holdout evaluation. Their holdout results are N/A, not failures or abstentions.')
else:
 best=max(range(5),key=lambda i:correct(holdout,i))
 p(f'The highest measured holdout accuracy was {percent(correct(holdout,best),holdout_count)} for {outputs[best]}. These are descriptive comparisons from this single run, without significance testing.')
p(f'Scheduled main-agent failures: {audit["source_failures"]}; scheduled listener failures: {audit["listener_failures"]}. A valid but incorrect diagnosis is not a validation failure. Consensus abstentions count as incorrect only where consensus was scheduled.')
h('Model roles')
role_specs=m.get('roles') or dict(speaker=dict(model='Qwen/Qwen3-4B',endpoint='http://127.0.0.1:20977/v1'),
    listener=dict(model='Qwen/Qwen3-4B',endpoint='http://127.0.0.1:20977/v1'),
    teacher=dict(model='Qwen/Qwen3-8B',endpoint='http://127.0.0.1:8108/v1'),
    student_reflection=dict(model='Qwen/Qwen3-4B',endpoint='http://127.0.0.1:20977/v1'))
table(['Role','Model','Endpoint'],[[label,role_specs[role]['model'],role_specs[role]['endpoint']] for role,label in [
    ('speaker','Speakers / main agents'),('listener','Training listeners' if main_only else 'All three listeners'),
    ('teacher','Teacher: advice + writes skills' if teacher_updates else 'Teacher: advice only'),
    *([] if teacher_updates else [('student_reflection','Student: writes skills')])]],[3600,2400,3360])
p('Skill-learning agents received training gold labels only after all window diagnoses finished. The holdout received frozen skills and no skill updates.','Small')

page();p('Protocol and learning results','Title')
h('Accuracy by split')
table(['Output',f'Training ({train_count:,})',f'Holdout ({holdout_count:,})',f'All cases ({total_count:,})'],[[name,score(training,i),score(holdout,i),score(records,i)] for i,name in enumerate(output_names)],[2350,2180,2415,2415])
p(f'Training accuracy describes an evolving skill library, while holdout accuracy describes the final frozen library. Primary evaluation is the {holdout_count:,}-case holdout. Each output uses only its scheduled cases as its denominator; unscheduled outputs are N/A. The combined main-agent score mixes training and holdout conditions.')
h('Window protocol')
p(f'Training used {len(windows)} ordered windows of {m.get("window_size",2)} cases. Cases within a window shared a frozen skill snapshot. Each main agent collected four clinical tool rounds. Three fresh listeners used the prefixes specified below, then continued independently. Two matching valid listener classes formed consensus; otherwise consensus abstained.')
if teacher_updates:
 p(f"One {role_specs['teacher']['model']} teacher reviewed every case in each training window, including gold labels, gave advice, and then proposed evidence-linked rules in the same conversation. Only validated teacher submissions changed the library for the next window. No separate reflection agent ran.")
else:
 p(f"One {role_specs['teacher']['model']} teacher advice session reviewed every case in each training window, including gold labels. A separate {role_specs['student_reflection']['model']} student reflection assessed the advice and proposed evidence-linked rules. Only validated student submissions changed the library for the next window.")
p('Listener prefixes: '+', '.join(listener_names)+'. Each listener used a fresh conversation and a distinct recorded seed.')
h('Skill publication')
repairs=sum(w.get('teacher_format_repairs',w.get('student_format_repairs',0)) for w in windows)
repair_windows=sum(w.get('teacher_format_repairs',w.get('student_format_repairs',0))>0 for w in windows)
active_rules=len(json.loads((run/'final-skills.json').read_text()))
table(['Measure','Result'],[['Training windows / teacher generation requests',f'{len(windows)} / {audit["teacher_requests"]}'],['Published window updates',str(sum(w['status']=='published' for w in windows))],['Skipped window updates',str(sum(w['status']=='skipped' for w in windows))],['Individual rules published',str(sum(len(w['rules']) for w in windows))],['Final active library',f'{active_rules} rules'],['Teacher repair turns' if teacher_updates else 'Student repair turns',f'{repairs} across {repair_windows} windows']],[6200,3160])
p(f'The library capacity is {m["max_skills"]} rules; {sum(len(w["rules"]) for w in windows)} rules were published over training. Gold supervision avoids treating incorrect consensus as the target diagnosis. It does not establish that each generated rule is medically correct. This run has no matched no-learning control, so it does not isolate the benefit of skill updates.')
p('The model weights were not fine-tuned. Listener variants share the same model weights, so their errors can be correlated.','Small')

page();p('Holdout performance by disease','Title')
h('Correct diagnoses / class cases (accuracy)')
rows=[]
for label in labels:
 selected=[r for r in holdout if r['gold']==label]
 rows.append([label.capitalize(),str(len(selected))]+[f'{correct(selected,i)} ({percent(correct(selected,i),len(selected))})' if eligible(selected,i) else 'N/A' for i in range(5)])
table(['Disease','Cases','Main']+short_names+['Consensus'],rows,[2100,600,1332,1332,1332,1332,1332],small=True)
p('Listener columns identify the three conversations using the configured prefixes. Each class denominator includes every case in that class; consensus abstentions are incorrect.','Small')
h(('Main-agent' if main_only else 'Consensus')+' confusion matrix: holdout')
rows=[]
for label in labels:
 selected=[r for r in holdout if r['gold']==label]
 counts=Counter(predictions(r)[0 if main_only else 4] for r in selected)
 rows.append([label.capitalize()]+[str(counts[x]) for x in labels]+[str(counts[None])])
table(['Gold class','Pred A','Pred C','Pred D','Pred P','No answer' if main_only else 'Abstain'],rows,[2600,1352,1352,1352,1352,1352])
p('A = appendicitis; C = cholecystitis; D = diverticulitis; P = pancreatitis. Rows are gold classes and columns are '+('main-agent' if main_only else 'consensus')+' predictions.','Small')
h('Cases with incorrect or abstaining outputs')
primary=0 if main_only else 4
wrong=[r for r in holdout if predictions(r)[primary]!=r['gold']]
p(f'{"The main agent" if main_only else "Consensus"} was incorrect or did not produce a diagnosis on {len(wrong)} holdout cases. The appendix and CSV identify these cases individually.')
h('Interpretation')
p('This report describes a single completed run. It does not establish that performance will generalize to a new dataset, model, or inference seed, or isolate the benefit of learning from other protocol choices.')

page();p('Failures, corrections, and audit','Title')
table(['Check','Recorded result'],[['Covered cases / scheduled listeners',f'{len(records)} / {audit["scheduled_listeners"]}'],['Main-agent / listener validation failures',f'{audit["source_failures"]} / {audit["listener_failures"]}'],['Transport errors / interrupted requests',f'{audit["transport_errors"]} / {audit["interrupted_requests"]}'],['Speaker/listener generation requests' if teacher_updates else 'Speaker/listener/reflection generation requests',str(audit['requests'])],['Teacher generation requests',str(audit['teacher_requests'])],['Peak speaker/listener concurrency' if teacher_updates else 'Peak speaker/listener/reflection concurrency',str(max(audit['request_peak_by_segment'].values()))],['Peak case concurrency',f'{max(audit["training_case_peak_by_segment"].values())} training; {max(audit["frozen_case_peak_by_segment"].values())} frozen evaluation'],['Audit / runner exit','Passed / 0']],[6300,3060])
p('Generation counts exclude the additional /tokenize calls used for skill-learning context checks. The audit checked split membership/order, output validation, skill lineage, window publication, frozen evaluation, token budgets, and request/case concurrency.')
h('Quotation handling')
p(f'{sum(corrections.values()):,} main-agent/listener outputs received automatic quotation correction. A non-verbatim quote was replaced with its complete cited observation, preserving the disease class, diagnosis, interpretation, and evidence ID. The original and corrected answers are retained in the role result artifacts. This verifies quotation provenance, not clinical support.')
table(['Role','Outputs with quote corrections'],[[name,str(corrections[key])] for key,name in [('main-agent','Main agent')]+list(zip(['listener-25','listener-50','listener-75'],listener_names))],[6300,3060])
h('Source artifacts')
p('This report contains case IDs and diagnostic class predictions, without patient histories, patient identifiers, or clinical observation quotations. The CSV uses full class names and includes correctness flags and local record paths.')
for f in ['manifest.json','complete.json','fraction-summary.json','audit.json']:
 p(str(run/f),'Small')
p('Case records: '+str(run/'cases/*/record.json'),'Small')
p('Window records: '+str(run/'windows/*/result.json'),'Small')
p('CSV: '+csv_path.name,'Small')
p('Prepared '+datetime.now(ZoneInfo('America/Chicago')).strftime('%B %d, %Y')+', using final completed artifacts.','Small')

for split,title in [('train','Training'),('holdout','Holdout')]:
 selected=rows_for(split)
 for start in range(0,len(selected),40):
  chunk=selected[start:start+40];page();p(f'{title}: case-by-case results','Title')
  p(f'Cases {chunk[0]["case"]}–{chunk[-1]["case"]} | '+('Evolving training skills' if split=='train' else 'Final frozen skills'),'Subtitle')
  p('A = appendicitis; C = cholecystitis; D = diverticulitis; P = pancreatitis.\n+ = correct; - = incorrect; ABST = consensus abstention; N/A = not run.','Small')
  table(['Case','Gold','Main']+short_names+['Consensus'],[
   [r['case'],codes[r['gold']]]+[cell(r,i) for i in range(5)]
   for r in chunk],[1200,1000,1350,1350,1350,1350,1760],small=True)
  primary=0 if split=='holdout' and main_only else 4
  p(f'This page: {"main agent" if primary==0 else "consensus"} correct {correct(chunk,primary)}/{len(chunk)}. The CSV contains full disease names and all output correctness flags.','Small')

styles=f'<?xml version="1.0" encoding="UTF-8"?><w:styles xmlns:w="{ns}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="21"/><w:color w:val="243447"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="110" w:line="250" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
for name,size,color in [('Title',34,'163B56'),('Subtitle',24,'52748B'),('Heading1',25,'163B56'),('Small',17,'526171'),('TableText',19,'243447'),('CaseCell',18,'243447'),('TableHeader',18,'163B56')]:
 bold='<w:b/>' if name in ['Title','Heading1','TableHeader'] else ''
 keep='<w:keepNext/>' if name in ['Title','Subtitle','Heading1'] else ''
 styles+=f'<w:style w:type="paragraph" w:styleId="{name}"><w:name w:val="{name}"/><w:pPr>{keep}<w:spacing w:before="{140 if name=="Heading1" else 0}" w:after="{0 if name=="CaseCell" else 65}"/></w:pPr><w:rPr>{bold}<w:sz w:val="{size}"/><w:color w:val="{color}"/></w:rPr></w:style>'
styles+='</w:styles>'
footer=f'<?xml version="1.0"?><w:ftr xmlns:w="{ns}"><w:p><w:pPr><w:jc w:val="right"/></w:pPr><w:r><w:t>Run {escape(tag)} | Page </w:t></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'
document=f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{ns}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'+''.join(parts)+'<w:sectPr><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="800" w:right="1080" w:bottom="800" w:left="1080" w:footer="360"/></w:sectPr></w:body></w:document>'
files={'[Content_Types].xml':'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>',
'_rels/.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
'word/_rels/document.xml.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>',
'word/document.xml':document,'word/styles.xml':styles,'word/footer1.xml':footer}
for value in files.values():ET.fromstring(value)
docx_path=outdir/f'RUN_{tag}_REPORT.docx'
with ZipFile(docx_path,'w',ZIP_DEFLATED) as z:
 for name,value in files.items():z.writestr(name,value)
with ZipFile(docx_path) as z:
 assert z.testzip() is None
 tree=ET.fromstring(z.read('word/document.xml'))
 tables=tree.findall('.//{'+ns+'}tbl')
 case_rows=sum(len(t.findall('{'+ns+'}tr'))-1 for t in tables if list(t.iter('{'+ns+'}t'))[0].text=='Case')
 assert case_rows==total_count
 text=' '.join(tree.itertext());assert percent(correct(holdout,0),holdout_count) in text
with csv_path.open() as stream:
 rows=list(csv.DictReader(stream))
 assert len(rows)==total_count and len({r['case'] for r in rows})==total_count
 assert sum(r['consensus_correct']=='True' for r in rows)==correct(records,4)
 assert sum(r['split']=='holdout' and r[outputs[3]+'_correct']=='True' for r in rows)==correct(holdout,3)
print('Word report:',docx_path)
print('Case CSV:',csv_path)
print(f'Validated {total_count} case rows in both files; metrics match final run summaries.')
