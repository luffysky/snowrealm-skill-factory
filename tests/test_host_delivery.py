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
                entry=z.read(prefix+'SKILL.md')
                if host=='openclaw':
                    self.assertEqual(entry.splitlines()[3:],common.splitlines()[3:])
                    self.assertLessEqual(len(entry.splitlines()[2].removeprefix(b'description: ')),160)
                else:self.assertEqual(entry,common)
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
            self.assertEqual((destination/'SKILL.md').read_bytes(),kit._native_payload(host,ROOT)['SKILL.md'])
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
            self.assertEqual(r['profile']['answers'],{})
            self.assertEqual(len(r['profile']['unanswered_fields']),6)
            self.assertTrue(r['profile']['market_first_available'])
            self.assertEqual(r['profile']['ability_verification'],'NOT_RUN')
            self.assertEqual(r['step'],'DISCOVERY_INTERVIEW')
            self.assertFalse(r['discovery_interview']['research_allowed'])
        self.assertEqual(list(self.root.iterdir()),[])
    def test_cli_profile_matrix_and_text(self):
        def call(*args):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):rc=main(['--workspace',str(self.root),*args])
            self.assertEqual(rc,0);return json.loads(out.getvalue())
        self.assertEqual(call('host-profile','chatgpt'),profile('chatgpt'))
        self.assertEqual(call('host-matrix')['hosts'],compatibility())
        self.assertEqual(call('host-text','--language','ar','--module','pricing'),text_entry('ar',module='pricing'))

    def test_all_documented_project_paths(self):
        paths={'codex':'.agents/skills','claude-code':'.claude/skills','codebuddy':'.codebuddy/skills',
               'cursor':'.cursor/skills','gemini-cli':'.gemini/skills','opencode':'.opencode/skills',
               'openclaw':'skills','antigravity':'.agents/skills','copilot':'.github/skills','cline':'.cline/skills'}
        self.assertEqual(PROJECT_DIRS,paths)
        self.assertIn('LEGACY_UNVERIFIED',profile('cursor')['documentation_scope'])
        self.assertIn('eligible Business',profile('chatgpt')['installation_guidance'])
        for host in HOSTS:self.assertTrue(profile(host)['text_fallback_supported'])

    def test_stage_upload_real_folder_and_no_provider_claim(self):
        for host in UPLOADS:
            parent=self.root/host;parent.mkdir()
            with self.assertRaises(PermissionError):kit.stage_upload(host,parent,confirm=lambda _:False)
            self.assertFalse((parent/NAME).exists())
            r=kit.stage_upload(host,parent,confirm=lambda _:True)
            self.assertEqual(r['upload_status'],'NOT_RUN')
            self.assertEqual(r['host_acceptance'],'NOT_RUN')
            dest=parent/NAME
            expected=kit._native_payload(host,ROOT)
            self.assertEqual({p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()},set(expected))
            self.assertEqual({n:(dest/n).read_bytes() for n in expected},expected)
            self.assertFalse((dest/'src').exists())
            with self.assertRaises(FileExistsError):kit.stage_upload(host,parent,confirm=lambda _:True)
    def test_staging_declines_conflict_and_bad_manifest(self):
        parent=self.root/'stage';parent.mkdir()
        def conflict(_):
            (parent/NAME).mkdir();(parent/NAME/'user.txt').write_text('keep');return True
        with self.assertRaises(ValueError):kit.stage_upload('chatgpt',parent,confirm=conflict)
        self.assertEqual((parent/NAME/'user.txt').read_text(),'keep')
        files=kit._native_payload('workbuddy',ROOT)
        files['SKILL.md']+=b'altered'
        with self.assertRaises(ValueError):kit._validate_payload(files,'workbuddy')

    def test_portable_upload_standard_layout(self):
        for host in ('workbuddy','chatgpt','claude'):
            path=self.root/(host+'-portable-DEVELOPMENT.zip')
            result=kit.build_portable_upload(host,path)
            self.assertEqual(result['upload_status'],'NOT_RUN')
            self.assertFalse(result['release_authorized'])
            self.assertEqual(result['archive_layout'],'STANDARD_NAMED_FOLDER')
            with zipfile.ZipFile(path) as z:
                self.assertEqual(set(z.namelist()),{NAME+'/'+n for n in result['files']})
                self.assertNotIn(NAME+'/manifest.json',z.namelist())
                self.assertFalse(any('/src/' in n or '/tests/' in n for n in z.namelist()))
                for n,rec in result['files'].items():
                    raw=z.read(NAME+'/'+n);self.assertEqual(hashlib.sha256(raw).hexdigest(),rec['sha256'])
                entry=z.read(NAME+'/SKILL.md');common=(ROOT/'SKILL.md').read_bytes()
                if host=='workbuddy':self.assertEqual(entry.splitlines()[3:],common.splitlines()[3:])
                else:self.assertEqual(entry,common)
            second=self.root/(host+'-portable2-DEVELOPMENT.zip')
            self.assertEqual(kit.build_portable_upload(host,second)['archive_sha256'],result['archive_sha256'])
            with self.assertRaises(FileExistsError):kit.build_portable_upload(host,path)
        with self.assertRaises(ValueError):kit.build_portable_upload('deepseek',self.root/'bad-DEVELOPMENT.zip')
