import hashlib
import json
import zipfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.catalog import Catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        entitlement=patch('snowrealm_factory.licensing.require');entitlement.start();self.addCleanup(entitlement.stop)
        self.c=Catalog(self.root);self.archive=self.root/'a-RELEASE.zip';self.write_archive('1.0.0')
    def write_archive(self,version):
        files={name:b'Synthetic fixture' for name in ('SKILL.md','README.md','LICENSE.md','CHANGELOG.md')}
        manifest={'protocol':'SRF-PACKAGE/1','version':version,'kind':'buyer','status':'OWNER_APPROVED_LOCAL_RELEASE','release_authorized':True,
                  'files':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in files.items()}}
        with zipfile.ZipFile(self.archive,'w') as z:
            for n,b in files.items():z.writestr(n,b)
            z.writestr('manifest.json',json.dumps(manifest))
        self.sha=hashlib.sha256(self.archive.read_bytes()).hexdigest()
    def save(self,version='1.0.0',review='a'*64):
        if version!='1.0.0':self.write_archive(version)
        return self.c.record_release('a',version,self.sha,review,self.archive)
    def test_persist_and_idempotent(self):
        a=self.save();self.assertEqual(a,self.save());self.assertEqual(Catalog(self.root).releases('a')['releases'],[a])
    def test_conflict(self):
        self.save();self.assertRaises(ValueError,self.save,review='b'*64)
    def test_version_history(self):
        self.save();self.save('1.1.0');self.assertEqual(len(self.c.releases()['releases']),2)
    def test_hash_mismatch(self):
        self.archive.write_bytes(b'changed');self.assertRaises(ValueError,self.save)
    def test_unknown_version(self):
        self.assertRaises(ValueError,self.c.add_feedback,'a','1.0.0','bug','broken')
    def test_feedback_revision(self):
        self.save();r=self.c.add_feedback('a','1.0.0','bug','broken');self.assertEqual(r['status'],'OPEN')
        n=self.c.transition(r['id'],'TRIAGED',expected_revision=0,note='confirmed');self.assertEqual(n['revision'],1)
        self.assertRaises(ValueError,self.c.transition,r['id'],'CLOSED',expected_revision=0,note='stale')
        self.assertEqual(self.c.feedback('a')['feedback'][0]['status'],'TRIAGED')
    def test_repair_brief(self):
        self.save();r=self.c.add_feedback('a','1.0.0','bug','broken');self.c.add_feedback('a','1.0.0','feature','other')
        self.c.transition(r['id'],'TRIAGED',expected_revision=0,note='review')
        b=self.c.repair_brief('a','1.0.0');self.assertEqual(len(b['feedback']),1);self.assertFalse(b['production_authorized']);self.assertFalse(b['release_authorized'])
    def test_close_reopen(self):
        self.save();r=self.c.add_feedback('a','1.0.0','bug','broken');self.c.transition(r['id'],'CLOSED',expected_revision=0,note='closed')
        n=self.c.transition(r['id'],'OPEN',expected_revision=1,note='reopen');self.assertEqual(n['revision'],2)
    def test_invalid(self):
        self.assertRaises(ValueError,self.c.record_release,'a','../x',self.sha,'a'*64,self.archive);self.save();self.assertRaises(ValueError,self.c.add_feedback,'a','1.0.0','bad','test')
    def test_history_not_authority(self):
        self.save();self.assertEqual(self.c.releases()['authority'],'LOCAL_HISTORY_ONLY')

    def test_update_policy(self):
        self.save();self.save('1.1.0');self.save('2.0.0')
        r=self.c.update_preview('a','1.0.0','1.1.0')
        self.assertEqual(r['policy'],'SAME_MAJOR_UPDATE_INCLUDED');self.assertFalse(r['automatic_install'])
        self.assertEqual(r['entitlement'],'NOT_VERIFIED')
        self.assertEqual(self.c.update_preview('a','1.0.0','2.0.0')['policy'],'MAJOR_UPGRADE_REVIEW')
        for target in ('0.9.0','1.0.0','1.2.0','2.0.0-beta'):
            with self.assertRaises(ValueError):self.c.update_preview('a','1.0.0',target)
    def test_reject_arbitrary_bytes_even_with_matching_hash(self):
        self.archive.write_bytes(b'not a ZIP');self.sha=hashlib.sha256(self.archive.read_bytes()).hexdigest()
        with self.assertRaises(ValueError):self.save()
