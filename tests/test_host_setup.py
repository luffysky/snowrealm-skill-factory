import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from snowrealm_factory.host_setup import negotiate, first_run

class HostSetupTests(unittest.TestCase):
    def test_no_tools(self):
        p=first_run(negotiate())
        self.assertEqual((p['mode'],p['storage'],p['interaction']),('DISCOVER','text','text'))
        self.assertEqual(p['step'],'DISCOVERY_INTERVIEW')
        self.assertFalse(p['discovery_interview']['research_allowed'])
        self.assertEqual(p['discovery_interview']['prior_context'],'UNCONFIRMED_UNTIL_USER_CONFIRMS')
        self.assertEqual(len(p['limitations']),3)
        self.assertFalse(p['requires_installation'])
    def test_explicit_module_bypasses_beginner_interview(self):
        p=first_run(negotiate(),requested_module='market-research')
        self.assertEqual(p['step'],'REVIEW_MODULE_SCOPE')
        self.assertFalse(p['discovery_interview']['required'])
        self.assertTrue(p['discovery_interview']['research_allowed'])
    def test_untrusted_claim(self):
        p=first_run(negotiate({'github_write':'VERIFIED'}),github_opt_in=True)
        self.assertEqual(p['storage'],'text')
    def test_local(self):
        p=first_run(negotiate(verified_probes={'workspace_write':lambda:True}),idea=' report ')
        self.assertEqual((p['storage'],p['mode'],p['idea']),('local','CREATE','report'))
    def test_archive_only(self):
        p=first_run(negotiate(verified_probes={'archive_download':lambda:True}))
        self.assertEqual(p['storage'],'archive');self.assertTrue(p['can_download_archive'])
    def test_no_cli(self):
        self.assertEqual(first_run(negotiate(),preference='cli')['interface'],'native')
    def test_github_optin(self):
        c=negotiate(verified_probes={'github_write':lambda:True})
        self.assertEqual(first_run(c)['storage'],'text')
        self.assertEqual(first_run(c,github_opt_in=True)['storage'],'github')
        self.assertFalse(first_run(c,github_opt_in=True)['can_download_archive'])
    def test_probe_outcomes(self):
        def fail(): raise OSError('denied')
        c=negotiate(verified_probes={'network':fail,'mcp':lambda:False,'gui':lambda:1})
        self.assertEqual([c[k] for k in ['network','mcp','gui']],['UNKNOWN','UNAVAILABLE','UNKNOWN'])
    def test_native_forms(self):
        p=first_run(negotiate(verified_probes={'native_forms':lambda:True}),language='en')
        self.assertEqual(p['interaction'],'native_forms');self.assertEqual(p['next_action'],'Start guided opportunity interview')
    def test_invalid(self):
        with self.assertRaises(ValueError): negotiate({'fake':'VERIFIED'})
        with self.assertRaises(ValueError): first_run({},github_opt_in='false')
        with self.assertRaises(ValueError): first_run({},language='xx')
