import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.catalog import Catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        entitlement=patch('snowrealm_factory.licensing.require');entitlement.start();self.addCleanup(entitlement.stop)
        self.c=Catalog(self.root);self.archive=self.root/'a-RELEASE.zip';self.archive.write_bytes(b'synthetic archive fixture')
        self.sha=hashlib.sha256(self.archive.read_bytes()).hexdigest()
    def save(self,version='1.0.0',review='a'*64):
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
        self.assertRaises(ValueError,self.save,'../x');self.save();self.assertRaises(ValueError,self.c.add_feedback,'a','1.0.0','bad','test')
    def test_history_not_authority(self):
        self.save();self.assertEqual(self.c.releases()['authority'],'LOCAL_HISTORY_ONLY')
