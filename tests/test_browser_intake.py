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
