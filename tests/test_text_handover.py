import tempfile,unittest,json,io,contextlib
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.text_handover import render
from snowrealm_factory.core_cli import main

class TextHandoverTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.s=IntakeService(self.root);self.s.store.create('a')
        (self.root/'idea.md').write_text('Plan',encoding='utf-8');self.s.import_documents('a',self.root,['idea.md'])
        p=patch('snowrealm_factory.licensing.require');p.start();self.addCleanup(p.stop)
    def test_content(self):
        text=render(self.s,'a',confirm=lambda:True);self.assertIn('Plan',text);self.assertIn('NOT included',text);self.assertIn('untrusted',text)
    def test_denied(self):
        with self.assertRaises(PermissionError):render(self.s,'a',confirm=lambda:False)
    def test_secret(self):
        (self.s.store.directory('a')/'decisions.md').write_text('ghp_'+'x'*35)
        with self.assertRaises(ValueError):render(self.s,'a',confirm=lambda:True)
    def test_notes(self):
        (self.s.store.directory('a')/'next-action.md').write_text('Review next')
        self.assertIn('Review next',render(self.s,'a',confirm=lambda:True))
    def test_cli(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):rc=main(['--workspace',str(self.root),'handover-text','a'],confirm=lambda _:True)
        self.assertEqual(rc,0);self.assertIn('Plan',json.loads(out.getvalue())['text'])
