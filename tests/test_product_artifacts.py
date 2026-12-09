import tempfile, unittest, json, io, contextlib
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.production_gate import begin
from snowrealm_factory.product_artifacts import prepare_artifacts, verify_artifacts
from snowrealm_factory.core_cli import main

class ProductArtifactTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        self.s=IntakeService(self.root); self.s.store.create('a'); (self.root/'idea.md').write_text('Summarize records')
        self.s.import_documents('a',self.root,['idea.md'])
        d=self.s.review('a',[dict(id='R001',kind='requirement',text='Summarize',sources=[dict(source_id='D001',start_line=1,end_line=1)])],[dict(id='S04-T001',title='Build',acceptance='Review',depends_on=[],status='TODO')],expected_revision=0)
        self.scope=scope_digest(d)
        approve(self.s,'a',expected_revision=1,expected_digest=self.scope,confirm=lambda _:True)
        with patch('snowrealm_factory.licensing.require'):
            begin(self.s,'a',action='start',expected_revision=0,expected_scope=self.scope,authorize=lambda *_:True)
        self.p=dict(version='0.1.0',files=[dict(path='SKILL.md',content='---\nname: record-helper\ndescription: Summarize records\n---\n# Instructions\nSummarize records.',requirement_ids=['R001']),dict(path='README.md',content='Open the skill.',requirement_ids=[]),dict(path='scripts/helper.py',content='raise RuntimeError("not executed")',requirement_ids=['R001'])])
    def preview(self): return prepare_artifacts(self.s,'a',self.p,expected_scope=self.scope,expected_revision=1)
    def write(self,sha=None):
        with patch('snowrealm_factory.licensing.require'):
            return prepare_artifacts(self.s,'a',self.p,expected_scope=self.scope,expected_revision=1,apply=True,expected_sha256=sha or self.preview()['proposal_sha256'])
    def test_materialize(self):
        p=self.preview(); self.assertFalse((self.s.store.directory('a')/'source').exists()); r=self.write(p['proposal_sha256']); self.assertFalse(r['tests_executed']); self.assertEqual(verify_artifacts(self.s,'a','0.1.0')['integrity'],'MATCH'); self.assertEqual(self.s._read(self.s.store.directory('a'))['tasks'][0]['status'],'TODO')
    def test_no_overwrite(self): self.write(); self.assertRaises(FileExistsError,self.write)
    def test_changed(self):
        sha=self.preview()['proposal_sha256']; self.p['files'][1]['content']='changed'; self.assertRaises(ValueError,self.write,sha)
    def test_unsafe_path(self): self.p['files'][2]['path']='scripts/../bad.py'; self.assertRaises(ValueError,self.preview)
    def test_coverage(self):
        for f in self.p['files']: f['requirement_ids']=[]
        self.assertRaises(ValueError,self.preview)
    def test_bad_skill(self): self.p['files'][0]['content']='No metadata'; self.assertRaises(ValueError,self.preview)
    def test_paused(self): self.s.store.apply('a','pause',expected_revision=1); self.assertRaises(PermissionError,self.preview)
    def test_tampering(self):
        self.write(); (self.s.store.directory('a')/'source/product-0.1.0/README.md').write_text('changed'); self.assertRaises(ValueError,verify_artifacts,self.s,'a','0.1.0')
    def test_extra_file(self):
        self.write(); (self.s.store.directory('a')/'source/product-0.1.0/extra.md').write_text('extra'); self.assertRaises(ValueError,verify_artifacts,self.s,'a','0.1.0')
    def test_cli(self):
        f=self.root/'proposal.json'; f.write_text(json.dumps(self.p)); out=io.StringIO()
        args=['--workspace',str(self.root),'artifact-preview','a',str(f),'--scope',self.scope,'--revision','1']
        with contextlib.redirect_stdout(out): self.assertEqual(main(args),0)
        sha=json.loads(out.getvalue())['proposal_sha256']; args[2]='artifact-write'
        with patch('snowrealm_factory.licensing.require'),contextlib.redirect_stdout(io.StringIO()): self.assertEqual(main(args+['--sha256',sha]),0)
        self.assertEqual(verify_artifacts(self.s,'a','0.1.0')['integrity'],'MATCH')
    def test_draft_zip(self):
        from snowrealm_factory.product_artifacts import export_draft
        import zipfile
        self.write(); sha=verify_artifacts(self.s,'a','0.1.0')['manifest_sha256']
        with patch('snowrealm_factory.licensing.require'):
            a=export_draft(self.s,'a','0.1.0',self.root/'one-DRAFT.zip',expected_sha256=sha)
            b=export_draft(self.s,'a','0.1.0',self.root/'two-DRAFT.zip',expected_sha256=sha)
            self.assertEqual(a['archive_sha256'],b['archive_sha256']); self.assertFalse(a['release_authorized'])
            with zipfile.ZipFile(self.root/'one-DRAFT.zip') as z:
                self.assertEqual(set(z.namelist()),{'SKILL.md','README.md','scripts/helper.py','manifest.json'})
                self.assertEqual(json.loads(z.read('manifest.json'))['status'],'UNTESTED')
            with self.assertRaises(FileExistsError): export_draft(self.s,'a','0.1.0',self.root/'one-DRAFT.zip',expected_sha256=sha)
    def test_zip_requires_draft_label_and_digest(self):
        from snowrealm_factory.product_artifacts import export_draft
        self.write()
        with patch('snowrealm_factory.licensing.require'):
            for name in ('release.zip','other-DRAFT.zip'):
                with self.assertRaises(ValueError): export_draft(self.s,'a','0.1.0',self.root/name,expected_sha256='0'*64)
    def test_community_can_prepare_single_product_artifacts(self):
        result=prepare_artifacts(self.s,'a',self.p,expected_scope=self.scope,expected_revision=1,apply=True,expected_sha256=self.preview()['proposal_sha256'])
        self.assertIn('SKILL.md',result['manifest']['files'])
