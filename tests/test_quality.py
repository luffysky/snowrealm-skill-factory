import contextlib, io, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.intake_service import IntakeService, digest
from snowrealm_factory.planning_gate import approve, scope_digest, scope_approved
from snowrealm_factory.production_gate import begin
from snowrealm_factory.product_artifacts import prepare_artifacts
from snowrealm_factory.quality import inspect, record
from snowrealm_factory.core_cli import main

class QualityTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.s=IntakeService(self.root);self.s.store.create('a');self.job=self.s.store.directory('a')
        (self.root/'idea.md').write_text('Summarize records')
        self.s.import_documents('a',self.root,['idea.md'])
        items=[dict(id='R001',kind='requirement',text='Summarize',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        tasks=[dict(id='S04-T001',title='Build',acceptance='Review',depends_on=[],status='TODO'),dict(id='S05-T001',title='Test',acceptance='Review output',depends_on=['S04-T001'],status='TODO')]
        self.scope=scope_digest(self.s.review('a',items,tasks,expected_revision=0))
        approve(self.s,'a',expected_revision=1,expected_digest=self.scope,confirm=lambda _:True)
        p=patch('snowrealm_factory.licensing.require');p.start();self.addCleanup(p.stop)
        begin(self.s,'a',action='start',expected_revision=0,expected_scope=self.scope,authorize=lambda *_:True)
        self.p=dict(version='0.1.0',files=[dict(path='SKILL.md',content='---\nname: record-helper\ndescription: Summarize records\n---\n# Instructions',requirement_ids=['R001']),dict(path='README.md',content='Open the skill.',requirement_ids=[]),dict(path='scripts/helper.py',content='raise RuntimeError("never executed")',requirement_ids=['R001'])])
        self.manifest=self.write()
        (self.job/'evidence').mkdir();self.e=self.job/'evidence/result.txt';self.e.write_text('Observed fixture result')
    def write(self):
        r=prepare_artifacts(self.s,'a',self.p,expected_scope=self.scope,expected_revision=1)
        prepare_artifacts(self.s,'a',self.p,expected_scope=self.scope,expected_revision=1,apply=True,expected_sha256=r['proposal_sha256'])
        return digest(r['manifest'])
    def rec(self,task='S04-T001',**kw):
        return record(self.s,'a',task,self.p['version'],**(dict(expected_revision=self.s._read(self.job)['revision'],expected_scope=self.scope,expected_manifest=self.manifest,status='PASS',reason='Reviewed fixture',evidence_path='evidence/result.txt',confirm=lambda _:True)|kw))
    def test_static(self):
        r=inspect(self.s,'a','0.1.0');self.assertEqual(r['static_status'],'PASS');self.assertEqual(r['functional_tests'],'NOT_RUN');self.assertFalse(r['release_authorized'])
    def test_syntax_failure(self):
        self.p['version']='0.2.0';self.p['files'][2]['content']='def bad(';self.write();self.assertEqual(inspect(self.s,'a','0.2.0')['static_status'],'FAIL')
    def test_legacy_scaffold_placeholder_blocks_release_readiness(self):
        from snowrealm_factory.delivery import preview
        self.p['version']='0.2.0';self.p['files'][1]['content']='TODO_FACTORY: implement product documentation'
        self.write()
        result=inspect(self.s,'a','0.2.0')
        self.assertEqual(result['static_status'],'FAIL')
        self.assertIn({'check':'placeholder:README.md','status':'FAIL'},result['checks'])
        self.assertIn('STATIC_CHECK_FAILED',preview(self.s,'a','0.2.0')['blockers'])
        self.assertFalse(result['release_authorized'])
    def test_manual_pass_scope_stable(self):
        r=self.rec();self.assertEqual(r['progress']['done'],1);d=self.s._read(self.job);self.assertTrue(scope_approved(d));self.assertEqual(scope_digest(d),self.scope);self.assertEqual(r['review_type'],'MANUAL');self.assertFalse(r['release_authorized'])
    def test_dependency(self): self.assertRaises(ValueError,self.rec,'S05-T001')
    def test_decline(self):
        self.assertRaises(PermissionError,self.rec,confirm=lambda _:False);self.assertEqual(self.s._read(self.job)['tasks'][0]['status'],'TODO')
    def test_changed_evidence(self):
        def confirm(_): self.e.write_text('changed');return True
        self.assertRaises(ValueError,self.rec,confirm=confirm)
    def test_stale_and_paused(self):
        self.assertRaises(PermissionError,self.rec,expected_revision=1);self.s.store.apply('a','pause',expected_revision=1);self.assertRaises(PermissionError,self.rec)
    def test_reopen_dependents(self):
        self.rec();self.rec('S05-T001');self.rec(status='FAILED',evidence_path=None);self.assertEqual([t['status'] for t in self.s._read(self.job)['tasks']],['FAILED','REVIEW'])
    def test_version_change(self):
        self.rec();self.rec('S05-T001');self.p['version']='0.2.0';self.manifest=self.write();self.rec();self.assertEqual(self.s._read(self.job)['tasks'][1]['status'],'REVIEW')
    def test_evidence_symlink(self):
        self.e.unlink();self.e.symlink_to(self.root/'idea.md');self.assertRaises(ValueError,self.rec)
    def test_legacy_approval(self):
        d=self.s._read(self.job);d['approval']['scope_sha256']=digest({k:d[k] for k in ('intake','review','tasks')});self.assertFalse(scope_approved(d))
    def test_cli(self):
        out=io.StringIO();args=['--workspace',str(self.root)]
        with contextlib.redirect_stdout(out):self.assertEqual(main(args+['quality-check','a','0.1.0']),0)
        self.assertEqual(json.loads(out.getvalue())['static_status'],'PASS');out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(args+['task-record','a','S04-T001','0.1.0','--revision','2','--scope',self.scope,'--manifest',self.manifest,'--status','PASS','--reason','Observed fixture','--evidence','evidence/result.txt'],confirm=lambda _:True),0)
        self.assertEqual(json.loads(out.getvalue())['status'],'PASS')
    def test_existing_evidence_changed(self):
        self.rec();self.rec('S05-T001');self.e.write_text('new evidence')
        self.rec(status='REVIEW',evidence_path=None)
        self.assertEqual([t['status'] for t in self.s._read(self.job)['tasks']],['REVIEW','REVIEW'])
    def test_failed_static_cli(self):
        self.p['version']='0.2.0';self.p['files'][2]['content']='def bad(';self.write()
        out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.root),'quality-check','a','0.2.0']),1)
        self.assertEqual(json.loads(out.getvalue())['static_status'],'FAIL')
