import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.host_adapter import HOSTS, launch
from snowrealm_factory.host_setup import negotiate
from snowrealm_factory.locales import LANGUAGES


class BootstrapCompletionTests(unittest.TestCase):
    def test_all_text_hosts(self):
        reports = {name: 'UNAVAILABLE' for name in ('network','cli','python','shell','workspace_read','workspace_write','archive_download','github_write','mcp','native_forms','script_execution')}
        for host in HOSTS:
            for idea in (None, 'Invoice helper'):
                with self.subTest(host=host, idea=idea):
                    plan = launch(host, confirmed_language='zh-TW', reports=reports, idea=idea, preference='cli')
                    self.assertEqual(plan['storage'], 'text')
                    self.assertEqual(plan['interface'], 'native')
                    self.assertEqual(plan['interaction'], 'text')
                    self.assertEqual(plan['step'], 'DISCOVERY_INTERVIEW' if idea is None else 'CHOOSE_PRODUCT_PATH')
                    self.assertEqual(plan['discovery_interview']['required'],idea is None)
                    self.assertEqual(plan['mode'], 'CREATE' if idea else 'DISCOVER')
                    self.assertEqual(plan['live_research'], 'NOT_RUN')
                    self.assertEqual(plan['script_tests'], 'NOT_RUN')
                    self.assertFalse(plan['can_export_files'])
                    self.assertFalse(plan['requires_installation'])
                    self.assertFalse(plan['production_authorized'])
                    self.assertEqual(plan['host_acceptance'], 'NOT_RUN')
    def test_language_first_all_locales(self):
        calls=[]
        for language in LANGUAGES:
            plan=launch('other',locale_hint=language,probes={'network':lambda:calls.append(1) or True})
            self.assertEqual(plan['recommended'],language)
            self.assertEqual(plan['step'],'SELECT_LANGUAGE')
        self.assertEqual(calls,[])
    def test_no_github_probe_without_opt_in(self):
        calls=[]
        probes={'github_write':lambda:calls.append('github') or True,'mcp':lambda:calls.append('mcp') or True}
        plan=launch('other',confirmed_language='en',probes=probes)
        self.assertEqual(calls,['mcp']);self.assertEqual(plan['skipped_probes'],['github_write'])
        self.assertEqual(plan['storage'],'text');self.assertEqual(plan['capabilities']['mcp'],'VERIFIED')
        plan=launch('other',confirmed_language='en',probes=probes,github_opt_in=True)
        self.assertEqual(plan['storage'],'github');self.assertFalse(plan['production_authorized'])
    def test_invalid_batch_does_not_execute(self):
        calls=[]
        with self.assertRaises(ValueError):negotiate(verified_probes={'network':lambda:calls.append(1),'invalid':lambda:True})
        with self.assertRaises(ValueError):launch('other',confirmed_language='en',github_opt_in='yes',probes={'network':lambda:calls.append(1)})
        self.assertEqual(calls,[])
    @unittest.skipUnless(os.environ.get('DISPLAY'),'display unavailable')
    def test_gui_language_confirmation(self):
        import tkinter as tk
        from tkinter import ttk
        from snowrealm_factory.gui import Controller, build_language_selector
        from snowrealm_factory.bootstrap import load_preferences
        with tempfile.TemporaryDirectory() as tmp, patch('snowrealm_factory.licensing.verify',return_value={'edition':'creator'}):
            controller=Controller(tmp); path=Path(tmp)/'profiles/preferences.json'; calls=[]
            root=tk.Tk()
            try:
                frame=build_language_selector(root,controller,lambda:calls.append('confirmed'))
                root.update()
                self.assertFalse(path.exists());self.assertEqual(calls,[])
                combo=next(w for w in frame.winfo_children() if isinstance(w,ttk.Combobox))
                self.assertEqual(len(combo['values']),15);combo.set('日本語')
                next(w for w in frame.winfo_children() if isinstance(w,ttk.Button)).invoke()
                self.assertEqual(calls,['confirmed']);self.assertTrue(load_preferences(path)['language_confirmed'])
                self.assertEqual(load_preferences(path)['language'],'ja')
            finally:root.destroy()
