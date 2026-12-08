"""Real local QA outputs, not an external provider or reviewer identity test."""
import base64
import contextlib
import copy
import io
import json
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from snowrealm_factory import licensing, quality_workflow as workflow
from snowrealm_factory.benchmark import digest_bytes
from snowrealm_factory.intake_service import digest
from snowrealm_factory.quality import _evidence
from snowrealm_factory.release import CHECKS, _attestation, review_request
from snowrealm_factory.core_cli import main
from snowrealm_factory.workbench import schema
import test_paired_capture as fixture


class HostWorkflowTests(unittest.TestCase):
    def setUp(self):
        f=fixture.PairedCaptureTests('test_actual_twenty_fixed_script_executions_and_receipts')
        f.setUp();self.addCleanup(f.doCleanups);self.f=f
        self.s=f.s;self.job=f.job;self.license=f.license
        self.spec={'host':'codex','config':copy.deepcopy(f.config),'source':None,'bundle':None}
        self.version='0.1.0'

    def preview(self):
        return workflow.preview(self.s,'a',self.version,self.spec)

    def register(self,confirm=lambda _:True):
        return workflow.register(self.s,'a',self.version,self.spec,expected_sha256=self.preview()['packet_sha256'],confirm=confirm,license_path=self.license)

    def report(self,obs):
        return workflow.report(self.s,'a',self.version,self.spec,obs,license_path=self.license)

    def observed(self,slot,i,trigger=None):
        arm=slot['arm']; inp=slot['input']
        if arm=='candidate':
            from snowrealm_factory.product_artifacts import _read_version
            raw=self.f.f.adapter({'id':slot['case_id'],'level':'integration','input':inp},_read_version(self.job,self.version)[1])['output']
        else:
            import subprocess,sys
            raw=subprocess.run([sys.executable,'-I','-c','import sys,json; sys.stdout.buffer.write((json.dumps({"count":len(sys.stdin.buffer.read().decode("utf-8").splitlines())},separators=(",",":"))+"\\n").encode("utf-8"))'],input=inp.encode(),capture_output=True,check=True,timeout=10).stdout
        def evidence(suffix,data):
            path='evidence/host-'+str(i)+'-'+suffix+'.txt';(self.job/path).write_bytes(data)
            return {'path':path,'sha256':digest_bytes(data)}
        return {k:slot[k] for k in ('case_id','repetition','arm')} | {'status':'COMPLETED','session_id':f'local-{i}',
            'profile':self.spec['config']['profile'],'trigger':trigger or ('SKILL_ACTIVE' if arm=='candidate' else 'NO_SKILL'),
            'output':evidence('output',raw),'trace':evidence('trace',b'Fixed-script QA fixture; not actual host activation.')}

    def test_registered_twenty_actual_outputs(self):
        p=self.register()
        self.assertEqual(len(p['slots']),20);self.assertNotIn('expected_output',json.dumps(p))
        self.assertTrue(p['registered']);self.assertFalse(p['release_authorized'])
        with self.assertRaises(FileExistsError):self.register()
        rows=[self.observed(slot,i) for i,slot in enumerate(p['slots'])]
        result=self.report({'packet_sha256':p['packet_sha256'],'trials':rows})
        self.assertEqual(result['report']['paired_passes'],{'baseline':4,'candidate':10})
        self.assertEqual(result['trigger_verification'],'TRACE_PRESENT_NOT_AUTHENTICATED')
        self.assertFalse(result['release_authorized'])

    def test_unregistered_missing_and_decline(self):
        p=self.preview();obs={'packet_sha256':p['packet_sha256'],'trials':[]}
        with self.assertRaises(PermissionError):self.register(lambda _:False)
        with self.assertRaises(ValueError):self.report(obs)
        self.register();r=self.report(obs)
        self.assertEqual(r['report']['status'],'INCOMPLETE');self.assertIsNone(r['report']['candidate_score_percent'])

    def test_trace_output_hash_session_and_trigger(self):
        p=self.register();rows=[self.observed(slot,i,'UNKNOWN') for i,slot in enumerate(p['slots'][:2])]
        obs={'packet_sha256':p['packet_sha256'],'trials':rows}
        self.assertEqual(self.report(obs)['report']['rows'][0]['candidate']['status'],'ERROR')
        for change in ('profile','session','hash','trace','status'):
            bad=copy.deepcopy(obs)
            if change=='profile':bad['trials'][0]['profile']['model']='other'
            elif change=='session':bad['trials'][1]['session_id']=bad['trials'][0]['session_id']
            elif change=='hash':bad['trials'][0]['output']['sha256']='0'*64
            elif change=='trace':bad['trials'][0]['trace']=bad['trials'][0]['output']
            else:bad['trials'][0]['status']='PASS'
            with self.assertRaises(ValueError):self.report(bad)
        (self.job/rows[0]['trace']['path']).write_text('changed')
        with self.assertRaises(ValueError):self.report(obs)

    def test_changed_scope_and_host_route(self):
        p=self.register();obs={'packet_sha256':p['packet_sha256'],'trials':[]}
        self.spec['host']='other'
        with self.assertRaises(ValueError):self.report(obs)
        self.spec['host']='codex'
        self.s.store.apply('a','pause',expected_revision=self.s.store.read('a')['revision'])
        with self.assertRaises((ValueError,PermissionError)):self.report(obs)

    def test_manual_fallback_never_claims_native(self):
        self.spec['host']='other';p=self.register()
        slot=next(x for x in p['slots'] if x['arm']=='candidate')
        row=self.observed(slot,0,'MANUAL_LOADED')
        obs={'packet_sha256':p['packet_sha256'],'trials':[row]}
        r=self.report(obs)
        self.assertEqual(r['report']['rows'][0]['candidate']['status'],'PASS')
        self.assertEqual(r['native_trigger_claim'],'NOT_INDEPENDENTLY_VERIFIED')
        row['trigger']='SKILL_ACTIVE'
        self.assertEqual(self.report(obs)['report']['rows'][0]['candidate']['status'],'ERROR')

    def test_full_competitor_bundle_bound(self):
        bundle={'SKILL.md':'# Source fixture\n','scripts/a.py':'print(1)\n'}
        self.spec.update(source={'url':'https://example.org/pinned','license':'Fixture only','access':'FREE',
            'sha256':digest({k:digest_bytes(v.encode()) for k,v in sorted(bundle.items())})},bundle=bundle)
        self.spec['config']['baseline']={'kind':'free_competitor','name':'source fixture','version':'1'}
        p=self.preview();self.assertEqual(set(p['payload_sha256']['baseline']),set(bundle))
        self.register();self.spec['bundle']['scripts/a.py']='print(2)\n'
        with self.assertRaises(ValueError):self.preview()
        self.spec['bundle']={'SKILL.md':'a','../escape':'x'}
        self.spec['source']['sha256']=digest({k:digest_bytes(v.encode()) for k,v in self.spec['bundle'].items()})
        with self.assertRaises(ValueError):self.preview()

    def test_cli_and_gui_form(self):
        path=self.f.f.root/'spec.json';path.write_text(json.dumps(self.spec))
        args=['--workspace',str(self.f.f.root),'--license',str(self.license)]
        out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(args+['host-trial-plan','a',self.version,str(path)]),0)
        sha=json.loads(out.getvalue())['packet_sha256']
        with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(main(args+['host-trial-register','a',self.version,str(path),'--sha256',sha],confirm=lambda _:True),0)
        self.assertIn('spec',[x['name'] for x in schema('host-trial-register')['fields']])

    def test_reviewer_capability_checks_signed_and_evidence_bound(self):
        plan=self.s._read(self.job);checks=workflow.capability_checks(plan)
        self.assertIn('professional_scope',checks);self.assertGreater(len(checks),1)
        from snowrealm_factory.product_artifacts import _read_version
        manifest,_=_read_version(self.job,self.version);m=digest(manifest)
        rights={'protocol':'SRF-RIGHTS/1','manifest_sha256':m,'entries':[]}
        # Use the real rights inventory for this generated v2 product.
        from snowrealm_factory.delivery import _snapshot
        from snowrealm_factory.quality import inspect
        _,buyer,*_=_snapshot(self.s,'a',self.version,inspect(self.s,'a',self.version))
        rights['entries']=[{'path':k,'origin':'unknown','license':'Unknown','source':'Fixture','status':'UNRESOLVED','evidence_path':None} for k in buyer]
        req=review_request(self.s,'a',self.version,rights)['request']
        self.assertEqual(set(req['required_review_checks']),CHECKS|set(checks))
        self.job.joinpath('evidence').mkdir(exist_ok=True)
        key=Ed25519PrivateKey.generate();version_key=self.version+'@'+m
        evidence={}
        for i,name in enumerate(req['required_review_checks']):
            path=f'evidence/reviewer-{i}.txt';(self.job/path).write_text('Synthetic reviewer observation '+name)
            evidence[name]={'status':'PASS','evidence':_evidence(self.job,path,version_key)}
        p={'protocol':'SRF-REVIEW/1','request_sha256':digest(req),'reviewer':'Temporary QA key','independent':True,'checks':evidence}
        def sign(payload):return {'payload':payload,'signature':base64.b64encode(key.sign(licensing.canonical(payload))).decode()}
        def assess(payload):return _attestation(self.job,req,sign(payload),key.public_key())
        self.assertEqual(assess(p)['blockers'],[])
        missing=copy.deepcopy(p);missing['checks'].pop('professional_scope')
        with self.assertRaises(ValueError):assess(missing)
        duplicate=copy.deepcopy(p);duplicate['checks']['professional_scope']['evidence']=duplicate['checks']['functional_tests']['evidence']
        with self.assertRaises(ValueError):assess(duplicate)
        pending=copy.deepcopy(p);pending['checks']['professional_scope']['status']='NOT_RUN'
        self.assertIn('REVIEW_NOT_PASS:professional_scope',assess(pending)['blockers'])
        (self.job/evidence['professional_scope']['evidence']['path']).write_text('changed')
        with self.assertRaises(ValueError):assess(p)
