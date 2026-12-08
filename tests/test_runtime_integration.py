"""Integration: redacted progress envelopes, real signatures, and direct entry gates."""
import base64
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from snowrealm_factory import licensing
from snowrealm_factory.audit_store import AuditStore, dispatch_logged
from snowrealm_factory.core_cli import main
from snowrealm_factory.gui import Controller
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.production_gate import begin
from snowrealm_factory.protocol import dispatch, audit_line
from snowrealm_factory.research_tools import experiment


class RuntimeIntegrationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.s=IntakeService(self.root);self.s.store.create('a')
        self.key=Ed25519PrivateKey.generate();self.pub=self.root/'public.pem'
        self.pub.write_bytes(self.key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.license=self.root/'license.json'
        verify=licensing.verify
        p=patch.object(licensing,'verify',side_effect=lambda path:verify(path,self.pub));p.start();self.addCleanup(p.stop)
        self.issue()
    def issue(self,**fields):
        d=dict(product=licensing.PRODUCT,edition='creator',license_id='qa',release_series=licensing.RELEASE_SERIES)|fields
        self.license.write_text(json.dumps(dict(payload=d,signature=base64.b64encode(self.key.sign(licensing.canonical(d))).decode())))
    def request(self,op='job.progress',**kw):
        return dict(version=1,request_id='private-request-identifier',operation=op,job_id='a')|kw
    def call(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            code=main(['--workspace',str(self.root),'--license',str(self.license),*args])
        return code,json.loads(out.getvalue())
    def plan(self):
        (self.root/'idea.md').write_text('Plan',encoding='utf-8')
        self.s.import_documents('a',self.root,['idea.md'])
        items=[dict(id='R001',kind='requirement',text='Plan',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        tasks=[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')]
        scope=scope_digest(self.s.review('a',items,tasks,expected_revision=0))
        approve(self.s,'a',expected_revision=1,expected_digest=scope,confirm=lambda _:True)
        return scope
    def test_shared_progress_and_authority(self):
        a=dispatch(self.s,self.request(),authorize=lambda *_:True)
        self.assertEqual(a['result']['progress'],dict(done=0,total=0,not_applicable=0))
        self.assertIsNone(a['result']['planning_revision'])
        self.assertFalse(a['result']['production_authorized'])
        self.plan()
        result=dispatch(self.s,self.request(),authorize=lambda *_:True)['result']
        self.assertEqual(result['progress']['total'],1)
        self.assertEqual(result['progress_basis'],'STORED_LEDGER_ONLY')
        code,cli=self.call('progress','a');self.assertEqual(code,0);self.assertEqual(cli['result'],result)
        code,gui=Controller(self.root,self.license).run('progress','a');self.assertEqual(code,0);self.assertEqual(gui['result'],result)
        self.assertEqual(dispatch(self.s,self.request())['error']['code'],'FORBIDDEN')
    def test_audit_redacts_identifier_and_rejects_forged_metadata(self):
        r=dispatch(self.s,self.request(),authorize=lambda *_:True)
        line=audit_line(r)
        self.assertNotIn('private-request-identifier',line)
        self.assertEqual(len(json.loads(line)['request_id_sha256']),64)
        with self.assertRaises(ValueError):audit_line({**r,'operation':'secret-text'})
        store=AuditStore(self.root/'logs')
        dispatch_logged(self.s,self.request(),store,authorize=lambda *_:True)
        self.assertEqual(store.recent()[0]['operation'],'job.progress')
    def test_missing_audit_does_not_block_control(self):
        with patch('snowrealm_factory.core_cli.AuditStore',side_effect=OSError('private detail')):
            code,r=self.call('cancel','a','--revision','0','--reason','fixture')
        self.assertEqual(code,0);self.assertEqual(r['audit_warning'],'AUDIT_WRITE_FAILED')
        self.assertEqual(self.s.store.read('a')['status'],'CANCELLED')
        self.assertNotIn('private detail',json.dumps(r))
    def test_public_storage_cannot_bypass_production(self):
        scope=self.plan()
        for action in ('start','resume','revise'):
            with self.assertRaises(PermissionError):self.s.store.apply('a',action,expected_revision=0)
        self.assertEqual(self.s.store.read('a')['status'],'QUEUED')
        with self.assertRaises(PermissionError):begin(self.s,'a',action='start',expected_revision=0,expected_scope=scope,authorize=lambda *_:True)
        r=begin(self.s,'a',action='start',expected_revision=0,expected_scope=scope,authorize=lambda *_:True,license_path=self.license)
        self.assertEqual(r['status'],'RUNNING')
    def test_actual_signature_rejections_at_direct_entry(self):
        scope=self.plan()
        def start():
            return begin(self.s,'a',action='start',expected_revision=0,expected_scope=scope,authorize=lambda *_:True,license_path=self.license)
        for fields in ({'edition':'community'},{'release_series':'1.0'},{'product':'other'},{'expires_at':'2000-01-01T00:00:00Z'}):
            self.issue(**fields)
            with self.assertRaises(PermissionError):start()
        self.issue();data=json.loads(self.license.read_text());data['payload']['edition']='enterprise';self.license.write_text(json.dumps(data))
        with self.assertRaises(PermissionError):start()
        self.assertEqual(self.s.store.read('a')['revision'],0)
        self.issue();self.assertEqual(start()['status'],'RUNNING')
    def test_direct_research_experiment_requires_entitlement(self):
        with self.assertRaises(PermissionError):experiment({},'C001',{})
        self.issue(edition='community')
        with self.assertRaises(PermissionError):experiment({},'C001',{},license_path=self.license)
        self.issue()
        with self.assertRaises(ValueError):experiment({},'C001',{},license_path=self.license)
