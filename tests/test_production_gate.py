import tempfile, unittest, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve, scope_digest, revoke
from snowrealm_factory.production_gate import begin

class ProductionGateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name); self.s=IntakeService(self.root); self.s.store.create('a')
        (self.root/'idea.md').write_text('No paid API')
        self.s.import_documents('a',self.root,['idea.md'])
        self.items=[dict(id='R001',kind='constraint',text='No paid API',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        self.tasks=[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')]
        self.data=self.s.review('a',self.items,self.tasks,expected_revision=0)
        self.scope=scope_digest(self.data)
    def confirm(self):
        approve(self.s,'a',expected_revision=1,expected_digest=self.scope,confirm=lambda _:True)
    def begin(self,**kw):
        args=dict(action='start',expected_revision=0,expected_scope=self.scope,authorize=lambda *a:True)
        return begin(self.s,'a',**(args|kw))
    def test_community_can_start_approved_scope(self):
        self.confirm()
        self.assertEqual(self.begin()['status'],'RUNNING')
    @patch('snowrealm_factory.production_gate.licensing.require')
    def test_unapproved(self, mock):
        with self.assertRaises(PermissionError): self.begin()
    @patch('snowrealm_factory.production_gate.licensing.require')
    def test_authorized(self, mock):
        self.confirm(); self.assertEqual(self.begin()['status'],'RUNNING'); mock.assert_called_once()
    @patch('snowrealm_factory.production_gate.licensing.require')
    def test_revoked(self, mock):
        self.confirm(); revoke(self.s,'a',expected_revision=2)
        with self.assertRaises(PermissionError): self.begin()
    @patch('snowrealm_factory.production_gate.licensing.require')
    def test_wrong_scope(self,mock):
        self.confirm()
        with self.assertRaises(PermissionError): self.begin(expected_scope='0'*64)
    @patch('snowrealm_factory.production_gate.licensing.require')
    def test_denied_operation(self,mock):
        self.confirm()
        with self.assertRaises(PermissionError): self.begin(authorize=lambda *a:False)
        mock.assert_not_called()
    @patch('snowrealm_factory.production_gate.licensing.require')
    def test_stale(self,mock):
        self.confirm()
        with self.assertRaises(ValueError): self.begin(expected_revision=9)
    @patch('snowrealm_factory.production_gate.licensing.require')
    def test_resume_after_revocation(self,mock):
        self.confirm(); self.begin(); self.s.store.apply('a','pause',expected_revision=1)
        revoke(self.s,'a',expected_revision=2)
        with self.assertRaises(PermissionError): self.begin(action='resume',expected_revision=2)
