import contextlib
import io
import json
import unittest
import zipfile
from snowrealm_factory.commercial_delivery import verify_package, listing_preview, sha
from snowrealm_factory.core_cli import main
from snowrealm_factory import licensing
from unittest.mock import patch
import test_delivery


class CommercialDeliveryTests(unittest.TestCase):
    def setUp(self):
        f=test_delivery.DeliveryTests('test_gate');f.setUp();self.addCleanup(f.doCleanups);self.f=f
        self.root=f.f.root;self.name='a-BUYER-DRAFT.zip';self.archive=self.root/self.name
        self.details={k:'Seller declaration fixture' for k in ('title','description','minimum_host','minimum_plan','limitations','support','license_summary')}

    def test_marketplace_draft_is_separate_and_bound(self):
        p=listing_preview(self.f.s,'a','0.2.0',self.details)
        self.assertEqual(p['claims'],'SELLER_DECLARED_NOT_VERIFIED');self.assertFalse(p['publication_authorized'])
        self.assertEqual(p['product_manifest_sha256'],self.f.preview()['manifest_sha256'])
        self.f.package(self.name)
        with zipfile.ZipFile(self.archive) as z:
            self.assertNotIn('listing.json',z.namelist())
            self.assertNotIn(b'Seller declaration fixture',b''.join(z.read(n) for n in z.namelist()))
        with self.assertRaises(ValueError):listing_preview(self.f.s,'a','0.2.0',{**self.details,'published':True})
        with patch.object(licensing,'require',side_effect=PermissionError('denied')):
            with self.assertRaises(PermissionError):listing_preview(self.f.s,'a','0.2.0',self.details)

    def test_buyer_and_development_readback(self):
        r=self.f.package(self.name)
        v=verify_package(self.archive,expected_sha256=r['archive_sha256'],expected_version='0.2.0',expected_kind='buyer')
        self.assertEqual(v['integrity'],'MATCH');self.assertFalse(v['release_authorized'])
        self.assertEqual(v['authenticity'],'NOT_VERIFIED')
        name='a-DEVELOPMENT.zip';self.f.package(name,'development')
        self.assertEqual(verify_package(self.root/name)['kind'],'development')
        self.assertEqual(r['archive_sha256'],self.f.package('b-BUYER-DRAFT.zip')['archive_sha256'])
        for kw in ({'expected_sha256':'0'*64},{'expected_version':'1.0.0'},{'expected_kind':'development'}):
            with self.assertRaises(ValueError):verify_package(self.archive,**kw)

    def test_tampered_or_extra_files_rejected(self):
        self.f.package(self.name)
        with zipfile.ZipFile(self.archive) as z: files={n:z.read(n) for n in z.namelist()}
        for name,raw in [('README.md',b'changed'),('listing.json',b'private listing'),('../escape',b'invalid')]:
            bad=self.root/'bad.zip'
            with zipfile.ZipFile(bad,'w') as z:
                for n,b in {**files,name:raw}.items():z.writestr(n,b)
            with self.assertRaises(ValueError):verify_package(bad)
        m=json.loads(files['manifest.json']);m['files']['tests/hidden.py']={'bytes':1,'sha256':sha(b'x')}
        with zipfile.ZipFile(bad,'w') as z:
            for n,b in {**files,'tests/hidden.py':b'x','manifest.json':json.dumps(m).encode()}.items():z.writestr(n,b)
        with self.assertRaises(ValueError):verify_package(bad)

    def test_staging_refuses_changed_license_and_leaves_no_output(self):
        from snowrealm_factory import commercial_delivery
        original=commercial_delivery.verify_package
        def revoke(*args,**kwargs):
            result=original(*args,**kwargs)
            licensing.require.side_effect=PermissionError('revoked')
            return result
        with patch.object(licensing,'require'):
            with patch.object(commercial_delivery,'verify_package',side_effect=revoke):
                with self.assertRaises(PermissionError):self.f.package(self.name)
        self.assertFalse(self.archive.exists())
        self.assertFalse(list(self.root.glob('.delivery-stage-*')))

    def test_cli(self):
        self.f.package(self.name);details=self.root/'listing.json';details.write_text(json.dumps(self.details))
        for args,status in [(['archive-verify',str(self.archive)],'MATCH'),(['listing-preview','a','0.2.0',str(details)],'UNVERIFIED_DRAFT')]:
            out=io.StringIO()
            with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.root)]+args),0)
            value=json.loads(out.getvalue());self.assertIn(status,value.values())
