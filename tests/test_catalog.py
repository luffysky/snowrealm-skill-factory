import hashlib
import json
import zipfile
import tempfile
import unittest
import sqlite3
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

    def test_managed_archive_copy_and_owner_export(self):
        row=self.save();self.assertTrue(row['archive_available'])
        stored=self.root/'product-releases'/'a'/f"1.0.0-{self.sha}.zip"
        self.assertEqual(stored.read_bytes(),self.archive.read_bytes())
        output=self.root/'exports'/'a-1.0.0-RELEASE.zip';output.parent.mkdir()
        result=self.c.export_release('a','1.0.0',output,expected_sha256=self.sha,confirm=lambda _:True)
        self.assertEqual(result['status'],'EXPORTED');self.assertEqual(output.read_bytes(),stored.read_bytes())
        self.assertEqual(result['customer_entitlement'],'NOT_VERIFIED')
        with self.assertRaises(FileExistsError):self.c.export_release('a','1.0.0',output,expected_sha256=self.sha,confirm=lambda _:True)

    def test_missing_archive_recovery_is_receipt_bound(self):
        self.save();stored=self.root/'product-releases'/'a'/f"1.0.0-{self.sha}.zip";stored.unlink()
        self.assertFalse(self.c.releases('a')['releases'][0]['archive_available'])
        with self.assertRaises(PermissionError):self.c.recover_release('a','1.0.0',self.archive,expected_sha256=self.sha,confirm=lambda _:False)
        with self.assertRaises(ValueError):self.c.recover_release('a','1.0.0',self.archive,expected_sha256='b'*64,confirm=lambda _:True)
        result=self.c.recover_release('a','1.0.0',self.archive,expected_sha256=self.sha,confirm=lambda _:True)
        self.assertEqual(result['status'],'RECOVERED');self.assertTrue(self.c.releases('a')['releases'][0]['archive_available'])

    def test_update_export_backs_up_before_target_and_never_installs(self):
        self.save();current_sha=self.sha;current_bytes=self.archive.read_bytes()
        self.save('1.1.0');target_sha=self.sha;target_bytes=self.archive.read_bytes()
        plan=self.c.update_preview('a','1.0.0','1.1.0')
        self.assertTrue(plan['backup_available']);self.assertTrue(plan['update_available'])
        out=self.root/'exports'/'target-1.1.0-RELEASE.zip';backup=self.root/'exports'/'backup-1.0.0-RELEASE.zip';out.parent.mkdir()
        result=self.c.export_update('a','1.0.0','1.1.0',out,backup,expected_sha256=target_sha,confirm=lambda _:True)
        self.assertEqual(backup.read_bytes(),current_bytes);self.assertEqual(out.read_bytes(),target_bytes)
        self.assertEqual(result['backup_sha256'],current_sha);self.assertEqual(result['update_sha256'],target_sha)
        self.assertEqual(result['installation'],'NOT_PERFORMED')
        self.assertEqual(result['customer_entitlement'],'NOT_VERIFIED')

    def test_update_export_requires_backup_digest_and_consent(self):
        self.save();self.save('1.1.0');target_sha=self.sha
        out=self.root/'exports'/'target.zip';backup=self.root/'exports'/'backup.zip';out.parent.mkdir()
        with self.assertRaises(ValueError):self.c.export_update('a','1.0.0','1.1.0',out,backup,expected_sha256='b'*64,confirm=lambda _:True)
        with self.assertRaises(PermissionError):self.c.export_update('a','1.0.0','1.1.0',out,backup,expected_sha256=target_sha,confirm=lambda _:False)
        self.assertFalse(out.exists());self.assertFalse(backup.exists())
        with self.assertRaises(ValueError):self.c.export_update('a','1.0.0','1.1.0',out,out,expected_sha256=target_sha,confirm=lambda _:True)

    def test_feedback_history_is_append_only_and_private_text_is_rejected(self):
        self.save();item=self.c.add_feedback('a','1.0.0','bug','crashes on empty input')
        self.c.transition(item['id'],'TRIAGED',expected_revision=0,note='reproduced')
        self.c.transition(item['id'],'CLOSED',expected_revision=1,note='fixed in next release')
        history=self.c.feedback_history(item['id'])['events']
        self.assertEqual([x['to_status'] for x in history],['OPEN','TRIAGED','CLOSED'])
        self.assertEqual([x['revision'] for x in history],[0,1,2])
        with self.assertRaises(sqlite3.IntegrityError):
            with self.c._db() as db:db.execute("UPDATE feedback_events SET note='tampered' WHERE feedback_id=?",(item['id'],))
        for private in ('SRF_PRIVATE: internal note','api_key="'+'A'*32+'"'):
            with self.assertRaises(ValueError):self.c.add_feedback('a','1.0.0','other',private)

    def test_legacy_catalog_migrates_without_fabricating_missing_archives(self):
        db=sqlite3.connect(self.root/'product-catalog.sqlite3')
        db.executescript("""CREATE TABLE releases (job TEXT NOT NULL,version TEXT NOT NULL,archive_sha256 TEXT NOT NULL,review_sha256 TEXT NOT NULL,recorded_at TEXT NOT NULL,PRIMARY KEY(job,version));
        CREATE TABLE feedback (id TEXT PRIMARY KEY,job TEXT NOT NULL,version TEXT NOT NULL,category TEXT NOT NULL,detail TEXT NOT NULL,status TEXT NOT NULL,revision INTEGER NOT NULL,note TEXT NOT NULL,updated_at TEXT NOT NULL);""")
        db.execute('INSERT INTO releases VALUES (?,?,?,?,?)',('a','1.0.0',self.sha,'a'*64,'2026-01-01T00:00:00+00:00'))
        db.execute('INSERT INTO feedback VALUES (?,?,?,?,?,?,?,?,?)',('f'*32,'a','1.0.0','bug','old issue','TRIAGED',2,'triaged','2026-01-02T00:00:00+00:00'));db.commit();db.close()
        result=self.c.releases('a')['releases'][0]
        self.assertFalse(result['archive_available'])
        history=self.c.feedback_history('f'*32)['events']
        self.assertEqual(len(history),1);self.assertEqual(history[0]['revision'],2)
        self.assertIn('prior transitions unavailable',history[0]['note'])

    def test_reject_arbitrary_bytes_even_with_matching_hash(self):
        self.archive.write_bytes(b'not a ZIP');self.sha=hashlib.sha256(self.archive.read_bytes()).hexdigest()
        with self.assertRaises(ValueError):self.save()
