import tempfile
import unittest
from pathlib import Path
from snowrealm_factory.host_manager import manage, HOSTS, NAME
from snowrealm_factory.mcp_stdio import dispatch

class InstalledHostTests(unittest.TestCase):
    def test_lifecycle(self):
        for host,folder in HOSTS.items():
            with tempfile.TemporaryDirectory() as tmp:
                home=Path(tmp)
                with self.assertRaises(ValueError): manage('add',host,home=home)
                self.assertFalse((home/folder).exists())
                self.assertTrue(manage('add',host,home=home,approved=True)['changed'])
                self.assertFalse(manage('add',host,home=home,approved=True)['changed'])
                self.assertFalse(manage('update',host,home=home,approved=True)['changed'])
                p=home/folder/'skills'/NAME/'SKILL.md'
                original=p.read_bytes()
                p.write_text('modified')
                with self.assertRaises(ValueError): manage('remove',host,home=home,approved=True)
                p.write_bytes(original)
                self.assertTrue(manage('remove',host,home=home,approved=True)['changed'])
                self.assertFalse(p.exists())
    def test_mcp(self):
        def req(method,params=None):
            return dispatch({'jsonrpc':'2.0','id':1,'method':method,'params':params or {}})
        self.assertIn('serverInfo',req('initialize')['result'])
        self.assertEqual(len(req('tools/list')['result']['tools']),3)
        self.assertIn('content',req('tools/call',{'name':'language_options'})['result'])
        self.assertIn('error',req('tools/call',{'name':'release'}))
        self.assertIsNone(dispatch({'jsonrpc':'2.0','method':'notifications/initialized'}))
