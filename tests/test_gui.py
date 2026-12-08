import sys,tempfile,unittest,json,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.gui import Controller,build_window
from snowrealm_factory import licensing

class GuiTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
    def test_free_denied(self):
        with self.assertRaises(PermissionError):Controller(self.root)
    @patch.object(licensing,'verify',return_value={'edition':'creator'})
    def test_shared_workspace(self,verify):
        c=Controller(self.root);self.assertEqual(c.run('init','a')[0],0)
        self.assertEqual(c.jobs()[0]['status'],'QUEUED');self.assertIsNone(c.snapshot('a')['planning'])
        self.assertEqual(c.run('cancel','a','--revision','0','--reason','stop')[0],0)
        self.assertEqual(c.snapshot('a')['state']['status'],'CANCELLED')
    @patch.object(licensing,'verify',return_value={'edition':'creator'})
    def test_reference(self,verify):
        c=Controller(self.root);c.run('init','a');(self.root/'idea.md').write_text('Plan')
        self.assertEqual(c.run('intake','a',self.root,'idea.md')[0],0)
        self.assertEqual(c.snapshot('a')['planning']['revision'],0)
        self.assertEqual(c.run('start','a','--revision','0','--scope','0'*64)[1]['error']['code'],'FORBIDDEN')
    @patch.object(licensing,'verify',return_value={'edition':'creator'})
    def test_recheck(self,verify):
        c=Controller(self.root);verify.return_value={'edition':'community'}
        with self.assertRaises(PermissionError):c.run('init','a')
    @unittest.skipUnless(os.environ.get('DISPLAY'),'display unavailable')
    @patch.object(licensing,'verify',return_value={'edition':'creator'})
    def test_window(self,verify):
        import tkinter as tk
        c=Controller(self.root);c.run('init','a');root=tk.Tk()
        try:
            frame=build_window(root,c);root.update();self.assertGreater(len(frame.winfo_children()),3)
        finally:root.destroy()
    @patch.object(licensing,'verify',return_value={'edition':'creator'})
    def test_preview_then_apply(self,verify):
        c=Controller(self.root);c.run('init','a');f=self.root/'idea.md';f.write_text('Plan')
        c.run('intake','a',self.root,'idea.md');f.write_text('Changed')
        code,r=c.run('preview-change','a',self.root,'idea.md','--revision',0);self.assertEqual(code,0)
        f.write_text('Changed again')
        self.assertEqual(c.run('intake','a',self.root,'idea.md','--revision',0,'--preview-sha256',r['intake_sha256'])[0],1)
        self.assertEqual(c.snapshot('a')['planning']['revision'],0)
