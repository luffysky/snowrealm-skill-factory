import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from snowrealm_factory.bootstrap import probe

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_builder', ROOT / 'packaging/build_native.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

class NativeBuildTests(unittest.TestCase):
    def test_native_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            for system in ('Windows','Darwin','Linux'):
                cmd = builder.command(tmp, system=system)
                self.assertIn('--onefile', cmd)
                self.assertIn(str(ROOT / 'packaging/cli_entry.py'), cmd)
                self.assertNotIn('issuer-public.pem', ' '.join(cmd))
    def test_unsupported_platform(self):
        with self.assertRaises(ValueError): builder.command('/tmp/out', system='other')
    def test_missing_builder(self):
        with patch.object(builder.importlib.util, 'find_spec', return_value=None):
            with self.assertRaises(RuntimeError): builder.build('/tmp/out')
    def test_frozen_probe(self):
        with tempfile.TemporaryDirectory() as tmp, patch('sys.frozen', True, create=True), patch('snowrealm_factory.bootstrap.subprocess.run') as run:
            caps = probe(tmp)['capabilities']
            self.assertEqual(caps['python'], 'UNKNOWN')
            self.assertEqual(caps['script_execution'], 'UNKNOWN')
            self.assertFalse(any('-I' in call.args[0] for call in run.call_args_list))
