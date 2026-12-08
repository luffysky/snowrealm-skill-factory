import contextlib, io, json, tempfile, unittest
from pathlib import Path
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.navigation import inventory, next_action
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.core_cli import main

class NavigationTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.s=IntakeService(self.root);self.s.store.create('a')
    def test_inventory(self):
        self.s.store.create('b');(self.s.store.root/'bad').mkdir()
        r=inventory(self.s);self.assertEqual([x['job_id'] for x in r['jobs']],['a','b']);self.assertEqual(r['invalid_jobs'],['bad'])
    def test_new_and_cancelled(self):
        self.assertEqual(next_action(self.s,'a')['next'],'CHOOSE_MODE')
        self.s.store.apply('a','cancel',expected_revision=0,reason='stop');self.assertEqual(next_action(self.s,'a')['next'],'NO_ACTION')
    def draft(self, mode, idea):
        p=dict(protocol='SRF-PLANNING/1',mode=mode,idea=idea,goal='sell',language='en',allow_paid_api=False,github_opt_in=False,documents=[],production_authorized=False,status='REVIEW_REQUIRED')
        (self.s.store.directory('a')/'browser-draft.json').write_text(json.dumps(p))
    def test_draft_routes(self):
        self.draft('DISCOVER','');self.assertEqual(next_action(self.s,'a')['next'],'OPPORTUNITY_LAB')
        self.draft('CREATE','Idea');self.assertEqual(next_action(self.s,'a')['next'],'PROMOTE_DRAFT')
    def plan(self, kind='requirement'):
        (self.root/'a.md').write_text('Plan');self.s.import_documents('a',self.root,['a.md'])
        self.assertEqual(next_action(self.s,'a')['next'],'REVIEW_REQUIREMENTS')
        items=[dict(id='R001',kind=kind,text='Plan',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        tasks=[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO'),dict(id='S01-T001',title='Next',acceptance='Test',depends_on=['S00-T001'],status='TODO')]
        return self.s.review('a',items,tasks,expected_revision=0)
    def test_scope_conflict(self):
        self.plan('conflict');self.assertEqual(next_action(self.s,'a')['next'],'RESOLVE_SCOPE')
    def test_approval_and_dependency(self):
        d=self.plan();self.assertEqual(next_action(self.s,'a')['next'],'REQUEST_SCOPE_APPROVAL')
        approve(self.s,'a',expected_revision=1,expected_digest=scope_digest(d),confirm=lambda _:True)
        r=next_action(self.s,'a');self.assertEqual(r['next'],'REQUEST_START');self.assertFalse(r['production_authorized'])
        self.s.store._apply('a','start',expected_revision=0);r=next_action(self.s,'a');self.assertEqual(r['task_ids'],['S00-T001']);self.assertFalse(r['production_authorized'])
        self.s.store.apply('a','pause',expected_revision=1);self.assertEqual(next_action(self.s,'a')['next'],'REVIEW_RESUME')
    def test_cli(self):
        for args,key in [(['list'],'jobs'),(['next','a'],'next')]:
            out=io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(main(['--workspace',str(self.root),*args]),0)
            self.assertIn(key,json.loads(out.getvalue()))
