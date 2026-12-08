import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from snowrealm_factory.bootstrap import probe, preferences, save_preferences, load_preferences, setup, initialize

class BootstrapTests(unittest.TestCase):
    def test_probe(self):
        with tempfile.TemporaryDirectory() as d:
            p = probe(d)['capabilities']
            self.assertEqual(p['workspace_read'], 'VERIFIED')
            self.assertEqual(p['workspace_write'], 'VERIFIED')
            self.assertEqual(p['script_execution'], 'VERIFIED')
            self.assertEqual(p['network'], 'UNKNOWN')
            self.assertEqual(list(Path(d).iterdir()), [])
    def test_missing_workspace(self):
        with tempfile.TemporaryDirectory() as d:
            p = probe(Path(d)/'missing')['capabilities']
            self.assertEqual(p['workspace_write'], 'UNAVAILABLE')
    def test_defaults(self):
        self.assertFalse(preferences()['allow_paid_api'])
        self.assertFalse(preferences()['github_opt_in'])
    def test_strict_consent(self):
        with self.assertRaises(ValueError): preferences({'github_opt_in':'false'})
    def test_unknown_preference(self):
        with self.assertRaises(ValueError): preferences({'token':'secret'})
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'profile.json'
            self.assertEqual(load_preferences(path),preferences())
            saved=save_preferences(path,{'language':'en','interface':'cli'})
            self.assertEqual(load_preferences(path),saved)
            self.assertNotIn('capabilities',saved)
    def test_host_claim_not_proof(self):
        with tempfile.TemporaryDirectory() as d:
            s=setup(d,{'github_opt_in':True},{'github_write':'VERIFIED'})
            self.assertEqual(s['runtime']['capabilities']['github_write'],'REPORTED')
            self.assertEqual(s['route']['storage'],'local')
    def test_bad_report(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): setup(d,reports={'workspace_write':'VERIFIED'})
    def test_cli_preference(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(setup(d,{'interface':'cli'})['route']['interface'],'cli')

    def test_profiles_separate_and_refresh(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); profiles=root/'profiles'
            initialize(root,profiles,{'language':'en'}, {'network':'REPORTED'})
            self.assertTrue((profiles/'runtime.json').exists())
            self.assertEqual(load_preferences(profiles/'preferences.json')['language'],'en')
            fresh=initialize(root,profiles)
            self.assertEqual(fresh['runtime']['capabilities']['network'],'UNKNOWN')
            self.assertEqual(fresh['preferences']['language'],'en')
