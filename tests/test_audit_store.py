import sys, tempfile, unittest, sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.audit_store import AuditStore, dispatch_logged
from snowrealm_factory.intake_service import IntakeService

class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name); self.s=IntakeService(self.root); self.s.store.create('a')
        self.s.store._apply('a','start',expected_revision=0)
        self.audit=AuditStore(self.root/'logs')
    def req(self,op='job.status',**kw):
        return dict(version=1,request_id='r1',operation=op,job_id='a')|kw
    def test_persist(self):
        dispatch_logged(self.s,self.req(),self.audit,authorize=lambda *a:True)
        self.assertTrue(AuditStore(self.root/'logs').recent()[0]['ok'])
    def test_denied(self):
        dispatch_logged(self.s,self.req(),self.audit)
        self.assertEqual(self.audit.recent()[0]['error_code'],'FORBIDDEN')
    def test_redaction(self):
        dispatch_logged(self.s,self.req('job.pause',expected_revision=1,reason='private-secret'),self.audit,authorize=lambda *a:True)
        self.assertNotIn('private-secret',self.audit.export_jsonl())
    def test_limit(self):
        for n in (0,1001,True):
            with self.assertRaises(ValueError): self.audit.recent(n)
    def test_failed_audit_not_rollback(self):
        class Broken:
            def append(self,r): raise sqlite3.OperationalError('failed')
        r=dispatch_logged(self.s,self.req('job.pause',expected_revision=1,reason='wait'),Broken(),authorize=lambda *a:True)
        self.assertTrue(r['ok']); self.assertEqual(r['audit_warning'],'AUDIT_WRITE_FAILED')
        self.assertEqual(self.s.store.read('a')['status'],'PAUSED')

    def test_command_event_redaction_and_shape(self):
        self.audit.append_command('feedback-add',False,'FORBIDDEN')
        row=self.audit.recent()[0]
        self.assertEqual(set(row),{'timestamp','operation','ok','error_code'})
        self.assertEqual(row['operation'],'cli.feedback-add')
        self.assertFalse(row['ok'])
        with self.assertRaises(ValueError):self.audit.append_command('bad/path',True)
        with self.assertRaises(ValueError):self.audit.append_command('init',False,'private-token')

    def test_unsafe_audit_path_after_operation(self):
        class Broken:
            def append(self,r): raise ValueError('unsafe audit path')
        r=dispatch_logged(self.s,self.req('job.pause',expected_revision=1,reason='wait'),Broken(),authorize=lambda *a:True)
        self.assertTrue(r['ok']);self.assertEqual(r['audit_warning'],'AUDIT_WRITE_FAILED')
        self.assertEqual(self.s.store.read('a')['status'],'PAUSED')
