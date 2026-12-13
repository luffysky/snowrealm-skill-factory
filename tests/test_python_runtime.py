import json
from types import SimpleNamespace
import unittest
from snowrealm_factory.python_runtime import diagnose

class PythonRuntimeTests(unittest.TestCase):
    def test_diagnostics(self):
        def run(version,missing=()):
            return lambda *a,**k:SimpleNamespace(returncode=0,stdout=json.dumps({'version':version,'missing':list(missing)}))
        for source,version,missing,expected in [
            ('PATH',[3,10,0],[],'PYTHON_READY'),
            ('PATH',[3,15,0],[],'PYTHON_READY'),
            ('STANDARD_LOCATION',[3,14,0],[],'PYTHON_PATH_MISSING'),
            ('PATH',[3,9,9],[],'PYTHON_VERSION_UNSUPPORTED'),
            ('PATH',[3,12,0],['cryptography'],'PYTHON_DEPENDENCY_MISSING')]:
            self.assertEqual(diagnose(entries=[('/python',source,())],runner=run(version,missing),frozen=False)['status'],expected)
        self.assertEqual(diagnose(entries=[],frozen=False)['status'],'PYTHON_NOT_FOUND')
        self.assertEqual(diagnose(entries=[],frozen=True)['status'],'PYTHON_NOT_REQUIRED')
    def test_permission_and_failure(self):
        def denied(*a,**k):raise PermissionError()
        self.assertEqual(diagnose(entries=[('/python','PATH',())],runner=denied,frozen=False)['status'],'PYTHON_PERMISSION_DENIED')
        self.assertEqual(diagnose(entries=[('/python','PATH',())],runner=lambda *a,**k:SimpleNamespace(returncode=1,stdout=''),frozen=False)['status'],'PYTHON_EXECUTION_FAILED')
