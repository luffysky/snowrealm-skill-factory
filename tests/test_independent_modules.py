"""Explicit module routes must not create products or grant authority."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from snowrealm_factory.onboarding import MODULE_ROUTES,task_route
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.core_cli import main
from snowrealm_factory.gui import Controller


class IndependentModules(unittest.TestCase):
    def test_all_routes_are_independent(self):
        with tempfile.TemporaryDirectory() as tmp, patch('snowrealm_factory.licensing.require'):
            gui=Controller(tmp)
            for module in MODULE_ROUTES:
                with self.subTest(module=module):
                    r=task_route('specific product',has_references=True,requested_module=module)
                    self.assertEqual(r['module'],module);self.assertTrue(r['independent'])
                    self.assertEqual(r['operation_status'],'NOT_RUN');self.assertFalse(r['auto_advance'])
                    self.assertEqual(r['completion_actions'],['END','SAVE','CONTINUE','CHOOSE_MODULE'])
                    self.assertFalse(any(r[k] for k in ('production_authorized','release_authorized','write_authorized')))
                    self.assertTrue((Path(__file__).resolve().parents[1]/r['resource']).is_file())
                    args=['mode-route','--idea','specific product','--references','--module',module]
                    out=io.StringIO()
                    with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',tmp,*args]),0)
                    self.assertEqual(json.loads(out.getvalue()),r);self.assertEqual(gui.run(*args),(0,r))
                    native=launch('other',confirmed_language='zh-TW',idea='specific product',has_references=True,requested_module=module)
                    self.assertEqual(native['mode_route'],r);self.assertEqual(native['step'],'REVIEW_MODULE_SCOPE')
                    self.assertEqual(native['choices'],[])
            self.assertFalse(any((Path(tmp)/'jobs').iterdir()))
    def test_research_and_draft_package_never_start_production(self):
        for module in ('market-research','competitor','demand-gap','pricing','commercial-assessment','marketplace-research'):
            self.assertEqual(task_route('novel skill',requested_module=module)['mode'],'DISCOVER')
        r=task_route(requested_module='package');self.assertEqual(r['next'],'REVIEW_DRAFT_DELIVERY');self.assertFalse(r['release_authorized'])
    def test_bad_module_before_probe(self):
        calls=[]
        for kw in ({'requested_module':'unknown'},{'requested_module':'pricing','requested_mode':'CREATE'}):
            with self.assertRaises(ValueError):launch('other',confirmed_language='en',probes={'network':lambda:calls.append(1)},**kw)
        self.assertEqual(calls,[])
        self.assertEqual(launch('other',requested_module='pricing')['step'],'SELECT_LANGUAGE')
