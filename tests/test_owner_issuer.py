import importlib.util
import tempfile
import unittest
import json
from pathlib import Path
from snowrealm_factory import licensing as L

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('issuer',ROOT/'owner-tools/issue_license.py')
issuer=importlib.util.module_from_spec(spec);spec.loader.exec_module(issuer)

class OwnerIssuerTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.private=self.root/'private.pem';self.public=self.root/'public.pem';self.out=self.root/'license.json'
        self.password=b'test-only-long-phrase'
        issuer.generate(self.private,self.password)
        issuer.public_key(self.private,self.password,self.public)
    def test_signed_roundtrip(self):
        r=issuer.issue(self.private,self.password,self.out,edition='professional')
        self.assertEqual(L.verify(self.out,self.public)['license_id'],r['license_id'])
        self.assertEqual(L.verify(self.out,self.public)['edition'],'professional')
        self.assertIn(b'ENCRYPTED PRIVATE KEY',self.private.read_bytes())
    def test_wrong_password(self):
        with self.assertRaises(ValueError):issuer.issue(self.private,b'wrong-long-password',self.out,edition='creator')
        self.assertFalse(self.out.exists())
    def test_no_overwrite(self):
        original=self.private.read_bytes()
        with self.assertRaises(FileExistsError):issuer.generate(self.private,self.password)
        self.assertEqual(original,self.private.read_bytes())
        issuer.issue(self.private,self.password,self.out,edition='creator')
        original=self.out.read_bytes()
        with self.assertRaises(FileExistsError):issuer.issue(self.private,self.password,self.out,edition='studio')
        self.assertEqual(original,self.out.read_bytes())
    def test_invalid_expiry(self):
        with self.assertRaises(PermissionError):issuer.issue(self.private,self.password,self.out,edition='studio',expires_at='2000-01-01T00:00:00Z')
        self.assertFalse(self.out.exists())
    def test_wrong_key(self):
        issuer.issue(self.private,self.password,self.out,edition='creator')
        other=self.root/'other.pem';pub=self.root/'other-public.pem';issuer.generate(other,self.password);issuer.public_key(other,self.password,pub)
        with self.assertRaises(PermissionError):L.verify(self.out,pub)
    def test_repository_exclusion(self):
        with self.assertRaises(ValueError):issuer.generate(ROOT/'private.pem',self.password)
        self.assertFalse((ROOT/'private.pem').exists())
