import importlib.util
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path

spec = importlib.util.spec_from_file_location('public_tree_audit', Path(__file__).resolve().parents[1]/'packaging/audit_public_tree.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PublicTreeAuditTests(unittest.TestCase):
    def audit(self, entries):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'snapshot.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                for name, raw in entries:
                    archive.writestr(name, raw)
            return module.audit(path)

    def test_reviewed_source(self):
        r = self.audit([('README.md','public'),('src/snowrealm_factory/example.py','pass'),('owner-tools/issue_license.py','pass')])
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(r['files'],3)

    def test_owner_inventory_is_explicitly_reviewed_but_tools_glob_is_not(self):
        self.assertEqual(self.audit([('tools/owner_acceptance_inventory.py', 'reviewed')])['status'], 'PASS')
        self.assertEqual(self.audit([('tools/community-skill-packager.html', '<html>offline</html>')])['status'], 'PASS')
        self.assertEqual(self.audit([('tools/unreviewed.py', 'new code')])['status'], 'BLOCK')

    def test_only_beginner_discovery_fixture_is_explicitly_reviewed(self):
        self.assertEqual(self.audit([('tests/fixtures/beginner-discovery-cases.json', '{}')])['status'], 'PASS')
        self.assertEqual(self.audit([('tests/fixtures/unreviewed.json', '{}')])['status'], 'BLOCK')

    def test_reject_unreviewed_material(self):
        for name in ('.env','src/snowrealm_factory/issuer-public.pem','licenses/license.json','docs/customer.csv','workspace/db.sqlite','packaging/private.zip'):
            with self.subTest(name=name):
                r = self.audit([(name,'synthetic')])
                self.assertEqual(r['status'],'BLOCK')
                self.assertNotIn(name,str(r))

    def test_redacted_credential(self):
        token = 'ghp_' + 'A'*36
        r = self.audit([('README.md','public\n'+token)])
        self.assertEqual(r['status'],'BLOCK')
        self.assertEqual(r['findings'],[{'code':'POSSIBLE_CREDENTIAL','path':'README.md','line':2}])
        self.assertNotIn(token,str(r))

    def test_unsafe_paths_and_case_collision(self):
        for name in ('../README.md','/README.md','docs/../README.md','docs\\readme.md'):
            self.assertEqual(self.audit([(name,'x')])['status'],'BLOCK')
        self.assertEqual(self.audit([('docs/A.md','x'),('docs/a.md','y')])['status'],'BLOCK')

    def test_reject_symlink(self):
        info=zipfile.ZipInfo('README.md');info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
        self.assertEqual(self.audit([(info,'outside')])['status'],'BLOCK')

    def test_non_text_oversize_empty(self):
        for entries in ([('README.md',b'\xff')],[('README.md',b'\x00')],[('README.md',b'a'*(module.MAX_FILE+1))],[]):
            self.assertEqual(self.audit(entries)['status'],'BLOCK')

    def test_specific_public_report_only(self):
        self.assertEqual(self.audit([("docs/evidence/P07-public-baseline.json", "{}")])["status"], "PASS")
        self.assertEqual(self.audit([("docs/evidence/customer.json", "{}")])["status"], "BLOCK")
        self.assertEqual(self.audit([("docs/evidence/P07-public-baseline.json", "ghp_"+"A"*36)])["status"], "BLOCK")
