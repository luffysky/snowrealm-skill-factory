import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec=importlib.util.spec_from_file_location('build_sbom',Path(__file__).resolve().parents[1]/'packaging/build_sbom.py')
sbom=importlib.util.module_from_spec(spec)
spec.loader.exec_module(sbom)

class SbomTests(unittest.TestCase):
    def test_stable_normalized_inventory(self):
        a=SimpleNamespace(metadata={'Name':'Some_Package'},version='1.0')
        b=SimpleNamespace(metadata={'Name':'Other'},version='2.0')
        self.assertEqual(sbom.inventory([a,b]),sbom.inventory([b,a]))
        self.assertEqual([x['name'] for x in sbom.inventory([a,b])['components']],['other','some-package'])
        with self.assertRaises(ValueError):
            sbom.inventory([a,SimpleNamespace(metadata={'Name':'some-package'},version='2.0')])
