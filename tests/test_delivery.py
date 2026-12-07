import json, unittest, zipfile, io, contextlib
import test_quality
from snowrealm_factory.delivery import preview, package
from snowrealm_factory.core_cli import main

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        f=test_quality.QualityTests('test_static');f.setUp();self.addCleanup(f.doCleanups);self.f=f
        self.s=f.s;self.job=f.job
        f.p['version']='0.2.0';f.p['files'] += [dict(path='tests/test_sample.py',content='assert True',requirement_ids=[]),dict(path='LICENSE.md',content='Synthetic license fixture',requirement_ids=[]),dict(path='CHANGELOG.md',content='Draft version',requirement_ids=[])]
        f.manifest=f.write()
    def preview(self): return preview(self.s,'a','0.2.0')
    def package(self,name,kind='buyer',**kw):
        return package(self.s,'a','0.2.0',self.f.root/name,kind=kind,**(dict(expected_sha256=self.preview()['preview_sha256'],confirm=lambda _:True)|kw))
    def test_gate(self):
        r=self.preview();self.assertFalse(r['release_authorized']);self.assertIn('INCOMPLETE_PHASES',r['blockers']);self.assertIn('INDEPENDENT_REVIEW_REQUIRED',r['release_blockers'])
    def test_buyer(self):
        name='a-BUYER-DRAFT.zip';r=self.package(name);self.assertFalse(r['release_authorized'])
        with zipfile.ZipFile(self.f.root/name) as z:
            self.assertNotIn('tests/test_sample.py',z.namelist());self.assertIn('SKILL.md',z.namelist());m=json.loads(z.read('manifest.json'));self.assertNotIn('scope_sha256',m);self.assertNotIn('requirement_ids',m['files']['SKILL.md']);self.assertEqual(m['status'],'UNTESTED_DRAFT')
    def test_development(self):
        name='a-DEVELOPMENT.zip';self.package(name,'development')
        with zipfile.ZipFile(self.f.root/name) as z:
            self.assertIn('product/tests/test_sample.py',z.namelist());p=json.loads(z.read('engineering/planning.json'));self.assertIsNone(p['approval']);self.assertFalse(p['production_authorized']);self.assertIn('engineering/TODO.md',z.namelist())
    def test_reproducible(self):
        self.assertEqual(self.package('a-BUYER-DRAFT.zip')['archive_sha256'],self.package('b-BUYER-DRAFT.zip')['archive_sha256'])
    def test_decline(self):
        with self.assertRaises(PermissionError):self.package('a-BUYER-DRAFT.zip',confirm=lambda _:False)
        self.assertFalse((self.f.root/'a-BUYER-DRAFT.zip').exists())
    def test_wrong_label(self):
        with self.assertRaises(ValueError):self.package('release.zip')
    def test_overwrite(self):
        self.package('a-BUYER-DRAFT.zip')
        with self.assertRaises(FileExistsError):self.package('a-BUYER-DRAFT.zip')
    def test_changed_state(self):
        def consent(_):self.s.store.apply('a','pause',expected_revision=1);return True
        with self.assertRaises(ValueError):self.package('a-BUYER-DRAFT.zip',confirm=consent)
    def test_stale_evidence(self):
        self.f.rec();self.f.e.write_text('changed');self.assertIn('STALE_EVIDENCE:S04-T001',self.preview()['blockers'])
    def test_cli(self):
        out=io.StringIO();args=['--workspace',str(self.f.root)]
        with contextlib.redirect_stdout(out):self.assertEqual(main(args+['delivery-preview','a','0.2.0']),0)
        sha=json.loads(out.getvalue())['preview_sha256']
        with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(main(args+['delivery-package','a','0.2.0',str(self.f.root/'a-BUYER-DRAFT.zip'),'--kind','buyer','--sha256',sha],confirm=lambda _:True),0)
    def test_post_release_maintenance_not_required(self):
        from snowrealm_factory.planning_gate import approve, scope_digest
        from snowrealm_factory.quality import record
        d=self.s._read(self.job)
        d['tasks']=[dict(id=f'S{i:02}-T001',title=f'Phase {i}',acceptance='Fixture only',depends_on=[f'S{i-1:02}-T001'] if i else [],status='TODO') for i in range(10)]
        d['approval']=None;d['revision']+=1;self.s._save(self.job,d)
        self.f.scope=scope_digest(d)
        approve(self.s,'a',expected_revision=d['revision'],expected_digest=self.f.scope,confirm=lambda _:True)
        self.f.p['version']='0.3.0';self.f.manifest=self.f.write()
        for i in range(9): self.f.rec(f'S{i:02}-T001')
        r=preview(self.s,'a','0.3.0')
        self.assertEqual(r['blockers'],[]);self.assertEqual(r['release_blockers'],['INDEPENDENT_REVIEW_REQUIRED']);self.assertFalse(r['release_authorized'])
    def test_missing_documents(self):
        self.assertIn('MISSING_DELIVERY_DOCUMENTS',preview(self.s,'a','0.1.0')['blockers'])
