import base64,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from snowrealm_factory import licensing
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve,scope_digest,revoke
from snowrealm_factory.protocol import dispatch

class SignedProtocolTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.key=Ed25519PrivateKey.generate();self.pub=self.root/'pub.pem';self.pub.write_bytes(self.key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.license=self.root/'license.json';self.issue()
        # Inject only a temporary trust anchor, not a fake signature verifier.
        original=licensing.verify
        p=patch.object(licensing,'verify',side_effect=lambda path:original(path,self.pub));p.start();self.addCleanup(p.stop)
        self.s=IntakeService(self.root);self.s.store.create('a');(self.root/'idea.md').write_text('Plan')
        self.s.import_documents('a',self.root,['idea.md'])
        items=[dict(id='R001',kind='requirement',text='Plan',sources=[dict(source_id='D001',start_line=1,end_line=1)])]
        tasks=[dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')]
        self.scope=scope_digest(self.s.review('a',items,tasks,expected_revision=0))
        approve(self.s,'a',expected_revision=1,expected_digest=self.scope,confirm=lambda _:True)
    def issue(self,**kw):
        data=dict(product=licensing.PRODUCT,edition='creator',license_id='test',release_series=licensing.RELEASE_SERIES)|kw
        self.license.write_text(json.dumps(dict(payload=data,signature=base64.b64encode(self.key.sign(licensing.canonical(data))).decode())))
    def call(self,op='production.start',**kw):
        req=dict(version=1,request_id='r',operation=op,job_id='a',expected_revision=0,expected_scope=self.scope)|kw
        return dispatch(self.s,req,authorize=lambda *a:True,license_path=self.license)
    def test_signed_start(self): self.assertEqual(self.call()['result']['status'],'RUNNING')
    def test_tampered(self):
        d=json.loads(self.license.read_text());d['payload']['edition']='enterprise';self.license.write_text(json.dumps(d));self.assertEqual(self.call()['error']['code'],'FORBIDDEN')
    def test_expired(self):
        self.issue(expires_at='2000-01-01T00:00:00Z');self.assertEqual(self.call()['error']['code'],'FORBIDDEN')
    def test_wrong_product(self):
        self.issue(product='other');self.assertEqual(self.call()['error']['code'],'FORBIDDEN')
    def test_community_core_protocol(self):
        self.issue(edition='community');self.assertEqual(self.call()['result']['status'],'RUNNING')
    def test_revoked(self):
        revoke(self.s,'a',expected_revision=2);self.assertEqual(self.call()['error']['code'],'FORBIDDEN')
    def test_stale(self): self.assertFalse(self.call(expected_revision=9)['ok'])
    def test_no_payload_license(self): self.assertFalse(self.call(license_path=str(self.license))['ok'])

    def test_review_lifecycle(self):
        self.assertTrue(self.call()['ok'])
        req=dict(version=1,request_id='r2',operation='job.review',job_id='a',expected_revision=1,reason='Submit for review')
        self.assertEqual(dispatch(self.s,req,authorize=lambda *a:True,license_path=self.license)['result']['status'],'REVIEW')
        self.assertEqual(self.call(op='production.revise',expected_revision=2)['result']['status'],'RUNNING')
