import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.checkpoints import Checkpoints

class CheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.s=IntakeService(self.root);self.s.store.create('a');(self.root/'idea.md').write_text('Plan')
        self.s.import_documents('a',self.root,['idea.md']);self.c=Checkpoints(self.s)
        p=patch('snowrealm_factory.licensing.require');p.start();self.addCleanup(p.stop)
    def create(self):return self.c.create('a',confirm=lambda:True)['checkpoint_id']
    def test_history(self):
        a=self.create();b=self.create();self.assertNotEqual(a,b);self.assertEqual(len(self.c.list('a')),2)
    def test_diff(self):
        a=self.create();d=self.s.store.directory('a')/'source';d.mkdir();(d/'SKILL.md').write_text('new');b=self.create();self.assertIn('source/SKILL.md',self.c.compare('a',a,b)['added'])
        (d/'SKILL.md').write_text('changed');c=self.create();self.assertIn('source/SKILL.md',self.c.compare('a',b,c)['changed']);(d/'SKILL.md').unlink();e=self.create();self.assertIn('source/SKILL.md',self.c.compare('a',c,e)['removed'])
    def test_restore(self):
        a=self.create();self.c.restore('a',a,'b',confirm=lambda:True);self.assertEqual(self.s.store.read('b')['status'],'QUEUED');self.assertIsNone(self.s._read(self.s.store.directory('b'))['approval']);self.assertEqual(self.s.store.read('a')['revision'],0)
    def test_no_overwrite(self):
        a=self.create();self.assertRaises(FileExistsError,self.c.restore,'a',a,'a',confirm=lambda:True)
    def test_decline(self):
        self.assertRaises(PermissionError,self.c.create,'a',confirm=lambda:False);self.assertEqual(self.c.list('a'),[])
        a=self.create();self.assertRaises(PermissionError,self.c.restore,'a',a,'b',confirm=lambda:False);self.assertFalse(self.s.store.directory('b').exists())
    def test_invalid_id(self):self.assertRaises(ValueError,self.c.records,'a','../x')
    def test_corrupt(self):
        a=self.create();self.c._archive('a',a).write_bytes(b'bad');self.assertEqual(self.c.list('a')[0]['status'],'INVALID');self.assertRaises(ValueError,self.c.restore,'a',a,'b',confirm=lambda:True)
    def test_cross_job(self):
        a=self.create();self.c._directory('b').mkdir();(self.c._directory('b')/(a+'.zip')).write_bytes(self.c._archive('a',a).read_bytes());self.assertRaises(ValueError,self.c.records,'b',a)
    def test_cli(self):
        from snowrealm_factory.core_cli import main
        import contextlib,io,json
        def call(*args):
            out=io.StringIO()
            with contextlib.redirect_stdout(out): rc=main(['--workspace',str(self.root),*args],confirm=lambda _:True)
            self.assertEqual(rc,0);return json.loads(out.getvalue())
        a=call('checkpoint','a')['checkpoint_id'];b=call('checkpoint','a')['checkpoint_id']
        self.assertEqual(len(call('checkpoints','a')['checkpoints']),2)
        self.assertEqual(call('compare','a',a,b)['changed'],[])
        self.assertEqual(call('restore','a',a,'b')['status'],'QUEUED')
