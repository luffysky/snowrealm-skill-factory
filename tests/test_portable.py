import json, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.portable import export_snapshot, import_snapshot, read_snapshot

class PortableTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        self.s=IntakeService(self.root); self.s.store.create('a')
        (self.root/'idea.md').write_text('Plan')
        self.s.import_documents('a',self.root,['idea.md'])
        items=[dict(id='R001',kind='requirement',text='Plan',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        tasks=[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')]
        d=self.s.review('a',items,tasks,expected_revision=0)
        approve(self.s,'a',expected_revision=1,expected_digest=scope_digest(d),confirm=lambda _:True)
        self.zip=self.root/'handover.zip'
    def export(self):
        with patch('snowrealm_factory.portable.licensing.require'):
            return export_snapshot(self.s,'a',self.zip,confirm=lambda:True)
    def test_roundtrip(self):
        self.export()
        with patch('snowrealm_factory.portable.licensing.require'):
            import_snapshot(self.s,self.zip,'b')
        d=self.s._read(self.s.store.directory('b'))
        self.assertIsNone(d['approval']);self.assertFalse(d['production_authorized']);self.assertEqual(len(d['tasks']),1)
        self.assertEqual(self.s.store.read('b')['status'],'QUEUED')
    def test_free_denied(self):
        with self.assertRaises(PermissionError): export_snapshot(self.s,'a',self.zip,confirm=lambda:True)
    def test_confirmation(self):
        with patch('snowrealm_factory.portable.licensing.require'):
            with self.assertRaises(PermissionError): export_snapshot(self.s,'a',self.zip,confirm=lambda:False)
    def test_collision(self):
        self.export()
        with patch('snowrealm_factory.portable.licensing.require'):
            with self.assertRaises(FileExistsError): import_snapshot(self.s,self.zip,'a')
    def test_extra_entry(self):
        self.export()
        with zipfile.ZipFile(self.zip,'a') as z: z.writestr('../evil','x')
        with self.assertRaises(ValueError): read_snapshot(self.zip)
    def test_checksum(self):
        self.export()
        with zipfile.ZipFile(self.zip) as z: files={n:z.read(n) for n in z.namelist()}
        files['planning.json']=b'{}'
        with zipfile.ZipFile(self.zip,'w') as z:
            for n,b in files.items(): z.writestr(n,b)
        with self.assertRaises(ValueError): read_snapshot(self.zip)
    def test_secret(self):
        (self.root/'idea.md').write_text('sk-'+'x'*32)
        self.s.import_documents('a',self.root,['idea.md'],expected_revision=2)
        with self.assertRaises(ValueError): self.export()
    def test_cli_roundtrip(self):
        from snowrealm_factory.core_cli import main
        import contextlib,io
        with patch('snowrealm_factory.portable.licensing.require'),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(['--workspace',str(self.root),'export','a',str(self.zip)],confirm=lambda _:True),0)
            self.assertEqual(main(['--workspace',str(self.root),'import','b',str(self.zip)]),0)
        self.assertEqual(self.s.store.read('b')['status'],'QUEUED')
    def test_bad_zip(self):
        self.zip.write_bytes(b'not a zip')
        with self.assertRaises(ValueError): read_snapshot(self.zip)
