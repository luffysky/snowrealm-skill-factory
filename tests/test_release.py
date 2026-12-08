import base64, contextlib, hashlib, io, json, unittest, zipfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
import test_delivery
from snowrealm_factory import licensing
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.quality import _evidence
from snowrealm_factory.release import CHECKS, review_request, preview, release
from snowrealm_factory.quality_score import benchmark_plan
from snowrealm_factory.acceptance import plan_cases
from unittest.mock import patch
from snowrealm_factory.core_cli import main

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        fixture=test_delivery.DeliveryTests('test_gate');fixture.setUp();self.addCleanup(fixture.doCleanups)
        self.f=fixture.f;self.s=self.f.s;self.job=self.f.job;self.root=self.f.root
        plan=self.s._read(self.job)
        plan['tasks']=[dict(id=f'S{i:02}-T001',title=f'Phase {i}',acceptance='Synthetic fixture',depends_on=[f'S{i-1:02}-T001'] if i else [],status='TODO') for i in range(10)]
        plan['review']['product_blueprint']={'features':[dict(requirement_id='R001',deliverable='Summary',test_input='Sample',expected_output='Summary result')]}
        plan['approval']=None;plan['revision']+=1;self.s._save(self.job,plan)
        self.f.scope=scope_digest(plan)
        approve(self.s,'a',expected_revision=plan['revision'],expected_digest=self.f.scope,confirm=lambda _:True)
        self.f.p['version']='0.3.0';self.f.manifest=self.f.write()
        for i in range(9):self.f.rec(f'S{i:02}-T001')
        self.version='0.3.0'
        self.rights=dict(protocol='SRF-RIGHTS/1',manifest_sha256=self.f.manifest,entries=[dict(path=f['path'],origin='original',license='Fixture only',source='Synthetic',status='CLEARED',evidence_path='evidence/result.txt') for f in self.f.p['files'] if not f['path'].startswith('tests/')])
        self.private=Ed25519PrivateKey.generate();key=self.private.public_key();self.key_path=self.root/'reviewer.pem'
        self.key_path.write_bytes(key.public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.fingerprint=hashlib.sha256(key.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
        config=dict(profile=dict(model='fixture',toolset='none',settings='fixed'),baseline=dict(kind='no_skill',name='fixture',version='1'),repetitions=2)
        suite=plan_cases(self.s,'a',self.version);p=benchmark_plan(self.s,'a',self.version,config)
        def output(name,text):
            (self.job/'evidence'/name).write_text(text)
            return dict(status='COMPLETED',output='evidence/'+name)
        functional=dict(suite_sha256=suite['suite_sha256'],results=[dict(id='R001',**output('functional.txt','Summary result'))])
        trials=[dict(case_id='R001',repetition=n,baseline=output(f'baseline-{n}.txt','Other result'),candidate=output(f'candidate-{n}.txt','Summary result')) for n in (1,2)]
        self.quality=dict(config=config,functional=functional,benchmark=dict(plan_sha256=p['plan_sha256'],trials=trials))
        self.att=self.attest()
    def request(self):return review_request(self.s,'a',self.version,self.rights,quality=self.quality)
    def sign(self,p):return dict(payload=p,signature=base64.b64encode(self.private.sign(licensing.canonical(p))).decode())
    def attest(self):
        req=self.request();e=_evidence(self.job,'evidence/result.txt',self.version+'@'+self.f.manifest)
        return self.sign(dict(protocol='SRF-REVIEW/1',request_sha256=req['request_sha256'],reviewer='Synthetic reviewer',independent=True,checks={k:dict(status='PASS',evidence=e) for k in CHECKS}))
    def args(self):return self.s,'a',self.version,self.rights,self.att,self.key_path,self.fingerprint
    def pre(self):return preview(*self.args(),quality=self.quality)
    def deliver(self,name='test-RELEASE.zip',**kw):
        opts=dict(expected_sha256=self.pre()['preview_sha256'],confirm=lambda _:True,quality=self.quality)|kw
        return release(*self.args(),self.root/name,**opts)
    def test_release(self):
        self.assertEqual(self.pre()['blockers'],[]);self.assertFalse(self.pre()['release_authorized'])
        r=self.deliver();self.assertTrue(r['release_authorized']);self.assertFalse(r['published'])
        with zipfile.ZipFile(self.root/'test-RELEASE.zip') as z:
            self.assertNotIn('tests/test_sample.py',z.namelist());m=json.loads(z.read('manifest.json'));self.assertEqual(m['status'],'OWNER_APPROVED_LOCAL_RELEASE');self.assertNotIn('reviewer',m)
        self.assertEqual(r['archive_sha256'],self.deliver('second-RELEASE.zip')['archive_sha256'])
    def test_unresolved_rights(self):
        self.rights['entries'][0].update(status='UNRESOLVED',origin='unknown');self.att=self.attest();self.assertTrue(self.pre()['blockers']);self.assertRaises(PermissionError,self.deliver)
    def test_missing_notice(self):
        self.rights['entries'][0]['origin']='third_party';self.att=self.attest();self.assertTrue(any(x.startswith('THIRD_PARTY_NOTICE_REQUIRED') for x in self.pre()['blockers']))
    def test_missing_file_coverage(self):self.rights['entries'].pop();self.assertRaises(ValueError,self.request)
    def test_tampered_signature(self):self.att['payload']['reviewer']='Changed';self.assertRaises(PermissionError,self.pre)
    def test_wrong_fingerprint(self):self.fingerprint='0'*64;self.assertRaises(PermissionError,self.pre)
    def test_missing_independence(self):
        self.att['payload']['independent']=False;self.att=self.sign(self.att['payload']);self.assertRaises(ValueError,self.pre)
    def test_not_run(self):
        self.att['payload']['checks']['functional_tests']['status']='NOT_RUN';self.att=self.sign(self.att['payload']);self.assertIn('REVIEW_NOT_PASS:functional_tests',self.pre()['blockers']);self.assertRaises(PermissionError,self.deliver)
    def test_stale_evidence(self):self.f.e.write_text('changed');self.assertRaises(ValueError,self.pre)
    def test_decline(self):self.assertRaises(PermissionError,self.deliver,confirm=lambda _:False);self.assertFalse((self.root/'test-RELEASE.zip').exists())
    def test_changed_state(self):
        def consent(_):self.s.store.apply('a','pause',expected_revision=1);return True
        self.assertRaises(ValueError,self.deliver,confirm=consent)
    def test_overwrite(self):self.deliver();self.assertRaises(FileExistsError,self.deliver)
    def test_cli(self):
        rights=self.root/'rights.json';rights.write_text(json.dumps(self.rights));att=self.root/'att.json';att.write_text(json.dumps(self.att));out=io.StringIO()
        quality=self.root/'quality.json';quality.write_text(json.dumps(self.quality))
        args=['--workspace',str(self.root)]
        with contextlib.redirect_stdout(out):self.assertEqual(main(args+['review-request','a',self.version,str(rights),'--quality',str(quality)]),0)
        self.assertEqual(json.loads(out.getvalue())['request_sha256'],self.request()['request_sha256']);out=io.StringIO()
        rest=['a',self.version,str(rights),str(att),'--reviewer-key',str(self.key_path),'--fingerprint',self.fingerprint,'--quality',str(quality)]
        with contextlib.redirect_stdout(out):self.assertEqual(main(args+['release-preview']+rest),0)
        sha=json.loads(out.getvalue())['preview_sha256']
        with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(main(args+['release-package']+rest+[str(self.root/'cli-RELEASE.zip'),'--sha256',sha],confirm=lambda _:True),0)

    def test_catalog_receipt_and_cli(self):
        r=self.deliver();self.assertEqual(r['catalog_status'],'RECORDED')
        self.assertEqual(r['catalog_receipt']['archive_sha256'],r['archive_sha256'])
        args=['--workspace',str(self.root)]
        def call(*cmd):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):self.assertEqual(main(args+list(cmd)),0)
            return json.loads(out.getvalue())
        self.assertEqual(len(call('catalog-list','--job','a')['releases']),1)
        row=call('feedback-add','a',self.version,'bug','Synthetic issue')
        call('feedback-transition',row['id'],'TRIAGED','--revision','0','--note','Reviewed')
        brief=call('repair-brief','a',self.version)
        self.assertEqual(len(brief['feedback']),1);self.assertFalse(brief['production_authorized'])

    def test_missing_quality_cannot_release(self):
        self.quality=None;self.att=self.attest()
        self.assertIn('QUALITY_EVIDENCE_REQUIRED',self.pre()['blockers'])
        self.assertRaises(PermissionError,self.deliver)
        self.assertFalse((self.root/'test-RELEASE.zip').exists())
    def test_missing_trials_cannot_release(self):
        self.quality['benchmark']['trials'].pop();self.att=self.attest()
        self.assertIn('QUALITY:PAIRED_INCOMPLETE',self.pre()['blockers']);self.assertRaises(PermissionError,self.deliver)
    def test_failed_functional_cannot_release(self):
        (self.job/'evidence/functional.txt').write_text('wrong');self.att=self.attest()
        self.assertIn('QUALITY:FUNCTIONAL_NOT_MATCHED',self.pre()['blockers']);self.assertRaises(PermissionError,self.deliver)
    def test_output_change_invalidates_review(self):
        (self.job/'evidence/candidate-1.txt').write_text('changed');self.assertRaises(ValueError,self.pre)
    def test_output_changed_during_confirmation(self):
        def consent(_):
            (self.job/'evidence/candidate-1.txt').write_text('changed');return True
        self.assertRaises(ValueError,self.deliver,confirm=consent)
        self.assertFalse((self.root/'test-RELEASE.zip').exists())
    def test_package_only_entitlement(self):
        def require(feature,*args):
            if feature!='package':raise PermissionError('package only')
        with patch('snowrealm_factory.licensing.require',side_effect=require):
            self.assertEqual(self.pre()['blockers'],[]);self.assertTrue(self.deliver()['release_authorized'])
    def test_quality_report_not_accepted_as_input(self):
        self.quality={'status':'READY_FOR_INDEPENDENT_REVIEW','recorded_score_percent':100};self.assertRaises(ValueError,self.request)
    def test_baseline_error_blocks(self):
        self.quality['benchmark']['trials'][0]['baseline']['status']='ERROR';self.att=self.attest()
        self.assertIn('QUALITY:BASELINE_EXECUTION_ERROR',self.pre()['blockers']);self.assertRaises(PermissionError,self.deliver)
    def test_cross_assessment_duplicate_output(self):
        self.quality['functional']['results'][0]['output']='evidence/candidate-1.txt';self.assertRaises(ValueError,self.request)
