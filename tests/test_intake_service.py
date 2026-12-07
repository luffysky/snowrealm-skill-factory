import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.intake_service import IntakeService

class IntakeServiceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name); self.s=IntakeService(self.root)
        self.s.store.create('a'); self.s.store.create('b')
        self.source=self.root/'idea.md'; self.source.write_text('No paid API',encoding='utf-8')
        self.items=[dict(id='R001',kind='constraint',text='No paid API',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        self.tasks=[dict(id='S00-T001',title='Plan',acceptance='Review scope',depends_on=[],status='TODO')]
    def intake(self): return self.s.import_documents('a',self.root,['idea.md'])
    def test_review_and_status(self):
        self.intake(); self.s.review('a',self.items,self.tasks,expected_revision=0)
        s=self.s.status('a'); self.assertTrue(s['review_ready']); self.assertFalse(s['production_authorized']); self.assertEqual(s['progress']['total'],1)
    def test_changed_source_invalidates_review(self):
        self.intake(); self.s.review('a',self.items,self.tasks,expected_revision=0)
        self.source.write_text('Changed',encoding='utf-8')
        self.s.import_documents('a',self.root,['idea.md'],expected_revision=1)
        self.assertFalse(self.s.status('a')['review_ready'])
    def test_same_source_preserves_review(self):
        self.intake(); self.s.review('a',self.items,self.tasks,expected_revision=0)
        self.s.import_documents('a',self.root,['idea.md'],expected_revision=1)
        self.assertTrue(self.s.status('a')['review_ready'])
    def test_stale(self):
        self.intake()
        with self.assertRaises(ValueError): self.s.review('a',self.items,self.tasks,expected_revision=2)
    def test_job_isolation(self):
        self.intake()
        with self.assertRaises(FileNotFoundError): self.s.status('b')
    def test_no_pass_import(self):
        self.intake(); self.tasks[0].update(status='N/A',reason='skip')
        with self.assertRaises(ValueError): self.s.review('a',self.items,self.tasks,expected_revision=0)
    def test_lock(self):
        self.intake()
        with self.s.store.locked(self.s.store.directory('a')):
            with self.assertRaises(ValueError): self.s.review('a',self.items,self.tasks,expected_revision=0)
