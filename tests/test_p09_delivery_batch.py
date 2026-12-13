"""P09 clean delivered kit and signed edition policy evidence; synthetic only."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from snowrealm_factory import licensing

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'packaging'))
from build_host_kit import build
from build_edition import build as build_edition

def verify_zip(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        assert len(names)==len(set(names)) and z.testzip() is None
        manifest=json.loads(z.read('manifest.json'))
        assert manifest['release_authorized'] is False
        assert set(names)==set(manifest['files'])|{'manifest.json'}
        for name,meta in manifest['files'].items():
            raw=z.read(name)
            assert meta=={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        for name in ('README.md','SKILL.md','docs/USER-GUIDE.md','docs/TROUBLESHOOTING.md','tools/community-skill-packager.html'):
            assert name in names
        return manifest

class P09DeliveryBatch(unittest.TestCase):
    def test_clean_text_and_files_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for mode in ('text','files'):
                a=root/(mode+'-DEVELOPMENT.zip')
                b=root/(mode+'-repeat-DEVELOPMENT.zip')
                build('other',a,mode=mode);build('other',b,mode=mode)
                self.assertEqual(a.read_bytes(),b.read_bytes())
                verify_zip(a)
                with zipfile.ZipFile(a) as z:
                    self.assertEqual(any(n.startswith('src/') for n in z.namelist()),mode=='files')
                    if mode=='text':
                        self.assertIn('START-TEXT.md',z.namelist())
                    else:
                        dest=root/'unpacked';z.extractall(dest)
                        env=dict(__import__('os').environ,PYTHONPATH=str(dest/'src'))
                        def cli(*args):
                            return json.loads(subprocess.run([sys.executable,'-m','snowrealm_factory.core_cli','--workspace',str(root/'work'),*args],cwd=root,env=env,check=True,capture_output=True,text=True,timeout=60).stdout)
                        self.assertEqual(cli('entitlements')['edition'],'community')
                        self.assertEqual(cli('init','delivery-smoke')['status'],'QUEUED')
                        self.assertEqual(cli('status','delivery-smoke')['result']['status'],'QUEUED')

    def test_all_five_edition_kits_and_signed_ceiling(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            key=Ed25519PrivateKey.generate()
            public=root/'qa-public.pem'
            public.write_bytes(key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
            fingerprint=hashlib.sha256(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
            license_file=root/'qa-license.json'
            for edition in licensing.LEVELS:
                out=root/(edition+'-DEVELOPMENT.zip')
                build_edition(edition,out,issuer_public_key=public,issuer_fingerprint=fingerprint)
                verify_zip(out)
                with zipfile.ZipFile(out) as z:
                    names=z.namelist()
                    self.assertFalse(any('owner-tools/' in n or 'private' in n.lower() or n.endswith('qa-license.json') for n in names))
                    policy=root/'policy.json';policy.write_bytes(z.read('src/snowrealm_factory/edition-policy.json'))
                    self.assertEqual(z.read('src/snowrealm_factory/issuer-public.pem'),public.read_bytes())
                with patch.object(licensing,'EDITION_POLICY',policy):
                    for signed in licensing.LEVELS:
                        payload={'product':licensing.PRODUCT,'release_series':licensing.RELEASE_SERIES,'edition':signed,'license_id':'qa-only'}
                        envelope={'payload':payload,'signature':base64.b64encode(key.sign(licensing.canonical(payload))).decode()}
                        license_file.write_text(json.dumps(envelope))
                        valid=licensing.verify(license_file,key_path=public)
                        self.assertEqual(licensing.LEVELS[licensing.effective_edition(valid['edition'])],min(licensing.LEVELS[signed],licensing.LEVELS[edition]))
                        envelope['payload']['license_id']='tampered'
                        license_file.write_text(json.dumps(envelope))
                        with self.assertRaises(PermissionError):licensing.verify(license_file,key_path=public)
