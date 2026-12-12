"""Explicit cross-host workspace selection without implicit cwd discovery."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from snowrealm_factory import core_cli


class WorkspaceSelection(unittest.TestCase):
    def test_shared_workspace_from_unrelated_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=root/'a'; a.mkdir()
            b=root/'b'; b.mkdir()
            shared=root/'shared'
            env=dict(os.environ, SRF_WORKSPACE=str(shared))
            # Preserve source imports when running from outside the checkout.
            env['PYTHONPATH']=str(Path(core_cli.__file__).resolve().parents[1])
            def call(cwd, *args, environment=env):
                return subprocess.run([sys.executable,'-c',
                    'from snowrealm_factory.core_cli import main; raise SystemExit(main())',
                    *args],cwd=cwd,env=environment,capture_output=True,text=True,timeout=60)
            result=call(a,'init','shared-job')
            self.assertEqual(result.returncode,0,result.stderr)
            result=call(b,'status','shared-job')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads(result.stdout)['result']['status'],'QUEUED')
            separate=root/'separate'
            result=call(b,'--workspace',str(separate),'init','other-job')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertTrue(separate.is_dir())
            for invalid in ('','relative-workspace'):
                result=call(a,'entitlements',environment=dict(env,SRF_WORKSPACE=invalid))
                self.assertEqual(result.returncode,2)
                self.assertFalse(json.loads(result.stdout)['ok'])
            self.assertFalse((a/'relative-workspace').exists())
