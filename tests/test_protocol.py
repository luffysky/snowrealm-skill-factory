import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.protocol import dispatch,audit_line

class ProtocolTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.s=IntakeService(tmp.name); self.s.store.create('a')
        self.s.store._apply('a','start',expected_revision=0)
        self.allow=lambda op,job:job=='a'
    def req(self,op='job.status',**kw):
        return dict(version=1,request_id='r1',operation=op,job_id='a')|kw
    def call(self,r): return dispatch(self.s,r,authorize=self.allow)
    def test_read(self): self.assertEqual(self.call(self.req())['result']['status'],'RUNNING')
    def test_deny_default(self): self.assertEqual(dispatch(self.s,self.req())['error']['code'],'FORBIDDEN')
    def test_other_job(self): self.assertEqual(self.call(self.req(job_id='b'))['error']['code'],'FORBIDDEN')
    def test_pause(self): self.assertEqual(self.call(self.req('job.pause',expected_revision=1,reason='wait'))['result']['status'],'PAUSED')
    def test_stale(self): self.assertFalse(self.call(self.req('job.cancel',expected_revision=0,reason='stop'))['ok'])
    def test_no_start_resume(self):
        for op in ('job.start','job.resume','planning.approve','release'):
            self.assertEqual(self.call(self.req(op))['error']['code'],'FORBIDDEN')
    def test_extra_fields(self): self.assertFalse(self.call(self.req(approved=True))['ok'])
    def test_invalid(self): self.assertFalse(self.call(self.req(version=True))['ok'])
    def test_missing(self): self.assertEqual(self.call(self.req('planning.status'))['error']['code'],'NOT_FOUND')
    def test_audit_redaction(self):
        response=self.call(self.req('job.block',expected_revision=1,reason='private-secret'))
        line=audit_line(response); self.assertTrue(json.loads(line)['ok']); self.assertNotIn('private-secret',line)
    def test_callback_error(self):
        def error(*args): raise RuntimeError('private-secret')
        r=dispatch(self.s,self.req(),authorize=error)
        self.assertEqual(r['error']['code'],'INTERNAL_ERROR'); self.assertNotIn('private-secret',str(r))
