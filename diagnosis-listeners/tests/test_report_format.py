import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from diagnosis_listeners.core import consensus
from diagnosis_listeners.reporting import fraction_report


class ReportFormatTests(unittest.TestCase):
    def test_same_word_and_csv_layout_marks_holdout_listeners_not_run(self, fixed_prefix=None, train_count=100, holdout_count=400, teacher_updates=False):
        total_count=train_count+holdout_count
        names=['listener_1','listener_2','listener_3'] if fixed_prefix else ['listener_25','listener_50','listener_75']
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);run=root/'full-synthetic-pilot';run.mkdir();records=[];plan=[]
            for i in range(total_count):
                case=f'{i:05d}';partition='train' if i<train_count else 'holdout';folder=run/'cases'/case
                main=folder/'main-agent';main.mkdir(parents=True)
                (main/'result.json').write_text(json.dumps(dict(status='completed')))
                listeners=[]
                for f in (25,50,75):
                    target=folder/f'listener-{f}';target.mkdir()
                    listener=dict(status='completed' if i<train_count else 'not_run',artifact=str(target/'result.json'),
                                  requested_fraction=(fixed_prefix or f)/100)
                    if i<train_count:listener['answer']=dict(disease_class='appendicitis')
                    (target/'result.json').write_text(json.dumps(listener));listeners.append(listener)
                update=dict(status='disabled')
                if i<train_count:
                    update=dict(status='deferred') if i%2==0 else dict(status='published',rules=[dict(supervision='gold-supervised')],window='window')
                item=dict(case=case,partition=partition,gold='appendicitis')
                record=dict(**item,source_status='completed',source_label='appendicitis',listeners=listeners,
                            consensus=consensus(listeners),skill_update=update)
                (folder/'record.json').write_text(json.dumps(record));records.append(record);plan.append(item)
            for i in range(train_count//2):
                window=run/'windows'/f'{i:05d}';window.mkdir(parents=True)
                (window/'result.json').write_text(json.dumps(dict(status='published',rules=[{}],student_format_repairs=0)))
            manifest=dict(plan=plan,started_unix=1792903260,window_size=2,max_skills=12,
                          fractions=[fixed_prefix]*3 if fixed_prefix else [25,50,75])
            if teacher_updates:
                manifest.update(protocol='windowed-teacher-update-v2', roles={
                    role: dict(model='Qwen/Qwen3-8B', endpoint='http://127.0.0.1:8108/v1')
                    for role in ['speaker', 'listener', 'teacher']})
            audit=dict(passed=True,scheduled_listeners=3*train_count,source_failures=0,listener_failures=0,
                       requests=100,teacher_requests=train_count//2,transport_errors=0,interrupted_requests=0,
                       request_peak_by_segment={'initial':6},training_case_peak_by_segment={'initial':2},
                       frozen_case_peak_by_segment={'initial':2})
            for name,value in [('manifest.json',manifest),('complete.json',dict(completed_unix=1792906665)),
                               ('audit.json',audit),('final-skills.json',[{}]*12)]:
                (run/name).write_text(json.dumps(value))
            fraction_report(records,run,total_count,complete=True)
            script=Path(__file__).resolve().parents[1]/'scripts/report_run.py'
            subprocess.run([sys.executable,str(script),'--run',str(run),'--output-dir',str(root/'reports')],
                           check=True,capture_output=True,text=True)
            with (root/'reports/RUN_synthetic-pilot_CASES.csv').open() as stream:rows=list(csv.DictReader(stream))
            self.assertEqual(len(rows),total_count)
            self.assertEqual(rows[0][names[0]],'appendicitis')
            for row in rows[train_count:]:
                self.assertEqual(row['main_correct'],'True')
                for name in names+['consensus']:
                    self.assertEqual(row[name],'N/A');self.assertEqual(row[name+'_correct'],'')
                self.assertEqual(row['consensus_abstained'],'')
            with ZipFile(root/'reports/RUN_synthetic-pilot_REPORT.docx') as z:
                xml=z.read('word/document.xml').decode()
                self.assertIn(f'Only the main agent ran on the {holdout_count:,} holdout cases',xml)
                self.assertIn('Main-agent confusion matrix: holdout',xml)
                self.assertIn('case-by-case results',xml)
                if teacher_updates:
                    self.assertIn('Teacher: advice + writes skills',xml)
                    self.assertIn('No separate reflection agent ran.',xml)
                    self.assertNotIn('Student: writes skills',xml)
                    self.assertIn('Teacher repair turns',xml)
                if fixed_prefix:
                    for i in range(1,4):self.assertIn(f'Listener {i} ({fixed_prefix}% prefix)',xml)
                self.assertGreaterEqual(xml.count('>N/A<'),4*holdout_count)

    def test_nonpilot_split_sizes_are_reported_and_validated(self):
        self.test_same_word_and_csv_layout_marks_holdout_listeners_not_run(train_count=10, holdout_count=14)

    def test_teacher_owned_updates_report_three_roles(self):
        self.test_same_word_and_csv_layout_marks_holdout_listeners_not_run(train_count=10, holdout_count=14, teacher_updates=True)

    def test_same_prefix_word_and_csv_use_actual_prefix_and_listener_ids(self):
        self.test_same_word_and_csv_layout_marks_holdout_listeners_not_run(fixed_prefix=50)


if __name__=='__main__':unittest.main()
