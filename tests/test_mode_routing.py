import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from snowrealm_factory.onboarding import task_route, MODE_ROUTES
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.core_cli import main
from snowrealm_factory.gui import Controller


class TaskModeRoutingTests(unittest.TestCase):
    def test_inferred_modes(self):
        for idea, refs, mode, step in [(None,False,'DISCOVER','OPPORTUNITY_LAB'),
                                      (' \u0085 ',False,'DISCOVER','OPPORTUNITY_LAB'),
                                      ('plan',False,'CREATE','REVIEW'),
                                      (None,True,'REFERENCE_INTAKE','REVIEW'),
                                      ('plan',True,'REFERENCE_INTAKE','REVIEW')]:
            with self.subTest(mode=mode):
                r=task_route(idea,has_references=refs)
                self.assertEqual((r['mode'],r['next'],r['selection']),(mode,step,'INFERRED'))

    def test_original_modes_and_no_authority(self):
        self.assertEqual(set(MODE_ROUTES),set('DISCOVER CREATE REFERENCE_INTAKE BATCH CONVERT UPGRADE AUDIT REPAIR BENCHMARK RELEASE MAINTAIN'.split()))
        root=Path(__file__).resolve().parents[1]
        for mode in MODE_ROUTES:
            with self.subTest(mode=mode):
                r=task_route('brief',requested_mode=mode)
                self.assertEqual(r['mode'],mode)
                self.assertEqual(r['selection'],'EXPLICIT')
                self.assertTrue((root/r['resource']).is_file())
                self.assertTrue(r['advisory'])
                self.assertFalse(any(r[k] for k in ('production_authorized','release_authorized','write_authorized')))

    def test_explicit_research_does_not_become_create(self):
        r=task_route('known product',has_references=True,requested_mode='DISCOVER')
        self.assertEqual(r['next'],'OPPORTUNITY_LAB')
        self.assertEqual(r['recommended_mode'],'REFERENCE_INTAKE')
        self.assertFalse(r['production_authorized'])

    def test_explicit_create_keeps_reference_review(self):
        r=task_route('known product',has_references=True,requested_mode='CREATE')
        self.assertEqual(r['resource'],'docs/REFERENCE-INTAKE.md')
        self.assertIn('reference_documents',r['prerequisites'])
        self.assertFalse(r['production_authorized'])

    def test_validation_before_probes(self):
        calls=[]
        for kw in ({'idea':1}, {'idea':'x'*20001}, {'idea':'\x00'}, {'idea':'\ud800'},
                   {'has_references':1}, {'requested_mode':'INVALID'}, {'requested_mode':{}}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                launch('other',confirmed_language='en',probes={'network':lambda:calls.append(1) or True},**kw)
        self.assertEqual(calls,[])

    def test_native_cli_gui_shared_contract(self):
        with tempfile.TemporaryDirectory() as tmp, patch('snowrealm_factory.licensing.require'):
            gui=Controller(tmp)
            for mode in MODE_ROUTES:
                with self.subTest(mode=mode):
                    r=task_route('brief',has_references=True,requested_mode=mode)
                    args=['mode-route','--idea','brief','--references','--mode',mode]
                    out=io.StringIO()
                    with contextlib.redirect_stdout(out):
                        self.assertEqual(main(['--workspace',tmp,*args]),0)
                    self.assertEqual(json.loads(out.getvalue()),r)
                    self.assertEqual(gui.run(*args),(0,r))
                    native=launch('other',confirmed_language='zh-TW',idea='brief',has_references=True,requested_mode=mode)
                    self.assertEqual(native['mode_route'],r)
                    self.assertFalse(native['production_authorized'])
            self.assertFalse(any((Path(tmp)/'jobs').iterdir()))

    def test_language_first_and_offline_reference(self):
        self.assertEqual(launch('other',has_references=True)['step'],'SELECT_LANGUAGE')
        r=launch('other',confirmed_language='zh-TW',has_references=True)
        self.assertEqual(r['mode'],'REFERENCE_INTAKE')
        self.assertEqual(r['next_action'],'審查參考文件')
        self.assertEqual(r['storage'],'text')
