import contextlib, io, json, unittest
from unittest.mock import patch
import test_product_blueprint
from snowrealm_factory.acceptance import plan_cases, evaluate
from snowrealm_factory.planning_gate import approve
from snowrealm_factory.production_gate import begin
from snowrealm_factory.product_blueprint import prepare
from snowrealm_factory.product_artifacts import prepare_artifacts
from snowrealm_factory.quality import record
from snowrealm_factory.benchmark import summary
from snowrealm_factory.delivery import preview
from snowrealm_factory.intake_service import digest
from snowrealm_factory.core_cli import main


class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        f=test_product_blueprint.BlueprintTests('test_phases');f.setUp();self.addCleanup(f.doCleanups)
        self.s=f.s;self.root=f.root;self.job=self.s.store.directory('a')
        p=patch('snowrealm_factory.licensing.require');p.start();self.addCleanup(p.stop)
        if self._testMethodName=='test_extra_case_in_report':
            f.p['features'][0]['examples']=[dict(id='bad',kind='error',input='invalid invoice',expected_output='reject')]
        draft=f.preview();prepare(self.s,'a',f.p,expected_revision=0,apply=True,expected_sha256=draft['proposal_sha256'])
        self.scope=draft['scope_sha256'];approve(self.s,'a',expected_revision=1,expected_digest=self.scope,confirm=lambda _:True)
        begin(self.s,'a',action='start',expected_revision=0,expected_scope=self.scope,authorize=lambda *_:True)
        self.e=self.job/'evidence';self.e.mkdir(exist_ok=True)
        self.version='0.1.0'
        self.product=dict(version=self.version,files=[dict(path='SKILL.md',content='---\nname: invoice-helper\ndescription: Export invoices\n---\n# Instructions',requirement_ids=['R001','R002']),dict(path='README.md',content='Open the skill.',requirement_ids=[])])
    def build(self,version=None):
        if version:self.product['version']=self.version=version
        p=prepare_artifacts(self.s,'a',self.product,expected_scope=self.scope,expected_revision=1)
        prepare_artifacts(self.s,'a',self.product,expected_scope=self.scope,expected_revision=1,apply=True,expected_sha256=p['proposal_sha256'])
        return digest(p['manifest'])
    def rec(self,task='S00-T001',version='scope',manifest=None,**kwargs):
        (self.e/'setup.txt').write_text('Synthetic scope evidence')
        return record(self.s,'a',task,version,**(dict(expected_revision=self.s._read(self.job)['revision'],expected_scope=self.scope,expected_manifest=manifest or self.scope,status='PASS',reason='Reviewed test fixture',evidence_path='evidence/setup.txt',confirm=lambda _:True)|kwargs))
    def observations(self):
        s=plan_cases(self.s,'a',self.version)
        return dict(suite_sha256=s['suite_sha256'],results=[])
    def report(self,o):return evaluate(self.s,'a',self.version,o)
    def test_preartifact_record(self):
        self.assertFalse((self.job/'source').exists());self.rec();self.rec('S01-T001')
        self.assertEqual(self.s._read(self.job)['tasks'][0]['evidence']['version'],'scope@'+self.scope)
        m=self.build();self.assertEqual(summary(self.s,'a',self.version)['current_evidence_progress']['done'],2)
        self.assertNotIn('STALE_EVIDENCE:S00-T001',preview(self.s,'a',self.version)['blockers'])
        self.build('0.2.0');self.assertEqual(summary(self.s,'a',self.version)['current_evidence_progress']['done'],2)
        self.rec('S02-T001',self.version,plan_cases(self.s,'a',self.version)['manifest_sha256']);self.assertEqual(summary(self.s,'a',self.version)['current_evidence_progress']['done'],3)
    def test_scope_only_early_and_bound(self):
        self.assertRaises(ValueError,self.rec,'S04-T001');self.assertRaises(ValueError,self.rec,manifest='wrong')
        self.assertRaises(PermissionError,self.rec,confirm=lambda _:False)
        self.assertRaises(ValueError,self.rec,'S01-T001')
    def test_changed_scope_evidence_reopens(self):
        self.rec();self.rec('S01-T001');self.build();(self.e/'setup.txt').write_text('changed')
        self.assertEqual(summary(self.s,'a',self.version)['stale_tasks'],['S00-T001','S01-T001'])
        self.assertIn('STALE_EVIDENCE:S00-T001',preview(self.s,'a',self.version)['blockers'])
    def test_case_plan_from_approved_blueprint(self):
        self.build();r=plan_cases(self.s,'a',self.version)
        self.assertEqual([(c['id'],c['task_id']) for c in r['cases']],[('R001','S05-T001'),('R002','S05-T002')])
        self.assertEqual(r['cases'][0]['expected_output'],'one CSV row');self.assertEqual(r['execution'],'NOT_RUN');self.assertFalse(r['release_authorized'])
    def test_exact_outputs_and_missing_cases(self):
        self.build();o=self.observations();self.assertEqual(self.report(o)['counts']['NOT_RUN'],2)
        (self.e/'one.txt').write_text('one CSV row');o['results'].append(dict(id='R001',status='COMPLETED',output='evidence/one.txt'))
        self.assertEqual(self.report(o)['status'],'INCOMPLETE')
        (self.e/'two.txt').write_text('correct sum');o['results'].append(dict(id='R002',status='COMPLETED',output='evidence/two.txt'))
        r=self.report(o);self.assertEqual(r['status'],'MATCH');self.assertEqual(r['counts']['PASS'],2);self.assertFalse(r['ledger_updated']);self.assertEqual(r['observations'],'EXTERNAL_UNVERIFIED')
        (self.e/'two.txt').write_text('incorrect');self.assertEqual(self.report(o)['status'],'FAIL')
        o['results'][1]['status']='ERROR';self.assertEqual(self.report(o)['counts']['ERROR'],1)
        self.assertTrue(all(t['status']=='TODO' for t in self.s._read(self.job)['tasks']))
    def test_invalid_observations(self):
        self.build();o=self.observations();self.assertRaises(ValueError,self.report,o|{'suite_sha256':'wrong'})
        (self.e/'one.txt').write_text('one CSV row');row=dict(id='R001',status='COMPLETED',output='evidence/one.txt')
        for rows in ([row,row],[row,row|{'id':'R002'}],[row|{'output':'../outside'}],[row|{'status':'PASS'}],[row|{'id':'R999'}]):
            self.assertRaises(ValueError,self.report,o|{'results':rows})
        self.build('0.2.0');self.assertRaises(ValueError,self.report,o)
    def test_scope_not_valid_for_build_evidence(self):
        self.rec();self.build();plan=self.s._read(self.job)
        for t in plan['tasks'][:5]:t['status']='PASS';t['evidence']=plan['tasks'][0]['evidence'];t['reason']='fixture'
        self.s._save(self.job,plan)
        self.assertIn('S04-T001',summary(self.s,'a',self.version)['stale_tasks'])
    def test_cli(self):
        self.build();out=io.StringIO();args=['--workspace',str(self.root)]
        with contextlib.redirect_stdout(out):self.assertEqual(main(args+['acceptance-plan','a',self.version]),0)
        suite=json.loads(out.getvalue());f=self.root/'observations.json';f.write_text(json.dumps(dict(suite_sha256=suite['suite_sha256'],results=[])))
        with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(main(args+['acceptance-report','a',self.version,str(f)]),0)
    def test_extra_case_is_scope_bound(self):
        from snowrealm_factory.product_blueprint import feature_cases
        feature=dict(requirement_id='R001',test_input='normal',expected_output='ok',examples=[dict(id='bad',kind='error',input='bad',expected_output='reject')])
        self.assertEqual([c['id'] for c in feature_cases(feature)],['R001','R001-bad'])
        d=self.s._read(self.job);d['review']['product_blueprint']['features'][0]['examples']=feature['examples'];self.s._save(self.job,d)
        self.assertRaises(PermissionError,self.build)
    def test_extra_case_in_report(self):
        self.build();suite=plan_cases(self.s,'a',self.version)
        self.assertEqual([c['id'] for c in suite['cases']],['R001','R001-bad','R002'])
        self.assertEqual(suite['cases'][1]['kind'],'error')
        o=self.observations();(self.e/'bad.txt').write_text('reject')
        o['results']=[dict(id='R001-bad',status='COMPLETED',output='evidence/bad.txt')]
        r=self.report(o);self.assertEqual(r['counts']['PASS'],1);self.assertEqual(r['counts']['NOT_RUN'],2)
        self.assertEqual(r['results'][1]['task_id'],'S05-T001')
