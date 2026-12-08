import contextlib
import io
import json
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from snowrealm_factory.bootstrap import setup
from snowrealm_factory.core_cli import main
from snowrealm_factory.host_probes import (LIMIT, PUBLIC_FIXTURE_URL, fetch_public_fixture,
                                          public_network_probe)

FIXTURE = b'# snowrealm-skill-factory\nUniversal AI Skill Product Factory\n'


class PublicNetworkBindingTests(unittest.TestCase):
    def response(self, factory, status=200, body=FIXTURE):
        connection = factory.return_value
        response = MagicMock()
        response.status = status
        response.read.return_value = body
        connection.getresponse.return_value.__enter__.return_value = response
        return connection, response

    @patch('snowrealm_factory.host_probes.http.client.HTTPSConnection')
    def test_verified_read_tls_scope(self, factory):
        connection, response = self.response(factory)
        self.assertIs(public_network_probe(), True)
        self.assertEqual(factory.call_args.args, ('raw.githubusercontent.com',))
        self.assertEqual(factory.call_args.kwargs['timeout'], 5)
        self.assertEqual(factory.call_args.kwargs['port'], 443)
        self.assertTrue(factory.call_args.kwargs['context'].check_hostname)
        self.assertEqual(connection.request.call_args.args[0], 'GET')
        self.assertEqual(connection.request.call_args.args[1], '/luffysky/snowrealm-skill-factory/e5df54d4e160e5048d22f1d94c8ca94ca1eef71a/README.md')
        self.assertNotIn('Authorization', connection.request.call_args.kwargs['headers'])
        response.read.assert_called_once_with(LIMIT + 1)
        connection.close.assert_called_once()

    @patch('snowrealm_factory.host_probes.http.client.HTTPSConnection')
    def test_allowlist_before_connection(self, factory):
        for url, limit in [('https://127.0.0.1/private', LIMIT), (PUBLIC_FIXTURE_URL, LIMIT+1),
                           (PUBLIC_FIXTURE_URL, True), (PUBLIC_FIXTURE_URL+'?secret=1', LIMIT)]:
            with self.assertRaises(ValueError):
                fetch_public_fixture(url, limit)
        factory.assert_not_called()

    @patch('snowrealm_factory.host_probes.http.client.HTTPSConnection')
    def test_redirect_never_followed(self, factory):
        connection, response = self.response(factory, 302)
        self.assertIsNone(public_network_probe())
        connection.request.assert_called_once()
        response.read.assert_not_called()
        connection.close.assert_called_once()

    @patch('snowrealm_factory.host_probes.http.client.HTTPSConnection')
    def test_oversize_and_digest_mismatch(self, factory):
        for body in (b'x'*(LIMIT+1), b'not the fixture'):
            self.response(factory, body=body)
            self.assertIsNone(public_network_probe())

    @patch('snowrealm_factory.host_probes.public_network_probe', return_value=True)
    def test_default_off_and_explicit_opt_in(self, operation):
        with tempfile.TemporaryDirectory() as root:
            initial = setup(root)
            operation.assert_not_called()
            self.assertEqual(initial['runtime']['capabilities']['network'], 'UNKNOWN')
            result = setup(root, network_probe=True)
            operation.assert_called_once_with()
            self.assertEqual(result['runtime']['capabilities']['network'], 'VERIFIED')
            self.assertEqual(result['runtime']['probe_scope']['network'], 'PINNED_PUBLIC_HTTPS_FIXTURE_ONLY')
            self.assertTrue(result['route']['can_research_live'])
            self.assertFalse(result['route']['github_required'])
            for name in ('archive_download', 'mcp', 'github_write'):
                self.assertEqual(result['runtime']['capabilities'][name], 'UNKNOWN')

    @patch('snowrealm_factory.host_probes.public_network_probe', side_effect=OSError('private detail'))
    def test_failure_redacted_no_automatic_retry(self, operation):
        with tempfile.TemporaryDirectory() as root:
            result = setup(root, network_probe=True)
            operation.assert_called_once_with()
            self.assertEqual(result['runtime']['capabilities']['network'], 'UNKNOWN')
            self.assertFalse(result['route']['can_research_live'])
            self.assertNotIn('private detail', str(result))

    @patch('snowrealm_factory.host_probes.public_network_probe', return_value=True)
    def test_cli_doctor_and_env(self, operation):
        with tempfile.TemporaryDirectory() as root:
            for command in ('doctor', 'env'):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(main(['--workspace', root, command, '--network']), 0)
                self.assertEqual(json.loads(out.getvalue())['runtime']['capabilities']['network'], 'VERIFIED')
            self.assertEqual(operation.call_count, 2)

    @patch('snowrealm_factory.host_probes.public_network_probe')
    def test_invalid_flag_no_network(self, operation):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(ValueError):
                setup(root, network_probe='yes')
        operation.assert_not_called()
