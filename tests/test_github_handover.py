import unittest
from unittest.mock import patch
from snowrealm_factory.github_handover import create_handover

SHA = 'a' * 40
class Adapter:
    def __init__(self):
        self.info = {'repository_full_name':'owner/repo','visibility':'private','permissions':{'push':True}}
        self.branches = {}
    def repository(self, name): return self.info
    def resolve_commit(self, name, sha): return SHA
    def create_branch(self, name, branch, sha): self.branches[branch] = sha
    def branch_head(self, name, branch): return self.branches[branch]

class GitHubHandoverTests(unittest.TestCase):
    def setUp(self):
        self.a=Adapter()
        p=patch('snowrealm_factory.github_handover.licensing.require');p.start();self.addCleanup(p.stop)
    def call(self, **kw):
        args=dict(repository='owner/repo',commit=SHA,confirm=lambda _:True)|kw
        return create_handover(self.a,**args)
    def test_success(self):
        r=self.call();self.assertEqual(self.a.branches[r['branch']],SHA);self.assertFalse(r['production_authorized'])
    def test_public(self):
        self.a.info['visibility']='public';self.assertRaises(PermissionError,self.call);self.assertFalse(self.a.branches)
    def test_no_permission(self):
        self.a.info['permissions']['push']=False;self.assertRaises(PermissionError,self.call)
    def test_no_consent(self):
        self.assertRaises(PermissionError,self.call,confirm=lambda _:False);self.assertFalse(self.a.branches)
    def test_invalid_ref(self): self.assertRaises(ValueError,self.call,commit='main')
    def test_wrong_commit(self): self.assertRaises(ValueError,self.call,commit='b'*40)
    def test_changed_access(self):
        def confirm(_):self.a.info['visibility']='public';return True
        self.assertRaises(PermissionError,self.call,confirm=confirm);self.assertFalse(self.a.branches)
    def test_wrong_head(self):
        self.a.branch_head=lambda *a:'b'*40
        self.assertRaises(ValueError,self.call)
    def test_wrong_destination(self): self.assertRaises(PermissionError,self.call,repository='other/repo')
