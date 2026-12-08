import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.onboarding import route
class Onboarding(unittest.TestCase):
    def test_local_no_github(self):
        self.assertEqual(route({'workspace_write':'VERIFIED'})['storage'],'local')
    def test_github_requires_opt_in(self):
        self.assertEqual(route({'github_write':'VERIFIED'})['storage'],'text')
    def test_github_unknown_fallback(self):
        self.assertEqual(route({'github_write':'REPORTED','archive_download':'VERIFIED'},github_opt_in=True)['storage'],'archive')
    def test_github_verified(self):
        self.assertEqual(route({'github_write':'VERIFIED'},github_opt_in=True)['storage'],'github')
    def test_text_only(self):
        result=route({},'gui');self.assertEqual(result['interface'],'native');self.assertFalse(result['can_export_files']);self.assertTrue(result['preference_fallback'])
    def test_gui(self):
        self.assertEqual(route({'gui':'VERIFIED'},'gui')['interface'],'gui')
    def test_unknown_not_verified(self):
        self.assertFalse(route({'network':'REPORTED','script_execution':'UNKNOWN'})['can_research_live'])
    def test_invalid(self):
        with self.assertRaises(ValueError):route({'network':'yes'})
