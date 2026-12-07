import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from diagnosis_listeners.client import Client
from diagnosis_listeners.windows import compact_payload


class ContextTests(unittest.TestCase):
    def test_budget_uses_server_tokens_and_clamps_output(self):
        calls=[]
        class Opener:
            def open(self,request,timeout):
                payload=json.loads(request.data);calls.append((request.full_url,payload))
                if request.full_url.endswith('/tokenize'):
                    return io.BytesIO(json.dumps(dict(count=31237,max_model_len=32768)).encode())
                return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='stop',message=dict(content='{}'))])).encode())
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.client.build_opener',return_value=Opener()):
            c=Client('http://127.0.0.1:8108/v1','model',d,max_tokens=2048)
            messages=[dict(role='user',content='Some observations.')]
            c.chat(messages,fit_context=True)
            self.assertEqual(calls[0][0],'http://127.0.0.1:8108/tokenize')
            self.assertEqual(calls[0][1]['messages'],messages)
            self.assertEqual(calls[0][1]['chat_template_kwargs'],dict(enable_thinking=True))
            self.assertEqual(calls[1][1]['max_tokens'],1467)
            budget=json.loads((Path(d)/'requests/00001/context-budget.json').read_text())
            self.assertLessEqual(budget['input_tokens']+budget['output_tokens']+budget['safety_margin'],budget['context_limit'])

    def test_thinking_on_and_off_match_tokenization_and_generation(self):
        for enabled in [True, False]:
            with self.subTest(thinking=enabled):
                calls=[]
                class Opener:
                    def open(self,request,timeout):
                        calls.append(json.loads(request.data))
                        response = dict(count=100,max_model_len=32768) if request.full_url.endswith('/tokenize') else dict(
                            choices=[dict(finish_reason='stop',message=dict(content='{}'))])
                        return io.BytesIO(json.dumps(response).encode())
                with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.client.build_opener',return_value=Opener()):
                    client=Client('http://127.0.0.1:8108/v1','model',d,max_tokens=2048,enable_thinking=enabled)
                    client.chat([dict(role='user',content='Evidence')],fit_context=True)
                    self.assertEqual(len(calls),2)
                    self.assertTrue(all(c['chat_template_kwargs']==dict(enable_thinking=enabled) for c in calls))
                    self.assertEqual(calls[-1]['max_tokens'],2048)

    def test_budget_checked_again_for_repair_history_and_rejects_oversize_input_before_generation(self):
        calls=[]
        class Opener:
            def open(self,request,timeout):
                payload=json.loads(request.data)
                if request.full_url.endswith('/tokenize'):
                    return io.BytesIO(json.dumps(dict(count=32700 if len(payload['messages'])>1 else 100,
                                                     max_model_len=32768)).encode())
                calls.append(payload)
                return io.BytesIO(json.dumps(dict(choices=[dict(finish_reason='stop',message=dict(content='{}'))])).encode())
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.client.build_opener',return_value=Opener()):
            c=Client('http://127.0.0.1:8108/v1','model',d,max_tokens=2048)
            messages=[dict(role='user',content='Original context')]
            c.chat(messages,fit_context=True)
            self.assertEqual(calls[0]['max_tokens'],2048)
            messages.extend([dict(role='assistant',content='Invalid submission'),dict(role='user',content='Repair it')])
            with self.assertRaisesRegex(ValueError,'insufficient output space'):
                c.chat(messages,fit_context=True)
            self.assertEqual(len(calls),1)
            self.assertTrue((Path(d)/'requests/00002/error.json').exists())

    def test_compaction_preserves_all_observations_case_identity_and_quote_references(self):
        text='A long clinical observation. '*200
        def case(i):
            a=dict(disease_class='appendicitis',diagnosis='appendicitis',supporting_evidence=[
                dict(evidence_id='E0000',quote=text,interpretation='Finding')])
            return dict(case=i,gold_label='appendicitis',speaker=dict(answer=copy.deepcopy(a)),
                        listeners=[dict(answer=copy.deepcopy(a))])
        payload=dict(cases=[case('00000'),case('00001')],previous_skills=[],evidence=[
            dict(id=f'C{i}:{r}:E0000',case=i,gold_label='appendicitis',observation=text)
            for i in ['00000','00001'] for r in ['L0','S']])
        before=copy.deepcopy(payload);packed=compact_payload(payload)
        self.assertEqual(payload,before)
        self.assertEqual(len(packed['evidence']),2)  # Identical text in different cases stays separate.
        available={e['id']:e for e in packed['evidence']}
        self.assertEqual(set(packed['evidence_aliases']),{e['id'] for e in payload['evidence']})
        for e in payload['evidence']:
            canonical=packed['evidence_aliases'][e['id']]
            self.assertEqual(available[canonical]['observation'],e['observation'])
            self.assertEqual(available[canonical]['case'],e['case'])
        for c in packed['cases']:
            for answer in [c['speaker']['answer'],c['listeners'][0]['answer']]:
                citation=answer['supporting_evidence'][0]
                self.assertEqual(available[citation['quote_ref']]['observation'],text)
                self.assertEqual(citation['evidence_id'],citation['quote_ref'])
                self.assertEqual(citation['interpretation'],'Finding')
        self.assertLess(len(json.dumps(packed)),len(json.dumps(payload))/2)

    def test_http_error_body_is_saved_for_diagnosis(self):
        class Opener:
            def open(self,request,timeout):
                raise HTTPError(request.full_url,400,'Bad Request',{},io.BytesIO(b'{"error":"context too long"}'))
        with tempfile.TemporaryDirectory() as d,patch('diagnosis_listeners.client.build_opener',return_value=Opener()):
            c=Client('http://127.0.0.1:8108/v1','model',d)
            with self.assertRaises(HTTPError):c.chat([dict(role='user',content='context')])
            error=json.loads((Path(d)/'requests/00001/error.json').read_text())
            self.assertEqual(error['http_status'],400)
            self.assertEqual(error['response_body'],'{"error":"context too long"}')


if __name__=='__main__':unittest.main()
