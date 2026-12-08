"""Actual fixed-script paired QA; never represent the fixture as model inference."""
import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from snowrealm_factory import paired_capture
from snowrealm_factory.benchmark import digest_bytes
import test_quality_capture as fixture


class PairedCaptureTests(unittest.TestCase):
    def setUp(self):
        f=fixture.QualityCaptureTests('test_actual_unit_integration_error_boundary_capture')
        f.setUp();self.addCleanup(f.doCleanups);f.build();self.f=f
        self.s=f.s;self.license=f.license;self.job=self.s.store.directory('a')
        self.config={'profile':{'model':'NO_MODEL_FIXED_SCRIPT','toolset':'Python isolated QA','settings':'UTF-8 LF'},
                     'baseline':{'kind':'no_skill','name':'Original naive QA baseline','version':'1'},'repetitions':2}
        self.calls=[]

    def preview(self,**kw):
        return paired_capture.preview(self.s,'a','0.1.0',self.config,**kw)

    def run_capture(self,adapter=None,confirm=lambda _:True,**kw):
        pre=self.preview(**kw)
        return paired_capture.capture(self.s,'a','0.1.0',self.config,expected_sha256=pre['capture_sha256'],
            adapter=adapter or self.adapter,confirm=confirm,license_path=self.license,**kw)

    def adapter(self,request,payload):
        self.assertEqual(set(request),{'case_id','repetition','arm','input','profile','baseline_kind'})
        self.assertFalse(any(k.startswith('tests/') for k in payload))
        regs=list((self.job/'evidence').glob('paired-*/registration.json'))
        self.assertTrue(regs);self.assertEqual(json.loads(regs[-1].read_text())['registration']['config'],self.config)
        self.calls.append((request['case_id'],request['repetition'],request['arm']))
        if request['arm']=='candidate':
            actual=self.f.adapter({'id':request['case_id'],'level':'integration','input':request['input']},payload)['output']
        else:
            self.assertEqual(payload,{})
            code='import sys,json; s=sys.stdin.buffer.read().decode("utf-8"); sys.stdout.buffer.write((json.dumps({"count":len(s.splitlines())},separators=(",",":"))+"\\n").encode())'
            actual=subprocess.run([sys.executable,'-I','-B','-c',code],input=request['input'].encode(),capture_output=True,check=True,timeout=10).stdout
        return {'status':'COMPLETED','output':actual,'session_id':f'session-{len(self.calls)}',
            'profile':request['profile'],'trigger':'SKILL_ACTIVE' if request['arm']=='candidate' else 'NO_SKILL'}

    def test_actual_twenty_fixed_script_executions_and_receipts(self):
        r=self.run_capture();p=self.preview()
        self.assertEqual(len(self.calls),20)
        self.assertEqual(self.calls[:4],[(p['schedule'][0]['case_id'],1,'baseline'),(p['schedule'][0]['case_id'],1,'candidate'),
            (p['schedule'][0]['case_id'],2,'candidate'),(p['schedule'][0]['case_id'],2,'baseline')])
        self.assertEqual(r['report']['expected_pairs'],10)
        self.assertEqual(r['report']['completed_pairs'],10)
        self.assertEqual(r['report']['paired_passes'],{'baseline':4,'candidate':10})
        self.assertEqual(r['report']['delta_percentage_points'],60)
        self.assertEqual(r['trigger_verification'],'CALLER_REPORTED')
        self.assertFalse(r['release_authorized']);self.assertFalse(r['ledger_updated'])
        self.assertTrue(all(t['status']=='TODO' for t in self.s._read(self.job)['tasks']))
        self.assertEqual(json.loads((self.job/'evidence'/r['run_id']/'report.json').read_text()),r)
        for row in r['receipts']:
            self.assertEqual(digest_bytes((self.job/row['output']).read_bytes()),row['sha256'])

    def test_no_host_preserves_not_run(self):
        r=self.run_capture(adapter=lambda *_:dict(status='NOT_RUN',output=None,session_id=None,profile=None,trigger=None))
        self.assertEqual(r['report']['status'],'INCOMPLETE');self.assertIsNone(r['report']['candidate_score_percent'])
        self.assertTrue(all(x['status']=='NOT_RUN' for x in r['receipts']))

    def test_trigger_failure_is_error_even_with_matching_output(self):
        def broken(request,payload):
            r=self.adapter(request,payload)
            if request['arm']=='candidate':r['trigger']='SKILL_INACTIVE'
            return r
        r=self.run_capture(adapter=broken)
        self.assertEqual(r['report']['paired_passes']['candidate'],0)
        self.assertTrue(all(x['status']=='ERROR' for x in r['receipts'] if x['arm']=='candidate'))

    def test_reused_session_and_mismatched_profile_rejected(self):
        for mutation in ('session','profile'):
            def broken(request,payload):
                r=self.adapter(request,payload)
                if mutation=='session':r['session_id']='reused'
                else:r['profile']={**request['profile'],'model':'different'}
                return r
            with self.assertRaises(ValueError):self.run_capture(adapter=broken)
        self.assertFalse(list((self.job/'evidence').glob('paired-*/report.json')))

    def test_free_competitor_source_bound_without_claiming_rights(self):
        self.config['baseline']={'kind':'free_competitor','name':'Synthetic source fixture','version':'1'}
        bundle=b'# Synthetic free competitor fixture\nUse an independently written line count rule.\n'
        source={'url':'https://example.org/skill','license':'Synthetic fixture only','access':'FREE','sha256':digest_bytes(bundle)}
        pre=self.preview(source=source,bundle=bundle)
        self.assertEqual(pre['baseline_identity']['rights'],'DECLARED_NOT_VERIFIED')
        for wrong in ({**source,'access':'PAID'},{**source,'sha256':'0'*64},{**source,'url':'file:///tmp/skill'}):
            with self.assertRaises(ValueError):self.preview(source=wrong,bundle=bundle)
        with self.assertRaises(ValueError):self.preview(source=source,bundle=bundle+b'changed')
        self.assertNotEqual(pre['capture_sha256'],self.preview(source={**source,'license':'Other terms'},bundle=bundle)['capture_sha256'])
        with self.assertRaises(ValueError):paired_capture.capture(self.s,'a','0.1.0',self.config,expected_sha256=pre['capture_sha256'],
            source={**source,'license':'Other terms'},bundle=bundle,adapter=self.adapter,confirm=lambda _:True,license_path=self.license)

    def test_decline_and_license_recheck(self):
        with self.assertRaises(PermissionError):self.run_capture(confirm=lambda _:False)
        self.assertEqual(self.calls,[]);self.assertFalse((self.job/'evidence').exists())
        pre=self.preview()
        with self.assertRaises(PermissionError):paired_capture.capture(self.s,'a','0.1.0',self.config,
            expected_sha256=pre['capture_sha256'],adapter=self.adapter,confirm=lambda _:True)

    def test_lifecycle_change_after_callback_stops(self):
        def change(request,payload):
            r=self.adapter(request,payload)
            self.s.store.apply('a','pause',expected_revision=self.s.store.read('a')['revision'])
            return r
        with self.assertRaises((ValueError,PermissionError)):self.run_capture(adapter=change)
        self.assertEqual(len(self.calls),1)
        self.assertFalse(list((self.job/'evidence').glob('paired-*/report.json')))
