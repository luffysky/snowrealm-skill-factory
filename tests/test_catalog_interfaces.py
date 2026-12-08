import contextlib
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from snowrealm_factory.catalog import Catalog
from snowrealm_factory.core_cli import main
from snowrealm_factory.gui import Controller
from snowrealm_factory.workbench import GROUPS, schema
from snowrealm_factory.interaction import READ_ONLY
from snowrealm_factory.interaction import execute_form, native_turn
from snowrealm_factory.bootstrap import load_preferences


class CatalogInterfaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        patcher = patch('snowrealm_factory.licensing.require'); patcher.start(); self.addCleanup(patcher.stop)
        self.archive = self.root / 'fixture-RELEASE.zip'
        self.catalog = Catalog(self.root)
        self._release('1.0.0')
        self.old_sha = self.sha
        self.old_bytes = self.archive.read_bytes()
        self._release('1.1.0')
        self.new_sha = self.sha
        self.new_bytes = self.archive.read_bytes()

    def _release(self, version):
        files = {n: b'Fixture' for n in ('SKILL.md', 'README.md', 'LICENSE.md', 'CHANGELOG.md')}
        manifest = {'protocol':'SRF-PACKAGE/1','version':version,'kind':'buyer',
                    'status':'OWNER_APPROVED_LOCAL_RELEASE','release_authorized':True,
                    'files':{n:{'sha256':hashlib.sha256(v).hexdigest(),'bytes':len(v)} for n,v in files.items()}}
        with zipfile.ZipFile(self.archive, 'w', compression=zipfile.ZIP_STORED) as z:
            for n,v in files.items(): z.writestr(n,v)
            z.writestr('manifest.json', json.dumps(manifest))
        self.sha = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        return self.catalog.record_release('demo', version, self.sha, ('a' if version=='1.0.0' else 'b')*64, self.archive)

    def _call(self, *args, confirm=None):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            code=main(['--workspace',str(self.root),*args],confirm=confirm)
        return code,json.loads(out.getvalue())

    def test_cli_export_and_recover_require_explicit_confirmation(self):
        out=self.root/'out'/'demo-1.0.0-RELEASE.zip';out.parent.mkdir()
        code,denied=self._call('catalog-export','demo','1.0.0',str(out),'--sha256',self.old_sha,confirm=lambda _:False)
        self.assertEqual(code,1);self.assertFalse(out.exists())
        code,ok=self._call('catalog-export','demo','1.0.0',str(out),'--sha256',self.old_sha,confirm=lambda _:True)
        self.assertEqual(code,0);self.assertEqual(ok['status'],'EXPORTED');self.assertEqual(out.read_bytes(),self.old_bytes)
        stored=self.root/'product-releases'/'demo'/f'1.0.0-{self.old_sha}.zip';stored.unlink()
        code,ok=self._call('catalog-recover','demo','1.0.0',str(out),'--sha256',self.old_sha,confirm=lambda _:True)
        self.assertEqual(code,0);self.assertEqual(ok['status'],'RECOVERED')

    def test_cli_update_export_and_feedback_history(self):
        out=self.root/'out'/'demo-1.1.0-RELEASE.zip';backup=self.root/'out'/'demo-1.0.0-RELEASE.zip';out.parent.mkdir()
        code,preview=self._call('update-preview','demo','1.0.0','1.1.0')
        self.assertEqual(code,0);self.assertTrue(preview['update_available'])
        code,result=self._call('update-export','demo','1.0.0','1.1.0',str(out),str(backup),'--sha256',self.new_sha,confirm=lambda _:True)
        self.assertEqual(code,0);self.assertEqual(result['status'],'EXPORTED_WITH_BACKUP')
        self.assertEqual(out.read_bytes(),self.new_bytes);self.assertEqual(backup.read_bytes(),self.old_bytes)
        feedback=self.catalog.add_feedback('demo','1.1.0','bug','observed issue')
        self.catalog.transition(feedback['id'],'TRIAGED',expected_revision=0,note='confirmed')
        code,history=self._call('feedback-history',feedback['id'])
        self.assertEqual(code,0);self.assertEqual([e['to_status'] for e in history['events']],['OPEN','TRIAGED'])

    def test_workbench_and_native_read_only_routing(self):
        maintenance=set(GROUPS['maintenance'])
        self.assertTrue({'catalog-recover','catalog-export','update-preview','update-export','feedback-history'}<=maintenance)
        self.assertTrue({'catalog-list','feedback-list','feedback-history','repair-brief','update-preview'}<=READ_ONLY)
        for command in ('catalog-recover','catalog-export','update-preview','update-export','feedback-history'):
            self.assertEqual(schema(command)['command'],command)
        controller=Controller(self.root)
        code,preview=controller.run_form('update-preview',{'job':'demo','current':'1.0.0','target':'1.1.0'})
        self.assertEqual(code,0);self.assertTrue(preview['update_available'])
        self.assertFalse(preview['release_authorized'])

    def test_cli_gui_and_native_forms_share_catalog_and_profile_state(self):
        code,cli=self._call('catalog-list','--job','demo')
        self.assertEqual(code,0)
        controller=Controller(self.root)
        gui_code,gui=controller.run_form('catalog-list',{'job':'demo'})
        self.assertEqual(gui_code,0)
        proposal={'command':'catalog-list','values':{'job':'demo'}}
        native=execute_form(self.root,proposal,authorize=lambda _:True)
        self.assertEqual(native['exit_code'],0)
        self.assertEqual(cli,gui)
        self.assertEqual(cli,native['result'])
        route=native_turn(language='en',module='maintenance')
        self.assertIn('catalog-export',route['operations'])
        self.assertIn('feedback-history',route['operations'])
        self.assertEqual(self._call('setup','--language','ja',confirm=lambda _:True)[0],0)
        self.assertEqual(load_preferences(self.root/'profiles'/'preferences.json')['language'],'ja')

    def test_unsafe_destinations_and_tampered_managed_archive_block(self):
        stored=self.root/'product-releases'/'demo'/f'1.0.0-{self.old_sha}.zip'
        stored.write_bytes(b'tampered')
        self.assertFalse(self.catalog.releases('demo')['releases'][1]['archive_available'])
        with self.assertRaises(ValueError):
            self.catalog.export_release('demo','1.0.0',self.root/'out.zip',expected_sha256=self.old_sha,confirm=lambda _:True)
        with self.assertRaises(ValueError):
            self.catalog.export_release('demo','1.1.0',self.root/'bad.txt',expected_sha256=self.new_sha,confirm=lambda _:True)

    def test_entitlement_is_rechecked_after_owner_consent(self):
        output=self.root/'out'/'demo-1.0.0-RELEASE.zip';output.parent.mkdir()
        with patch('snowrealm_factory.catalog.licensing.require',side_effect=[None,PermissionError('expired after consent')]):
            with self.assertRaisesRegex(PermissionError,'expired after consent'):
                self.catalog.export_release('demo','1.0.0',output,expected_sha256=self.old_sha,confirm=lambda _:True)
        self.assertFalse(output.exists())
        target=self.root/'out'/'demo-1.1.0-RELEASE.zip';backup=self.root/'out'/'backup-1.0.0-RELEASE.zip'
        with patch('snowrealm_factory.catalog.licensing.require',side_effect=[None,PermissionError('expired after consent')]):
            with self.assertRaisesRegex(PermissionError,'expired after consent'):
                self.catalog.export_update('demo','1.0.0','1.1.0',target,backup,expected_sha256=self.new_sha,confirm=lambda _:True)
        self.assertFalse(target.exists());self.assertFalse(backup.exists())

    def test_destination_created_during_confirmation_is_never_removed_or_overwritten(self):
        output=self.root/'out'/'race-1.0.0-RELEASE.zip';output.parent.mkdir()
        def create_destination(_):
            output.write_bytes(b'owner file')
            return True
        with self.assertRaises(FileExistsError):
            self.catalog.export_release('demo','1.0.0',output,expected_sha256=self.old_sha,confirm=create_destination)
        self.assertEqual(output.read_bytes(),b'owner file')
