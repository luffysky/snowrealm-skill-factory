import hashlib
import tempfile
import unittest
from pathlib import Path
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.host_probes import network_read, archive_roundtrip, mcp_ping, github_permission


class OperationProbeTests(unittest.TestCase):
    def test_archive_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            def transfer(name, data):
                path = Path(tmp)/name
                path.write_bytes(data)
                return path.read_bytes()
            self.assertIs(archive_roundtrip(transfer), True)
            self.assertIsNone(archive_roundtrip(lambda n, data: b'wrong'))

    def test_network_digest(self):
        raw = b'public fixture'
        sha = hashlib.sha256(raw).hexdigest()
        self.assertIs(network_read(lambda url, limit: raw, 'https://example.org/probe', sha), True)
        self.assertIsNone(network_read(lambda url, limit: b'wrong', 'https://example.org/probe', sha))
        self.assertRaises(ValueError, network_read, lambda *a: raw, 'https://user:secret@example.org/probe', sha)

    def test_mcp_identity(self):
        self.assertIs(mcp_ping(lambda r: dict(jsonrpc='2.0', id=r['id'], result={})), True)
        self.assertIsNone(mcp_ping(lambda r: dict(jsonrpc='2.0', id='old', result={})))
        self.assertIsNone(mcp_ping(lambda r: dict(jsonrpc='2.0', id=r['id'], error={})))

    def test_github_is_not_write_proof(self):
        repo = 'owner/repo'
        info = dict(repository_full_name=repo, visibility='private', permissions={'push':True})
        self.assertEqual(github_permission(lambda _:info,repo),'REPORTED')
        self.assertEqual(github_permission(lambda _:info|{'visibility':'public'},repo),'UNAVAILABLE')
        self.assertEqual(github_permission(lambda _:info|{'repository_full_name':'other/repo'},repo),'UNKNOWN')
        self.assertEqual(github_permission(lambda _:info|{'permissions':{'push':False}},repo),'UNAVAILABLE')

    def test_launch_and_consent(self):
        calls=[]
        operations={'mcp':lambda:mcp_ping(lambda r: dict(jsonrpc='2.0',id=r['id'],result={})),
                    'github_write':lambda:calls.append(1) or 'REPORTED'}
        self.assertEqual(launch('other',operations=operations)['step'],'SELECT_LANGUAGE')
        result=launch('other',confirmed_language='en',operations=operations)
        self.assertEqual(calls,[]);self.assertEqual(result['capabilities']['mcp'],'VERIFIED')
        self.assertEqual(result['skipped_probes'],['github_write'])
        result=launch('other',confirmed_language='en',operations=operations,github_opt_in=True)
        self.assertEqual(calls,[1]);self.assertEqual(result['capabilities']['github_write'],'REPORTED')
        self.assertEqual(result['storage'],'text');self.assertFalse(result['production_authorized'])

    def test_failure_redacted_and_single_attempt(self):
        calls=[]
        def error():
            calls.append(1);raise OSError('private details')
        result=launch('other',confirmed_language='en',operations={'network':error})
        self.assertEqual(calls,[1]);self.assertEqual(result['capabilities']['network'],'UNKNOWN')
        self.assertNotIn('private details',str(result))

    def test_invalid_configuration_before_io(self):
        calls=[];op=lambda:calls.append(1) or True
        for kw in ({'operations':{'network':op,'bad':op}}, {'operations':{'network':op},'probes':{'network':op}}, {'operations':{'network':op},'reports':{'bad':'VERIFIED'}}, {'operations':{'network':op},'probes':{'bad':op}}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):launch('other',confirmed_language='en',**kw)
        self.assertEqual(calls,[])
