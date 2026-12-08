import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve, revoke, scope_digest, scope_approved
from snowrealm_factory.operations import execute

class PlanningGateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name); self.s=IntakeService(self.root); self.s.store.create('a')
        self.file=self.root/'idea.md'; self.file.write_text('No paid API')
        self.s.import_documents('a',self.root,['idea.md'])
        self.items=[dict(id='R001',kind='constraint',text='No paid API',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        self.tasks=[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')]
        self.data=self.s.review('a',self.items,self.tasks,expected_revision=0)
    def approve(self, confirm=lambda _:True):
        return approve(self.s,'a',expected_revision=1,expected_digest=scope_digest(self.data),confirm=confirm)
    def test_confirm(self):
        d=self.approve(); self.assertTrue(scope_approved(d)); self.assertFalse(d['production_authorized'])
    def test_decline(self):
        with self.assertRaises(PermissionError): self.approve(lambda _:False)
    def test_conflict(self):
        self.items[0]['kind']='conflict'; d=self.s.review('a',self.items,self.tasks,expected_revision=1)
        with self.assertRaises(ValueError): approve(self.s,'a',expected_revision=2,expected_digest=scope_digest(d),confirm=lambda _:True)
    def test_change_during_confirmation(self):
        def confirm(_):
            self.file.write_text('Changed'); self.s.import_documents('a',self.root,['idea.md'],expected_revision=1); return True
        with self.assertRaises(ValueError): self.approve(confirm)
    def test_reimport_revokes(self):
        self.approve(); self.file.write_text('Changed')
        self.assertFalse(scope_approved(self.s.import_documents('a',self.root,['idea.md'],expected_revision=2)))
    def test_revoke(self):
        self.approve(); self.assertFalse(scope_approved(revoke(self.s,'a',expected_revision=2)))
    def test_digest_tamper(self):
        d=self.approve(); d['tasks'][0]['title']='other'; self.assertFalse(scope_approved(d))
    def test_operations(self):
        self.approve(); r=execute(self.s,dict(version=1,operation='planning.status',job_id='a'))
        self.assertTrue(r['result']['scope_approved']); self.assertFalse(r['result']['production_authorized'])
        with self.assertRaises(PermissionError): execute(self.s,dict(version=1,operation='planning.approve',job_id='a'))
    def test_invalid_envelope(self):
        with self.assertRaises(ValueError): execute(self.s,dict(version=True,operation='job.status',job_id='a'))
