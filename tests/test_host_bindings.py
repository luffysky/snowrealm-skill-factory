import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.host_probes import HostBindings, PUBLIC_FIXTURE_URL, LIMIT

FIXTURE = b'# snowrealm-skill-factory\nUniversal AI Skill Product Factory\n'


class HostBindingTests(unittest.TestCase):
    def test_bound_operations_and_scope(self):
        calls = []
        def fetch(url, limit):
            calls.append('network')
            self.assertEqual((url, limit), (PUBLIC_FIXTURE_URL, LIMIT))
            return FIXTURE
        def transfer(name, raw):
            calls.append('archive')
            self.assertEqual(name, 'srf-capability-probe.zip')
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                self.assertEqual(z.namelist(), ['probe.txt'])
                self.assertRegex(z.read('probe.txt').decode(), r'^[a-f0-9]{32}$')
            return raw
        def exchange(req):
            calls.append('mcp')
            self.assertEqual(req['method'], 'ping')
            return dict(jsonrpc='2.0', id=req['id'], result={})
        def repository(name):
            calls.append('github')
            return dict(repository_full_name=name, visibility='private', permissions={'push':True})
        b = HostBindings(fetch, transfer, exchange, repository, 'owner/private')
        self.assertEqual(launch('other', bindings=b)['step'], 'SELECT_LANGUAGE')
        self.assertEqual(calls, [])
        result = launch('other', confirmed_language='en', bindings=b)
        self.assertEqual(calls, ['network','archive','mcp'])
        self.assertEqual(result['skipped_probes'], ['github_write'])
        self.assertEqual(result['storage'], 'archive')
        self.assertEqual(result['probe_scope']['archive_download'], 'SYNTHETIC_ARCHIVE_READBACK_ONLY')
        result = launch('other', confirmed_language='en', bindings=b, github_opt_in=True)
        self.assertEqual(result['capabilities']['github_write'], 'REPORTED')
        self.assertEqual(result['storage'], 'archive')
        self.assertFalse(result['production_authorized'])
        self.assertEqual(result['host_acceptance'], 'NOT_RUN')

    def test_real_local_archive_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            def transfer(name, raw):
                p = Path(tmp)/name
                p.write_bytes(raw)
                return p.read_bytes()
            r = launch('other', confirmed_language='en', bindings=HostBindings(transfer=transfer))
            self.assertEqual(r['capabilities']['archive_download'], 'VERIFIED')
            self.assertEqual(r['capabilities']['network'], 'UNKNOWN')

    def test_invalid_binding_never_calls_any_transport(self):
        calls=[]
        fetch=lambda *a: calls.append(1)
        for b in ({'fetch':fetch}, HostBindings(fetch=fetch, exchange='ping'),
                  HostBindings(fetch=fetch, repository='owner/repo'),
                  HostBindings(fetch=fetch, read_repository=fetch, repository='https://bad')):
            with self.subTest(b=b), self.assertRaises(ValueError):
                launch('other', confirmed_language='en', bindings=b)
        for kw in ({'operations':{}}, {'probes':{'network':fetch}}, {'reports':{'bad':'VERIFIED'}}):
            with self.assertRaises(ValueError):
                launch('other', confirmed_language='en', bindings=HostBindings(fetch=fetch), **kw)
        self.assertEqual(calls, [])

    def test_absent_and_failed_bindings_not_promoted(self):
        def error(*args):
            raise OSError('private transport detail')
        b=HostBindings(fetch=error, transfer=lambda *a:b'wrong', exchange=lambda r:{'id':'wrong'})
        r=launch('other',confirmed_language='en',bindings=b,reports={'github_write':'VERIFIED'})
        for name in ('network','archive_download','mcp'):
            self.assertEqual(r['capabilities'][name],'UNKNOWN')
        self.assertEqual(r['capabilities']['github_write'],'REPORTED')
        self.assertEqual(r['storage'],'text')
        self.assertNotIn('private transport detail',str(r))

    def test_public_repo_never_promoted_or_written(self):
        calls=[]
        def read(name):
            calls.append(name)
            return dict(repository_full_name=name,visibility='public',permissions={'push':True})
        r=launch('other',confirmed_language='en',bindings=HostBindings(read_repository=read,repository='owner/public'),github_opt_in=True)
        self.assertEqual(calls,['owner/public'])
        self.assertEqual(r['capabilities']['github_write'],'UNAVAILABLE')
        self.assertEqual(r['storage'],'text')
