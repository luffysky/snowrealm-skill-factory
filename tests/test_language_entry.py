import contextlib, io, json, tempfile, unittest
from pathlib import Path
from snowrealm_factory.locales import selector, recommend
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.core_cli import main


class LanguageEntryTests(unittest.TestCase):
    def test_selector(self):
        r=selector('zh_HK');self.assertEqual(r['recommended'],'zh-TW');self.assertFalse(r['confirmed']);self.assertEqual(len(r['options']),15)
        self.assertEqual(next(x for x in r['options'] if x['code']=='ar')['direction'],'rtl')
    def test_recommendation(self):
        self.assertEqual(recommend('pt-BR'),'pt');self.assertEqual(recommend('xx'),'en');self.assertEqual(recommend('zh-Hans-CN'),'zh-CN')
    def test_language_before_probes(self):
        calls=[];r=launch('chatgpt',locale_hint='ja',probes={'network':lambda:calls.append(1) or True})
        self.assertEqual(r['step'],'SELECT_LANGUAGE');self.assertFalse(calls)
    def test_confirmed_host(self):
        r=launch('chatgpt',confirmed_language='ja',idea='Example',probes={'network':lambda:True})
        self.assertTrue(r['can_research_live']);self.assertTrue(r['approval_required_before_production']);self.assertEqual(r['message_language'],'ja');self.assertEqual(r['language'],'ja')
    def test_cli_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            def call(*args,confirm=None):
                out=io.StringIO()
                with contextlib.redirect_stdout(out):rc=main(['--workspace',tmp,*args],confirm=confirm)
                return rc,json.loads(out.getvalue())
            path=Path(tmp)/'profiles/preferences.json'
            self.assertEqual(call('doctor')[0],0);self.assertFalse(path.exists())
            args=('setup','--language','ja','--product-language','en','--target-market','US')
            self.assertEqual(call(*args,confirm=lambda _:False)[0],1);self.assertFalse(path.exists())
            self.assertEqual(call(*args,confirm=lambda _:True)[0],0)
            p=call('config')[1];self.assertEqual((p['language'],p['conversation_language'],p['product_language'],p['target_market']),('ja','ja','en','US'))
            self.assertTrue(p['language_confirmed']);self.assertFalse(p['github_opt_in']);self.assertFalse(p['allow_paid_api'])
            self.assertEqual(call('setup','--language','ar',confirm=lambda _:True)[0],0)
            p=call('config')[1];self.assertEqual((p['language'],p['product_language']),('ar','en'))

    def test_explicit_opt_in_and_reprobe(self):
        with tempfile.TemporaryDirectory() as tmp:
            def call(*args,confirm=None):
                out=io.StringIO()
                with contextlib.redirect_stdout(out):rc=main(['--workspace',tmp,*args],confirm=confirm)
                return rc,json.loads(out.getvalue())
            args=('setup','--language','en','--allow-paid-api','yes','--github-opt-in','yes')
            self.assertEqual(call(*args,confirm=lambda _:False)[0],1)
            self.assertFalse(call('config')[1]['allow_paid_api'])
            self.assertEqual(call(*args,confirm=lambda _:True)[0],0)
            r=call('env')[1];self.assertTrue(r['preferences']['allow_paid_api']);self.assertTrue(r['preferences']['github_opt_in']);self.assertEqual(r['runtime']['capabilities']['github_write'],'UNKNOWN');self.assertEqual(r['route']['storage'],'local')
            self.assertEqual(call('setup','--language','en','--allow-paid-api','no','--github-opt-in','no',confirm=lambda _:True)[0],0)
            self.assertFalse(call('config')[1]['github_opt_in'])
