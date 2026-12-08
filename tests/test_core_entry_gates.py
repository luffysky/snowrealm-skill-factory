import base64, contextlib, hashlib, io, json, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from snowrealm_factory import licensing
from snowrealm_factory.audit_store import AuditStore
from snowrealm_factory.catalog import Catalog
from snowrealm_factory.core_cli import main


class CoreEntryGateTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.key=Ed25519PrivateKey.generate();self.pub=self.root/'public.pem'
        self.pub.write_bytes(self.key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.license=self.root/'license.json';self.issue()
        original=licensing.verify
        p=patch.object(licensing,'verify',side_effect=lambda path:original(path,self.pub));p.start();self.addCleanup(p.stop)
        self.archive=self.root/'test-RELEASE.zip'
        files={n:b'fixture only' for n in ('SKILL.md','README.md','LICENSE.md','CHANGELOG.md')}
        manifest=dict(protocol='SRF-PACKAGE/1',version='1.0.0',kind='buyer',status='OWNER_APPROVED_LOCAL_RELEASE',release_authorized=True,
                      files={n:dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b)) for n,b in files.items()})
        with zipfile.ZipFile(self.archive,'w') as z:
            for n,b in files.items():z.writestr(n,b)
            z.writestr('manifest.json',json.dumps(manifest))
        self.sha=hashlib.sha256(self.archive.read_bytes()).hexdigest()
    def issue(self,**overrides):
        payload=dict(product=licensing.PRODUCT,edition='creator',license_id='fixture',release_series=licensing.RELEASE_SERIES)|overrides
        self.license.write_text(json.dumps(dict(payload=payload,signature=base64.b64encode(self.key.sign(licensing.canonical(payload))).decode())))
    def record(self,catalog):
        return catalog.record_release('a','1.0.0',self.sha,'a'*64,self.archive)
    def call(self,*args,licensed=False):
        argv=['--workspace',str(self.root)]
        if licensed:argv+=['--license',str(self.license)]
        out=io.StringIO()
        with contextlib.redirect_stdout(out):rc=main(argv+list(args))
        return rc,json.loads(out.getvalue())
    def test_direct_catalog_denies_unlicensed_mutation(self):
        free=Catalog(self.root)
        self.assertRaises(PermissionError,self.record,free)
        self.record(Catalog(self.root,self.license))
        self.assertRaises(PermissionError,free.add_feedback,'a','1.0.0','bug','fixture')
        self.assertRaises(PermissionError,free.transition,'a'*32,'TRIAGED',expected_revision=0,note='fixture')
        self.assertRaises(PermissionError,free.repair_brief,'a','1.0.0')
        self.assertEqual(len(free.releases()['releases']),1)
        self.assertEqual(free.feedback('a')['feedback'],[])
    def test_real_signature_rechecked_on_each_mutation(self):
        c=Catalog(self.root,self.license);self.record(c)
        row=c.add_feedback('a','1.0.0','bug','fixture')
        for claims in ({'edition':'community'},{'release_series':'1.0'},{'expires_at':'2000-01-01T00:00:00Z'}):
            self.issue(**claims)
            self.assertRaises(PermissionError,c.transition,row['id'],'TRIAGED',expected_revision=0,note='fixture')
        self.issue();data=json.loads(self.license.read_text());data['payload']['edition']='enterprise';self.license.write_text(json.dumps(data))
        self.assertRaises(PermissionError,c.repair_brief,'a','1.0.0')
        self.issue();self.assertEqual(c.transition(row['id'],'TRIAGED',expected_revision=0,note='fixture')['revision'],1)
    def test_cli_gates_and_audit_redaction(self):
        self.record(Catalog(self.root,self.license))
        rc,result=self.call('feedback-add','a','1.0.0','bug','private-feedback');self.assertEqual((rc,result['error']['code']),(1,'FORBIDDEN'))
        rc,result=self.call('feedback-add','a','1.0.0','bug','private-feedback',licensed=True);self.assertEqual(rc,0)
        rc,result=self.call('audit-log');self.assertEqual(rc,0)
        rows=result['events'];self.assertEqual([r['ok'] for r in rows],[True,False]);self.assertNotIn('private-feedback',json.dumps(rows))
    def test_cli_errors_and_single_lifecycle_event(self):
        self.assertEqual(self.call('init','a')[0],0)
        self.assertEqual(self.call('status','a')[0],0)
        self.assertEqual(self.call('status','missing')[1]['error']['code'],'NOT_FOUND')
        self.assertEqual(self.call('audit-log','--limit','0')[1]['error']['code'],'INVALID_OR_CONFLICT')
        rows=AuditStore(self.root/'logs').recent()
        self.assertEqual(len(rows),4);self.assertEqual(sum(r['operation']=='job.status' for r in rows),2)
        self.assertEqual(rows[0]['error_code'],'INVALID_OR_CONFLICT')
    def test_audit_failure_does_not_undo_init(self):
        with patch('snowrealm_factory.core_cli.AuditStore.append_command',side_effect=OSError('fixture')):
            rc,result=self.call('init','a')
        self.assertEqual(rc,0);self.assertEqual(result['audit_warning'],'AUDIT_WRITE_FAILED')
        self.assertEqual(self.call('status','a')[1]['result']['status'],'QUEUED')
