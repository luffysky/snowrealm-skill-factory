import tempfile, unittest, json, contextlib, io
from pathlib import Path
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.tasks import evidence
from snowrealm_factory.core_cli import main

class ChangeImpactTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        self.s=IntakeService(self.root); self.s.store.create('a'); self.job=self.s.store.directory('a')
        (self.root/'a.md').write_text('First\nSecond\n'); (self.root/'b.md').write_text('Other\n')
        self.s.import_documents('a',self.root,['a.md','b.md'])
        items=[dict(id='R001',kind='requirement',text='First',sources=[dict(source_id='D001',start_line=1,end_line=1)]),dict(id='R002',kind='requirement',text='Other',sources=[dict(source_id='D002',start_line=1,end_line=1)])]
        tasks=[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')]
        d=self.s.review('a',items,tasks,expected_revision=0)
        approve(self.s,'a',expected_revision=1,expected_digest=scope_digest(d),confirm=lambda _:True)
    def preview(self,paths=None): return self.s.preview_change('a',self.root,paths or ['a.md','b.md'],expected_revision=2)
    def test_no_change(self): self.assertFalse(self.preview()['approval_revoked_on_apply'])
    def test_changed(self):
        (self.root/'a.md').write_text('First\nChanged\n'); r=self.preview()
        self.assertEqual(r['candidate_requirement_ids'],['R001']); self.assertEqual(r['documents'][0]['hunks'][0]['old_start'],2)
        self.assertTrue(r['all_requirements_need_review']); self.assertIsNotNone(self.s._read(self.job)['approval'])
    def test_added_removed(self):
        (self.root/'c.md').write_text('New'); r=self.preview(['a.md','c.md']); self.assertEqual([x['kind'] for x in r['documents']],['removed','added'])
    def test_apply_history(self):
        (self.root/'a.md').write_text('Changed'); d=self.s.import_documents('a',self.root,['a.md','b.md'],expected_revision=2)
        self.assertIsNone(d['approval']); self.assertIsNone(d['review']); self.assertEqual(len(d['tasks']),1)
        old=json.loads(next((self.job/'planning-history').glob('*.json')).read_text());self.assertIsNone(old['approval']);self.assertEqual(old['review']['items'][0]['id'],'R001')
    def test_pass_reopened(self):
        d=self.s._read(self.job);(self.job/'result.txt').write_text('PASS');d['tasks'][0].update(status='PASS',evidence=evidence(self.job,'result.txt','v1'));self.s._save(self.job,d)
        (self.root/'a.md').write_text('Changed');new=self.s.import_documents('a',self.root,['a.md','b.md'],expected_revision=2)
        self.assertEqual(new['tasks'][0]['status'],'REVIEW');self.assertNotIn('evidence',new['tasks'][0]);self.assertEqual(self.s.status('a')['progress']['done'],0)
    def test_stale(self):
        with self.assertRaises(ValueError): self.s.preview_change('a',self.root,['a.md'],expected_revision=1)
    def test_cli(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out): code=main(['--workspace',str(self.root),'preview-change','a',str(self.root),'a.md','b.md','--revision','2'])
        self.assertEqual(code,0);self.assertFalse(json.loads(out.getvalue())['approval_revoked_on_apply'])
    def test_preview_digest_binds_apply(self):
        (self.root/'a.md').write_text('Changed')
        r=self.preview()
        (self.root/'a.md').write_text('Changed again')
        with self.assertRaises(ValueError):
            self.s.import_documents('a',self.root,['a.md','b.md'],expected_revision=2,expected_intake_sha256=r['intake_sha256'])
        self.assertIsNotNone(self.s._read(self.job)['approval'])
    def test_preview_digest_allows_unchanged_apply(self):
        (self.root/'a.md').write_text('Changed');r=self.preview()
        d=self.s.import_documents('a',self.root,['a.md','b.md'],expected_revision=2,expected_intake_sha256=r['intake_sha256'])
        self.assertIsNone(d['approval'])
