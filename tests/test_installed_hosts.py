import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from snowrealm_factory.host_manager import manage, HOSTS, NAME, LEGACY_ENTRY, ENTRY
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
        self.assertEqual(len(req('tools/list')['result']['tools']),4)
        self.assertIn('content',req('tools/call',{'name':'language_options'})['result'])
        self.assertIn('error',req('tools/call',{'name':'release'}))
        self.assertIsNone(dispatch({'jsonrpc':'2.0','method':'notifications/initialized'}))

    def test_known_migration_and_unknown_refusal(self):
        for host,folder in HOSTS.items():
            with tempfile.TemporaryDirectory() as tmp:
                home=Path(tmp)
                manage('add',host,home=home,approved=True)
                target=home/folder/'skills'/NAME
                def put(entry):
                    raw=entry.encode()
                    (target/'SKILL.md').write_bytes(raw)
                    (target/'srf-managed.json').write_text(json.dumps({
                        'protocol':'SRF-MANAGED/1','sha256':hashlib.sha256(raw).hexdigest()}))
                put('unrecognized entry')
                with self.assertRaises(ValueError):
                    manage('update',host,home=home,approved=True)
                self.assertEqual((target/'SKILL.md').read_text(),'unrecognized entry')
                put(LEGACY_ENTRY)
                result=manage('update',host,home=home,approved=True)
                self.assertEqual((target/'SKILL.md').read_bytes(),ENTRY.encode())
                self.assertEqual((Path(result['backup'])/'SKILL.md').read_bytes(),LEGACY_ENTRY.encode())
                result=manage('remove',host,home=home,approved=True)
                self.assertEqual((Path(result['backup'])/'SKILL.md').read_bytes(),ENTRY.encode())

    def test_mcp_shared_workspace(self):
        from snowrealm_factory.job_store import JobStore
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as other:
            JobStore(tmp).create('shared-job')
            JobStore(other).create('other-job')
            request={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'job_status','arguments':{'job':'shared-job'}}}
            result=dispatch(request,workspace=tmp)
            self.assertEqual(json.loads(result['result']['content'][0]['text'])['status'],'QUEUED')
            self.assertIn('error',dispatch(request,workspace=other))
            self.assertIn('error',dispatch(request))
            request['params']['arguments']['job']='../other-job'
            self.assertIn('error',dispatch(request,workspace=tmp))

    def test_provider_registration(self):
        from snowrealm_factory.mcp_registration import plan, register
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def find(name): return str(root/(name+'.exe'))
            calls=[]
            def runner(args,**kwargs):
                calls.append((args,kwargs))
                return SimpleNamespace(returncode=0)
            for host in ('codex','claude-code'):
                with self.assertRaises(ValueError): register(host,'add',root,find=find,runner=runner)
                self.assertTrue(register(host,'add',root,approved=True,find=find,runner=runner)['ok'])
                self.assertEqual(calls[-1][0][-3:],['--workspace',str(root.resolve()),'mcp'])
                self.assertTrue(register(host,'remove',approved=True,find=find,runner=runner)['ok'])
                self.assertTrue(register(host,'list',find=find,runner=runner)['ok'])
            self.assertEqual(len(calls),6)
            with self.assertRaises(ValueError): plan('codex','add','relative',find=find)
            with self.assertRaises(ValueError): plan('codex','list',find=lambda _:None)
