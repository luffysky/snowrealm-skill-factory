"""Host delivery structure and actual safe project placement tests.

A candidate archive and filesystem placement never imply provider activation.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from snowrealm_factory.core_cli import main
from snowrealm_factory.host_profiles import profile,compatibility,text_entry,NAME,PROJECT_DIRS,UPLOADS
from snowrealm_factory.host_adapter import HOSTS
from snowrealm_factory.locales import LANGUAGES

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('host_native_kit',ROOT/'packaging/build_host_kit.py')
kit=importlib.util.module_from_spec(spec);spec.loader.exec_module(kit)


class HostDeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
    def test_all_host_profiles_never_assert_access(self):
        self.assertEqual({r['host'] for r in compatibility()},set(HOSTS))
        for host in HOSTS:
            p=profile(host)
            self.assertFalse(p['automatic_install']);self.assertFalse(p['automatic_upload'])
            for key in ('installation_status','trigger_status','script_status','output_status','host_acceptance'):
                self.assertEqual(p[key],'NOT_RUN')
        self.assertEqual(profile('codex')['project_parent'],'.agents/skills')
        self.assertEqual(profile('claude-code')['project_parent'],'.claude/skills')
        self.assertEqual(profile('workbuddy')['upload_layout'],'ROOT_SKILL_CANDIDATE')
        with self.assertRaises(ValueError):profile('unknown')
    def test_native_candidates_exact_bytes_and_format(self):
        common=(ROOT/'SKILL.md').read_bytes()
        for host in sorted(set(PROJECT_DIRS)|set(UPLOADS)):
            out=self.root/(host+'-DEVELOPMENT.zip')
            report=kit.build_native(host,out)
            prefix=NAME+'/' if host=='claude' or host in PROJECT_DIRS else ''
            self.assertEqual(report['host_acceptance'],'NOT_RUN')
            self.assertFalse(report['release_authorized'])
            with zipfile.ZipFile(out) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(z.read(prefix+'SKILL.md'),common)
                manifest=json.loads(z.read(prefix+'manifest.json'))
                self.assertEqual(set(z.namelist()),{prefix+n for n in manifest['files']}|{prefix+'manifest.json'})
                for n,record in manifest['files'].items():
                    raw=z.read(prefix+n)
                    self.assertEqual(record,{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
                    self.assertFalse(n.startswith(('owner-tools/','tests/','docs/evidence/')))
                self.assertEqual(prefix+'src/snowrealm_factory/core_cli.py' in z.namelist(),host in PROJECT_DIRS)
                self.assertFalse(any(n.endswith('.pem') for n in z.namelist()))
            again=self.root/(host+'-again-DEVELOPMENT.zip')
            self.assertEqual(kit.build_native(host,again)['archive_sha256'],report['archive_sha256'])
            with self.assertRaises(FileExistsError):kit.build_native(host,out)
    def test_project_install_consent_and_real_bytes(self):
        for host,parent in PROJECT_DIRS.items():
            project=self.root/host;project.mkdir()
            destination=project/parent/NAME
            with self.assertRaises(PermissionError):kit.install_project(host,project,confirm=lambda _:False)
            self.assertFalse(destination.exists())
            proposed=[]
            result=kit.install_project(host,project,confirm=lambda p:proposed.append(p) or True)
            self.assertEqual(result['destination'],str(destination.resolve()))
            self.assertEqual(result['installation_status'],'FILES_PLACED')
            self.assertEqual(result['host_acceptance'],'NOT_RUN')
            self.assertEqual(len(proposed),1)
            self.assertEqual((destination/'SKILL.md').read_bytes(),(ROOT/'SKILL.md').read_bytes())
            manifest=json.loads((destination/'manifest.json').read_text(encoding='utf-8'))
            for name,record in manifest['files'].items():
                self.assertEqual(hashlib.sha256((destination/name).read_bytes()).hexdigest(),record['sha256'])
            before=(destination/'SKILL.md').read_bytes()
            with self.assertRaises(FileExistsError):kit.install_project(host,project,confirm=lambda _:True)
            self.assertEqual((destination/'SKILL.md').read_bytes(),before)
    def test_project_destination_changed_at_confirmation(self):
        project=self.root/'project';project.mkdir()
        target=project/'.agents/skills'/NAME
        def replace(_):
            target.mkdir(parents=True);(target/'user.txt').write_text('preserve');return True
        with self.assertRaises(FileExistsError):kit.install_project('codex',project,confirm=replace)
        self.assertEqual((target/'user.txt').read_text(),'preserve')
        self.assertFalse((target/'SKILL.md').exists())
    def test_install_unsafe_target_and_unsupported_format(self):
        project=self.root/'project';project.mkdir();outside=self.root/'outside';outside.mkdir()
        # A regular file in a project-parent position is always rejected.
        (project/'.agents').write_text('not a directory')
        with self.assertRaises(ValueError):kit.install_project('codex',project,confirm=lambda _:True)
        with self.assertRaises(ValueError):kit.install_project('chatgpt',outside,confirm=lambda _:True)
        with self.assertRaises(ValueError):kit.build_native('deepseek',self.root/'deepseek-DEVELOPMENT.zip')
        self.assertFalse((self.root/'deepseek-DEVELOPMENT.zip').exists())
        self.assertEqual(list(outside.iterdir()),[])
    def test_pure_text_all_locales_no_tools_or_job(self):
        with patch('socket.socket.connect',side_effect=AssertionError('no network')),patch('subprocess.run',side_effect=AssertionError('no script')):
            self.assertEqual(text_entry(hint='ar')['step'],'SELECT_LANGUAGE')
            for language in LANGUAGES:
                p=text_entry(language,module='competitor',interaction='expert')
                self.assertEqual(p['route']['module'],'competitor')
                self.assertEqual(p['presentation'],'text')
                self.assertFalse(p['production_authorized']);self.assertFalse(p['release_authorized'])
                for key in ('file_creation','script_execution','live_research','persistence','archive_download','host_acceptance'):
                    self.assertEqual(p[key],'NOT_RUN')
            r=text_entry('zh-TW',message='我什麼都不會')
            self.assertTrue(r['profile']['market_first_available'])
            self.assertEqual(r['profile']['ability_verification'],'NOT_RUN')
        self.assertEqual(list(self.root.iterdir()),[])
    def test_cli_profile_matrix_and_text(self):
        def call(*args):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):rc=main(['--workspace',str(self.root),*args])
            self.assertEqual(rc,0);return json.loads(out.getvalue())
        self.assertEqual(call('host-profile','chatgpt'),profile('chatgpt'))
        self.assertEqual(call('host-matrix')['hosts'],compatibility())
        self.assertEqual(call('host-text','--language','ar','--module','pricing'),text_entry('ar',module='pricing'))
