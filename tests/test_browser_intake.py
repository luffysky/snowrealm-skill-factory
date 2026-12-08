import tempfile, unittest, json, io, contextlib
from pathlib import Path
from snowrealm_factory.browser_intake import preview, import_plan
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.core_cli import main

class BrowserIntakeTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.file=self.root/'draft.json';self.s=IntakeService(self.root)
        self.p=dict(protocol='SRF-PLANNING/1',mode='DISCOVER',idea='',goal='sell',language='zh-TW',allow_paid_api=False,github_opt_in=False,documents=[],production_authorized=False,status='REVIEW_REQUIRED')
    def save(self):self.file.write_text(json.dumps(self.p),encoding='utf-8')
    def test_modes(self):
        for mode,idea,docs in [('DISCOVER','',[]),('CREATE','Idea',[]),('REFERENCE_INTAKE','',[dict(name='需求.md',content='Plan')])]:
            self.p.update(mode=mode,idea=idea,documents=docs);self.save();self.assertEqual(preview(self.file)['plan']['mode'],mode)
    def test_all_product_languages(self):
        from snowrealm_factory.locales import LANGUAGES
        for code in LANGUAGES:
            self.p['language']=code;self.save()
            self.assertEqual(preview(self.file)['plan']['language'],code)
        self.p['language']='unknown';self.save()
        with self.assertRaises(ValueError):preview(self.file)
    def test_authority(self):
        self.p['production_authorized']=True;self.save();self.assertRaises(ValueError,preview,self.file)
    def test_mode_mismatch(self):
        self.p['mode']='CREATE';self.save();self.assertRaises(ValueError,preview,self.file)
    def test_filename(self):
        self.p.update(mode='REFERENCE_INTAKE',documents=[dict(name='../bad.md',content='Plan')]);self.save();self.assertRaises(ValueError,preview,self.file)
    def test_duplicate_key(self):
        self.file.write_text('{"mode":"CREATE","mode":"DISCOVER"}');self.assertRaises(ValueError,preview,self.file)
    def test_import(self):
        self.save();sha=preview(self.file)['sha256'];r=import_plan(self.s,self.file,'a',expected_sha256=sha,confirm=lambda _:True);self.assertEqual(r['status'],'QUEUED');self.assertFalse((self.s.store.directory('a')/'planning.json').exists());self.assertEqual(json.loads((self.s.store.directory('a')/'browser-draft.json').read_text()),self.p);self.assertRaises(FileExistsError,import_plan,self.s,self.file,'a',expected_sha256=sha,confirm=lambda _:True)
    def test_stale_and_decline(self):
        self.save();sha=preview(self.file)['sha256'];self.assertRaises(PermissionError,import_plan,self.s,self.file,'a',expected_sha256=sha,confirm=lambda _:False);self.p['goal']='team';self.save();self.assertRaises(ValueError,import_plan,self.s,self.file,'a',expected_sha256=sha,confirm=lambda _:True);self.assertFalse(self.s.store.directory('a').exists())
    def test_cli(self):
        self.save();out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.root),'browser-preview',str(self.file)]),0)
        sha=json.loads(out.getvalue())['sha256'];out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.root),'browser-import','a',str(self.file),'--sha256',sha],confirm=lambda _:True),0)
        self.assertFalse(json.loads(out.getvalue())['production_authorized'])
    def promote(self, mode, idea='', docs=None):
        from snowrealm_factory.browser_intake import promote_draft
        self.p.update(mode=mode,idea=idea,documents=docs or []);self.save()
        sha=preview(self.file)['sha256'];import_plan(self.s,self.file,'a',expected_sha256=sha,confirm=lambda _:True)
        return promote_draft(self.s,'a',expected_sha256=sha,confirm=lambda _:True)
    def test_promote_create(self):
        r=self.promote('CREATE','Idea');self.assertEqual(r['next'],'REVIEW')
        p=self.s._read(self.s.store.directory('a'));self.assertEqual(p['intake']['documents'][0]['content'],'Idea');self.assertIsNone(p['approval'])
    def test_promote_reference(self):
        r=self.promote('REFERENCE_INTAKE','Idea',[dict(name='browser-idea.md',content='Original')]);self.assertEqual(r['documents'],2)
        p=self.s._read(self.s.store.directory('a'));self.assertEqual(len({d['path'] for d in p['intake']['documents']}),2)
    def test_promote_discover(self):
        self.assertEqual(self.promote('DISCOVER')['next'],'OPPORTUNITY_LAB');self.assertFalse((self.s.store.directory('a')/'planning.json').exists())
    def test_promote_no_overwrite(self):
        from snowrealm_factory.browser_intake import promote_draft
        self.promote('CREATE','Idea');sha=preview(self.file)['sha256'];self.assertRaises(ValueError,promote_draft,self.s,'a',expected_sha256=sha,confirm=lambda _:True)
    def test_promote_stale(self):
        from snowrealm_factory.browser_intake import promote_draft
        self.save();sha=preview(self.file)['sha256'];import_plan(self.s,self.file,'a',expected_sha256=sha,confirm=lambda _:True)
        self.assertRaises(ValueError,promote_draft,self.s,'a',expected_sha256='0'*64,confirm=lambda _:True)
