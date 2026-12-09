import base64, hashlib, json, os, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from snowrealm_factory import licensing as L
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'packaging'))
from build_edition import build

class EditionTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.key=Ed25519PrivateKey.generate();self.pub=self.root/'pub.pem';self.pub.write_bytes(self.key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.license=self.root/'license.json';self.policy=self.root/'edition-policy.json'
        p=patch.object(L,'EDITION_POLICY',self.policy);p.start();self.addCleanup(p.stop)
    def issue(self,**kw):
        data=dict(product=L.PRODUCT,edition='creator',license_id='test',release_series=L.RELEASE_SERIES)|kw
        self.license.write_text(json.dumps(dict(payload=data,signature=base64.b64encode(self.key.sign(L.canonical(data))).decode())))
        return L.verify(self.license,self.pub)
    def test_release_series(self):
        self.assertEqual(self.issue()['edition'],'creator')
        with self.assertRaises(PermissionError):self.issue(release_series='1.0')
    def test_missing_series(self):
        p=dict(product=L.PRODUCT,edition='creator',license_id='old');self.license.write_text(json.dumps(dict(payload=p,signature=base64.b64encode(self.key.sign(L.canonical(p))).decode())))
        with self.assertRaises(PermissionError):L.verify(self.license,self.pub)
    def test_invalid_id_expiry(self):
        for kw in [dict(license_id=True),dict(expires_at=None),dict(expires_at='2000-01-01T00:00:00Z')]:
            with self.subTest(kw=kw),self.assertRaises(PermissionError):self.issue(**kw)
    def test_duplicate_fields(self):
        self.issue();raw=self.license.read_text();self.license.write_text('{"signature":"x",'+raw[1:])
        with self.assertRaises(PermissionError):L.verify(self.license,self.pub)
    def test_matrix_and_ceiling(self):
        for edition,level in L.LEVELS.items():
            self.policy.write_text(json.dumps(dict(schema_version=1,product=L.PRODUCT,release_series=L.RELEASE_SERIES,edition=edition)))
            valid=self.issue(edition='enterprise')
            with patch.object(L,'verify',return_value=valid):
                for feature,minimum in L.FEATURES.items():
                    if level>=minimum:self.assertEqual(L.require(feature,self.license)['edition'],edition)
                    else:
                        with self.assertRaises(PermissionError):L.require(feature,self.license)
    def test_five_kits(self):
        for edition in L.LEVELS:
            target=self.root/f'{edition}-DEVELOPMENT.zip';m=build(edition,target)
            with zipfile.ZipFile(target) as z:
                self.assertIsNone(z.testzip());self.assertFalse(m['release_authorized']);self.assertEqual(json.loads(z.read('EDITION.json'))['edition'],edition)
                self.assertIn('tools/community-skill-packager.html',z.namelist())
                packager=z.read('tools/community-skill-packager.html').decode()
                self.assertIn('application/zip',packager)
                self.assertNotRegex(packager,r'https?://')
                edition_text=z.read('EDITION.md').decode().lower()
                if edition=='community':self.assertIn('no-cost',edition_text)
                self.assertFalse(any(n.endswith('.pem') or n.startswith(('owner-tools/','tests/','docs/evidence/')) for n in z.namelist()))
                for n,e in m['files'].items():self.assertEqual(hashlib.sha256(z.read(n)).hexdigest(),e['sha256'])
                self.assertEqual(json.loads(z.read('src/snowrealm_factory/edition-policy.json'))['edition'],edition)
    def test_reproducible(self):
        a=self.root/'a-DEVELOPMENT.zip';b=self.root/'b-DEVELOPMENT.zip';build('creator',a);build('creator',b);self.assertEqual(a.read_bytes(),b.read_bytes())
    def test_bad_policy(self):
        self.policy.write_text('{}')
        with self.assertRaises(PermissionError):L.effective_edition('enterprise')

    def test_pinned_public_key(self):
        target=self.root/'pinned-DEVELOPMENT.zip'
        fp=hashlib.sha256(self.key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
        m=build('creator',target,issuer_public_key=self.pub,issuer_fingerprint=fp)
        self.assertEqual(m['issuer_key_sha256'],fp)
        with zipfile.ZipFile(target) as z:
            self.assertEqual(z.read('src/snowrealm_factory/issuer-public.pem'),self.pub.read_bytes())
            self.assertEqual([n for n in z.namelist() if n.endswith('.pem')],['src/snowrealm_factory/issuer-public.pem'])
            self.assertFalse(any(n.startswith('owner-tools/') for n in z.namelist()))
    def test_reject_unpinned_key(self):
        for kwargs in [dict(issuer_public_key=self.pub),dict(issuer_public_key=self.pub,issuer_fingerprint='0'*64)]:
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):build('creator',self.root/'bad-DEVELOPMENT.zip',**kwargs)
    def test_policy_boolean_and_symlink(self):
        self.policy.write_text(json.dumps(dict(schema_version=True,product=L.PRODUCT,release_series=L.RELEASE_SERIES,edition='creator')))
        with self.assertRaises(PermissionError):L.effective_edition('enterprise')
        self.policy.unlink();self.policy.symlink_to(self.pub)
        with self.assertRaises(PermissionError):L.effective_edition('enterprise')

    def test_five_isolated_runtime_archives_real_signed_entitlements(self):
        fp=hashlib.sha256(self.key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
        self.issue(edition='enterprise')
        probe="""import json,sys
from snowrealm_factory import licensing as L
from snowrealm_factory import commercial_delivery, paired_capture
edition=L.effective_edition(L.verify(sys.argv[1])['edition'])
allowed=[]
for feature in L.FEATURES:
    try: L.require(feature,sys.argv[1]); allowed.append(feature)
    except PermissionError: pass
print(json.dumps({'edition':edition,'allowed':sorted(allowed)}))
"""
        for edition,level in L.LEVELS.items():
            target=self.root/f'{edition}-pinned-DEVELOPMENT.zip'; dest=self.root/edition
            build(edition,target,issuer_public_key=self.pub,issuer_fingerprint=fp)
            with zipfile.ZipFile(target) as z:z.extractall(dest)
            env={**os.environ,'PYTHONPATH':str(dest/'src')}
            output=subprocess.run([sys.executable,'-c',probe,str(self.license)],cwd=dest,env=env,capture_output=True,text=True,check=True,timeout=20)
            self.assertEqual(json.loads(output.stdout),{'edition':edition,'allowed':sorted(k for k,v in L.FEATURES.items() if v<=level)})
