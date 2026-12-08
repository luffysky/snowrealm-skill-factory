"""Real desktop locale layout, common CLI and text guide acceptance."""
import contextlib
from datetime import date
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from snowrealm_factory import licensing
from snowrealm_factory.bootstrap import save_preferences, load_preferences
from snowrealm_factory.core_cli import main
from snowrealm_factory.gui import Controller,build_window
from snowrealm_factory.interaction import form,menu
from snowrealm_factory.locales import LANGUAGES
from snowrealm_factory.presentation import words,number,money,display_date,quickstart,human_summary,error_message


class PresentationTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)

    def call(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):rc=main(['--workspace',str(self.root),*args])
        self.assertEqual(rc,0)
        return json.loads(out.getvalue())

    def test_all_locale_resources_and_guide(self):
        keys=set(words('en'))
        for lang in LANGUAGES:
            self.assertEqual(set(words(lang)),keys)
            self.assertTrue(all(isinstance(v,str) and v.strip() for v in words(lang).values()))
            guide=self.call('localized-guide','--language',lang)
            self.assertEqual(guide['text'],quickstart(lang))
            self.assertEqual(guide['direction'],'rtl' if lang=='ar' else 'ltr')
            self.assertFalse(guide['production_authorized'])
            for module in menu(lang)['modules']:self.assertIn(module['label'],guide['text'])
            self.assertIn(words(lang)['scope'],guide['text'])
            for field in form('intake',lang)['fields']:
                self.assertIn(field['name'],field['label'])

    def test_human_summary_preserves_machine_payload(self):
        path=self.root/'result.json'
        original={'ok':False,'error':{'code':'FORBIDDEN'},'result':{'status':'BLOCKED','progress':{'done':1200,'total':2000}}}
        path.write_text(json.dumps(original))
        for lang in LANGUAGES:
            result=self.call('localized-summary',str(path),'--language',lang)
            self.assertEqual(result['result'],original)
            self.assertIn(error_message(lang,'FORBIDDEN'),result['text'])
            self.assertIn(words(lang)['status_blocked'],result['text'])
            self.assertIn(number(lang,1200),result['text'])
        self.assertEqual(json.loads(path.read_text()),original)

    def test_formatting_explicit_minor_unit_currency(self):
        self.assertEqual(number('de',1234567),'1.234.567')
        self.assertEqual(number('hi',1234567),'12,34,567')
        self.assertEqual(money('fr',123456,'USD',2),'1\u202f234,56 USD')
        self.assertEqual(money('ja',1234,'JPY',0),'1,234 JPY')
        self.assertEqual(display_date('ja','2026-12-08'),'2026/12/08')
        self.assertEqual(display_date('de','2026-12-08'),'08.12.2026')
        for lang in LANGUAGES:
            self.assertTrue(display_date(lang,date(2026,12,8).isoformat()))
            self.assertTrue(money(lang,1234,'USD',2).endswith(' USD'))
        with self.assertRaises(ValueError):money('en',1,'USD',-1)

    @unittest.skipUnless(os.environ.get('DISPLAY'),'display unavailable')
    @patch.object(licensing,'verify',return_value={'edition':'professional'})
    def test_desktop_all_locales_and_language_switch(self,verify):
        import tkinter as tk
        from tkinter import ttk
        root=tk.Tk();c=Controller(self.root);c.run('init','a')
        profile=self.root/'profiles/preferences.json'
        def walk(w):
            yield w
            for child in w.winfo_children():yield from walk(child)
        try:
            for lang in LANGUAGES:
                save_preferences(profile,{'language':lang,'language_confirmed':True,
                    'product_language':'de','research_language':'ja','conversation_language':'ko'})
                frame=build_window(root,c);root.update()
                tabs=next(w for w in walk(frame) if isinstance(w,ttk.Notebook))
                self.assertEqual(tabs.tab(0,'text'),words(lang)['jobs'])
                self.assertEqual(tabs.tab(1,'text'),words(lang)['operations'])
                self.assertEqual(c.jobs()[0]['job_id'],'a')
                tabs.select(1);root.update()
                panel=frame.nametowidget(tabs.tabs()[1])
                button=next(w for w in walk(panel) if isinstance(w,ttk.Button) and w['text']==menu(lang)['prompt'])
                self.assertEqual(button.pack_info()['side'],'right' if lang=='ar' else 'left')
                group=next(w for w in walk(panel) if isinstance(w,ttk.Combobox) and 'research' in w['values'])
                self.assertEqual(group.pack_info()['side'],'right' if lang=='ar' else 'left')
                if lang=='ar':
                    label=next(w for w in walk(panel) if isinstance(w,ttk.Label) and '[language]' in w['text'])
                    self.assertEqual(label.grid_info()['column'],2)
                self.assertTrue(any(isinstance(w,ttk.Button) and w['text']==words(lang)['run'] for w in walk(panel)))
                combo=next(w for w in walk(panel) if isinstance(w,ttk.Combobox) and any(v.endswith('[market-research]') for v in w['values']))
                combo.set(next(v for v in combo['values'] if v.endswith('[competitor]')))
                button.invoke();root.update()
                result=json.loads(next(w for w in walk(panel) if isinstance(w,tk.Text)).get('1.0','end'))
                self.assertEqual(result['module'],'competitor');self.assertFalse(result['production_authorized'])
                frame.destroy()
            save_preferences(profile,{'language':'en','language_confirmed':True,'product_language':'de','research_language':'ja'})
            frame=build_window(root,c);root.update()
            change=next(w for w in frame.winfo_children() if isinstance(w,ttk.Button) and w['text']==words('en')['change'])
            with patch('tkinter.simpledialog.askstring',return_value='ar'),patch('tkinter.messagebox.askyesno',return_value=True):change.invoke()
            root.update()
            after=load_preferences(profile)
            self.assertEqual(after['language'],'ar');self.assertEqual(after['product_language'],'de');self.assertEqual(after['research_language'],'ja')
            self.assertEqual(c.jobs()[0]['job_id'],'a')
        finally:root.destroy()

    def test_native_onboarding_and_cli_error_all_locales(self):
        from snowrealm_factory.host_setup import first_run
        from snowrealm_factory.host_profiles import text_entry
        from snowrealm_factory.discovery import start_research
        from snowrealm_factory.presentation import LIMITATIONS
        for lang in LANGUAGES:
            r=first_run({},language=lang)
            self.assertEqual(r['message_language'],lang)
            self.assertEqual(r['limitations'],LIMITATIONS[lang])
            self.assertFalse(r['production_authorized'])
            native=text_entry(lang,module='opportunity')
            self.assertEqual(native['route']['module'],'opportunity')
            self.assertTrue(native['profile']['market_first_available'])
            plan=start_research(language=lang,answers={'skills':{'status':'NONE'}},limits={'budget_minor':0,'currency':'USD','free_ai_only':True})
            self.assertEqual(plan['research_status'],'BLOCKED_LIVE_RESEARCH')
            self.assertFalse(plan['production_authorized'])
            out=io.StringIO();err=io.StringIO()
            with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
                rc=main(['--workspace',str(self.root),'--human-language',lang,'status','missing'])
            self.assertNotEqual(rc,0)
            self.assertEqual(json.loads(out.getvalue())['error']['code'],'NOT_FOUND')
            self.assertIn(error_message(lang,'NOT_FOUND'),err.getvalue())
