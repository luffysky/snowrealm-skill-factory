import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('host_kit', ROOT / 'packaging/build_host_kit.py')
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


class HostKitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def build(self, name='one', **kwargs):
        return kit.build('chatgpt', self.root / (name + '-DEVELOPMENT.zip'), **kwargs)

    def test_file_kit_manifest(self):
        r = self.build()
        with zipfile.ZipFile(self.root / 'one-DEVELOPMENT.zip') as archive:
            m = json.loads(archive.read('manifest.json'))
            self.assertEqual(set(archive.namelist()), set(m['files']) | {'manifest.json'})
            self.assertIn('SKILL.md', m['files'])
            self.assertIn('docs/PRODUCT-MODULES.md', m['files'])
            self.assertIn('docs/HOST-DELIVERY.md',m['files'])
            self.assertIn('docs/COMMERCIAL-DOSSIER.md',m['files'])
            self.assertIn('src/snowrealm_factory/discovery.py',m['files'])
            self.assertIn('src/snowrealm_factory/engineering.py',m['files'])
            self.assertIn('src/snowrealm_factory/production_modes.py',m['files'])
            self.assertIn('src/snowrealm_factory/test_capture.py',m['files'])
            self.assertIn('src/snowrealm_factory/rights_review.py',m['files'])
            self.assertIn('src/snowrealm_factory/product_locales.py',m['files'])
            self.assertIn('docs/PRODUCT-MODES.md',m['files'])
            self.assertIn('docs/ENGINEERING-CONTRACT.md',m['files'])
            self.assertIn('src/snowrealm_factory/host_profiles.py',m['files'])
            self.assertEqual(json.loads(archive.read('host-profile.json'))['host_acceptance'],'NOT_RUN')
            self.assertIn('src/snowrealm_factory/core_cli.py', m['files'])
            self.assertIn('packaging/requirements-runtime-linux-py313.lock', m['files'])
            self.assertIn('packaging/requirements-runtime.lock', m['files'])
            self.assertIn('packaging/requirements-build-backend.lock', m['files'])
            for n, entry in m['files'].items():
                self.assertEqual(hashlib.sha256(archive.read(n)).hexdigest(), entry['sha256'])
            self.assertFalse(any(n.endswith('.pem') or n.startswith(('owner-tools/', 'tests/', 'docs/evidence/')) for n in m['files']))
        self.assertFalse(r['release_authorized'])
        self.assertEqual(r['host_acceptance'], 'NOT_RUN')

    def test_text_kit(self):
        self.build(mode='text')
        with zipfile.ZipFile(self.root / 'one-DEVELOPMENT.zip') as archive:
            self.assertFalse(any(n.startswith('src/') for n in archive.namelist()))
            self.assertIn('Before probing tools', archive.read('SKILL.md').decode())
            self.assertIn('Reference: SKILL.md', archive.read('START-TEXT.md').decode())
            self.assertNotIn('## Reference: docs/', archive.read('START-TEXT.md').decode())
            self.assertIn('docs/TOKEN-EFFICIENCY.md', archive.namelist())
            self.assertIn('docs/PRODUCT-MODULES.md', archive.namelist())
            self.assertLess(len(archive.read('START-TEXT.md')), 7168)

    def test_reproducible(self):
        self.assertEqual(self.build()['archive_sha256'], self.build('two')['archive_sha256'])

    def test_no_overwrite(self):
        self.build()
        self.assertRaises(FileExistsError, self.build)

    def test_bad_host_or_label(self):
        self.assertRaises(ValueError, kit.build, 'unknown', self.root / 'bad-DEVELOPMENT.zip')
        self.assertRaises(ValueError, kit.build, 'chatgpt', self.root / 'bad.zip')

    def test_symlink_source(self):
        (self.root / 'SKILL.md').symlink_to(ROOT / 'SKILL.md')
        with self.assertRaises(ValueError):
            kit.build('chatgpt', self.root.parent / 'unsafe-DEVELOPMENT.zip', root=self.root)

    def test_compact_router_and_gates(self):
        entry = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        self.assertLessEqual(len(entry.encode('utf-8')), 6144)
        for phrase in ('Default ECO', 'UNKNOWN', 'scope approval', 'independent reviewer attestation', 'owner approval', 'PASS only for observed results'):
            self.assertIn(phrase, entry)
        for doc in kit.DOCS:
            self.assertTrue((ROOT / 'docs' / (doc + '.md')).is_file())

    def test_all_targets_share_capability_contract(self):
        from snowrealm_factory.host_adapter import HOSTS, launch
        self.assertEqual(set(HOSTS), kit.HOSTS)
        for host in sorted(kit.HOSTS):
            with self.subTest(host=host):
                calls = []
                first = launch(host, locale_hint='ja', probes={'network': lambda: calls.append(1) or True})
                self.assertEqual(first['step'], 'SELECT_LANGUAGE')
                self.assertEqual(calls, [])
                state = launch(host, confirmed_language='ja', reports={'network':'VERIFIED','github_write':'VERIFIED'})
                self.assertEqual(state['storage'], 'text')
                self.assertFalse(state['can_research_live'])
                self.assertFalse(state['production_authorized'])
                self.assertEqual(state['host_acceptance'], 'NOT_RUN')
                for mode in ('files','text'):
                    output = self.root / f'{host}-{mode}-DEVELOPMENT.zip'
                    r = kit.build(host, output, mode=mode)
                    self.assertEqual(r['host'], host)
                    self.assertEqual(r['mode'], mode)
                    self.assertFalse(r['release_authorized'])
                    with zipfile.ZipFile(output) as archive:
                        self.assertIsNone(archive.testzip())
                        self.assertEqual(archive.read('SKILL.md'), (ROOT/'SKILL.md').read_bytes())
                        self.assertEqual('src/snowrealm_factory/core_cli.py' in archive.namelist(), mode=='files')


class UserScopePlacementTests(unittest.TestCase):
    def test_create_only_and_consent(self):
        for host,folder in [('codex','.agents'),('claude-code','.claude')]:
            with tempfile.TemporaryDirectory() as tmp:
                home=Path(tmp)
                with self.assertRaises(PermissionError):
                    kit.install_project(host,home,confirm=lambda _:False,user_scope=True)
                self.assertFalse((home/folder).exists())
                result=kit.install_project(host,home,confirm=lambda p:p['scope']=='user',user_scope=True)
                target=home/folder/'skills'/kit.NAME
                self.assertTrue((target/'SKILL.md').is_file())
                self.assertEqual(result['host_acceptance'],'NOT_RUN')
                with self.assertRaises(FileExistsError):
                    kit.install_project(host,home,confirm=lambda _:True,user_scope=True)
    def test_unsupported_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                kit.install_project('gemini-cli',Path(tmp),confirm=lambda _:True,user_scope=True)
