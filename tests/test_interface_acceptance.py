"""P03 Native forms, independent session, batch and shared ledger acceptance."""
import base64
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from snowrealm_factory import licensing
from snowrealm_factory.core_cli import main
from snowrealm_factory.gui import Controller
from snowrealm_factory.interaction import (native_turn, form, execute_form, optional_profile,
    read_batch, batch_preview, batch_run, ModuleSessions, menu)
from snowrealm_factory.locales import LANGUAGES
from snowrealm_factory.host_adapter import native_entry
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.protocol import dispatch
from snowrealm_factory.navigation import ledger_snapshot
from snowrealm_factory.tasks import evidence
from snowrealm_factory.onboarding import MODULE_ROUTES


class InterfaceAcceptance(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        key=Ed25519PrivateKey.generate();self.pub=self.root/'trust.pem'
        self.pub.write_bytes(key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.license=self.root/'license.json'
        self.key=key
        original=licensing.verify
        p=patch.object(licensing,'verify',side_effect=lambda path:original(path,self.pub));p.start();self.addCleanup(p.stop)
        self.issue()
    def issue(self,**fields):
        claims=dict(product=licensing.PRODUCT,edition='professional',license_id='fixture',release_series=licensing.RELEASE_SERIES)|fields
        self.license.write_text(json.dumps(dict(payload=claims,signature=base64.b64encode(self.key.sign(licensing.canonical(claims))).decode())))
    def call(self,*args,confirm=None):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            code=main(['--workspace',str(self.root),'--license',str(self.license),*args],confirm=confirm)
        return code,json.loads(out.getvalue())
    def write(self,name,value):
        path=self.root/name;path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8');return path
    def test_language_first_and_explicit_native_modules(self):
        self.assertEqual(native_turn(hint='ja',profile={'invalid':1})['step'],'SELECT_LANGUAGE')
        for code in LANGUAGES:
            r=menu(code)
            self.assertEqual(len(r['modules']),13);self.assertEqual(r['module_label_language'],code)
            self.assertEqual(len(r['optional_questions']),6)
            self.assertTrue(all(not q['required'] for q in r['optional_questions']))
            self.assertEqual(native_turn(language=code,message=r['modules'][0]['label'])['route']['module'],'market-research')
            self.assertEqual(r['direction'],'rtl' if code=='ar' else 'ltr')
            self.assertEqual([a['id'] for a in r['optional_answers']],['UNKNOWN','NONE','SKIPPED','SELF_REPORTED'])
        for module in MODULE_ROUTES:
            with self.subTest(module=module):
                native=native_turn(language='zh-TW',module=module,interaction='expert')
                self.assertIsNone(native['profile']);self.assertEqual(native['route']['module'],module)
                self.assertEqual(native['operation_status'],'NOT_RUN');self.assertFalse(native['auto_execute'])
                self.assertFalse(native['route']['production_authorized'])
        self.assertEqual(native_turn(language='zh-TW',message='只分析競品')['route']['module'],'competitor')
        self.assertEqual(native_turn(language='en',message='arbitrary ambiguous request')['step'],'SELECT_MODULE')
    def test_zero_specialty_answers_no_invented_expertise(self):
        r=native_turn(language='zh-TW',message='我什麼都不會',profile={'skills':{'status':'NONE'},'assets':{'status':'UNKNOWN'}})
        self.assertEqual(r['route']['module'],'opportunity');self.assertTrue(r['profile']['market_first_available'])
        self.assertEqual(r['profile']['ability_verification'],'NOT_RUN')
        self.assertNotIn('experience',r['profile']['answers'])
        self.assertIn('experience',r['profile']['unanswered_fields'])
        self.assertEqual(r['discovery_interview']['first_question'],'GOAL')
        self.assertEqual(optional_profile({'skills':{'status':'SELF_REPORTED','text':'writing'}})['answers']['skills']['status'],'SELF_REPORTED')
        for invalid in ({'skills':{'status':'VERIFIED'}},{'assets':{'status':'NONE','text':'invented'}},{'unknown':{}}):
            with self.assertRaises(ValueError):optional_profile(invalid)
        self.assertIsNone(native_turn(language='en',module='opportunity',interaction='auto')['profile'])
    def test_shared_form_and_real_intake(self):
        self.assertEqual(self.call('form-schema','intake','--language','ar')[1],form('intake','ar'))
        r=form('intake','zh-TW');self.assertIn('files',r['text']);self.assertFalse(r['production_authorized'])
        self.call('create','a')
        (self.root/'brief.md').write_text('Plan',encoding='utf-8')
        p=dict(command='intake',values=dict(job='a',source_root=str(self.root),files=['brief.md']))
        with self.assertRaises(PermissionError):execute_form(self.root,p,authorize=lambda _:False,license_path=self.license)
        r=execute_form(self.root,p,authorize=lambda _:True,license_path=self.license)
        self.assertEqual(r['exit_code'],0)
        service=IntakeService(self.root);self.assertEqual(service._read(service.store.directory('a'))['intake']['documents'][0]['content'],'Plan')
    def test_form_confirmation_does_not_grant_protected_authority(self):
        p={'command':'create','values':{'job':'a'}}
        path=self.write('form.json',p)
        self.assertEqual(self.call('form-run',str(path),confirm=lambda _:False)[0],1)
        self.assertFalse((self.root/'jobs/a').exists())
        def swap(_):
            p['values']['job']='b';return True
        with self.assertRaises(ValueError):execute_form(self.root,p,authorize=swap,license_path=self.license)
        self.assertFalse((self.root/'jobs/b').exists())
        self.assertEqual(self.call('form-run',str(path),confirm=lambda _:True)[0],0)
        invalid=[{'command':'form-run','values':{'file':str(path)}},{'command':'gui','values':{}},
                 {'command':'create','values':{'job':'z','workspace':'other'}},
                 {'command':'create','values':{'job':'z'},'approved':True}]
        for proposal in invalid:
            with self.assertRaises(ValueError):execute_form(self.root,proposal,authorize=lambda _:True,license_path=self.license)
        r=execute_form(self.root,{'command':'start','values':{'job':'a','revision':0,'scope':'a'*64}},authorize=lambda _:True,license_path=self.license)
        self.assertNotEqual(r['exit_code'],0)
    def test_session_save_resume_switch_end_and_real_result(self):
        s=ModuleSessions(self.root);state=s.open('pricing','zh-TW','expert');sid=state['session_id']
        cost=self.write('cost.json',dict(currency='USD',price_minor=100,fee_bps=0,unit_cost_minor=0,setup_cost_minor=0,fixed_cost_minor=0,units=2))
        p={'command':'economics','values':{'file':str(cost)}}
        r=s.run(sid,p,revision=0,license_path=self.license);self.assertEqual(r['history'][0]['result']['net_minor'],200)
        self.assertFalse(r['production_authorized']);self.assertFalse(r['auto_advance'])
        self.assertEqual(list((self.root/'jobs').iterdir()),[])
        with self.assertRaises(ValueError):s.action(sid,'SAVE',revision=0)
        r=s.action(sid,'SAVE',revision=1);self.assertEqual(r['status'],'SAVED')
        s=ModuleSessions(self.root);self.assertEqual(s.status(sid)['history'],r['history'])
        with self.assertRaises(ValueError):s.run(sid,p,revision=2,license_path=self.license)
        r=s.action(sid,'CONTINUE',revision=2);self.assertEqual(r['status'],'ACTIVE')
        r=s.action(sid,'CHOOSE_MODULE',revision=3,module='competitor');self.assertEqual(r['module'],'competitor')
        r=s.run(sid,{'command':'discover','values':{'mode':'competitor','market':'global','language':'en'}},revision=4,license_path=self.license)
        self.assertEqual(r['history'][-1]['result']['research_status'],'BLOCKED_LIVE_RESEARCH')
        r=s.action(sid,'END',revision=5);self.assertEqual(r['status'],'ENDED')
        self.assertEqual(len(r['history']),2)
        with self.assertRaises(ValueError):s.action(sid,'CONTINUE',revision=6)
    def test_session_form_cli_gui_and_mutation_rejected(self):
        c=Controller(self.root,self.license)
        rc,r=c.run_form('module-open',{'module':'quality','language':'en','interaction':'auto'});self.assertEqual(rc,0)
        sid=r['session_id'];self.assertEqual(self.call('module-status',sid)[1],r)
        s=ModuleSessions(self.root)
        for p in ({'command':'create','values':{'job':'a'}},{'command':'economics','values':{'file':'missing'}}):
            with self.assertRaises(PermissionError):s.run(sid,p,revision=0,license_path=self.license)
        self.assertEqual(s.status(sid)['revision'],0)
    def test_batch_json_yaml_same_preview_and_execution(self):
        self.call('create','a')
        operations=[{'command':'ledger','values':{'job':'a'}},{'command':'discover','values':{'mode':'competitor','market':'global','language':'en'}}]
        j=self.write('batch.json',{'version':1,'operations':operations})
        y=self.root/'batch.yaml';y.write_text('version: 1\noperations:\n  - command: ledger\n    values:\n      job: a\n  - command: discover\n    values:\n      mode: competitor\n      market: global\n      language: en\n',encoding='utf-8')
        self.assertEqual(read_batch(j),read_batch(y))
        empty=self.root/'empty.yaml';empty.write_text('version: 1\noperations:\n  - command: list\n    values: {}\n',encoding='utf-8')
        self.assertEqual(read_batch(empty)['operations'],[{'command':'list','values':{}}])
        plan=batch_preview(j,license_path=self.license)
        self.assertEqual(plan,batch_preview(y,license_path=self.license));self.assertEqual(plan['execution_status'],'NOT_RUN')
        r=batch_run(self.root,y,expected_sha256=plan['sha256'],authorize=lambda _:True,license_path=self.license)
        self.assertTrue(r['ok']);self.assertEqual(len(r['results']),2);self.assertEqual(r['not_run'],0)
        self.assertEqual(r['results'][0]['result']['result']['job_id'],'a')
        self.assertEqual(r['results'][1]['result']['research_status'],'BLOCKED_LIVE_RESEARCH')
        self.assertFalse(r['production_authorized'])
        self.assertEqual(self.call('batch-preview',str(y))[1],plan)
    def test_batch_rejects_mutation_forged_fields_and_unsafe_yaml(self):
        for value in ({'version':1,'operations':[{'command':'create','values':{'job':'a'}}]},
                      {'version':1,'operations':[{'command':'ledger','values':{'job':'a','license':'fake'}}]},
                      {'version':1,'operations':[{'command':'batch-run','values':{}}]}):
            path=self.write('bad.json',value)
            with self.assertRaises((PermissionError,ValueError)):batch_preview(path,license_path=self.license)
        path=self.root/'bad.yaml'
        for tail in ('  - command: !execute\n','  - command: ledger\n    values:\n      job: &alias\n',
                     '  - command: ledger\n    values:\n      job: a\n      job: b\n'):
            path.write_text('version: 1\noperations:\n'+tail,encoding='utf-8')
            with self.assertRaises(ValueError):read_batch(path)
        path=self.root/'bad.json';path.write_text('{"version":1,"version":1,"operations":[]}',encoding='utf-8')
        with self.assertRaises(ValueError):read_batch(path)
        self.assertFalse((self.root/'jobs/a').exists())
    def test_batch_entitlement_recheck_stale_and_fail_stop(self):
        path=self.write('batch.json',{'version':1,'operations':[{'command':'ledger','values':{'job':'missing'}},{'command':'list','values':{}}]})
        with self.assertRaises(PermissionError):batch_preview(path)
        self.issue(edition='creator')
        with self.assertRaises(PermissionError):batch_preview(path,license_path=self.license)
        self.issue();plan=batch_preview(path,license_path=self.license)
        with self.assertRaises(PermissionError):batch_run(self.root,path,expected_sha256=plan['sha256'],authorize=lambda _:False,license_path=self.license)
        def expire(_):
            self.issue(expires_at='2000-01-01T00:00:00Z');return True
        with self.assertRaises(PermissionError):batch_run(self.root,path,expected_sha256=plan['sha256'],authorize=expire,license_path=self.license)
        self.issue();r=batch_run(self.root,path,expected_sha256=plan['sha256'],authorize=lambda _:True,license_path=self.license)
        self.assertFalse(r['ok']);self.assertEqual(r['not_run'],1)
    def test_locked_ledger_actual_evidence_and_all_interfaces(self):
        s=IntakeService(self.root);s.store.create('a');(self.root/'brief.md').write_text('Plan')
        s.import_documents('a',self.root,['brief.md'])
        s.review('a',[dict(id='R001',kind='requirement',text='Plan',sources=[dict(source_id='D001',start_line=1,end_line=1)])],
                 [dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')],expected_revision=0)
        directory=s.store.directory('a');(directory/'result.txt').write_text('fixture')
        data=s._read(directory);data['tasks'][0].update(status='PASS',evidence=evidence(directory,'result.txt','0.2.0'));s._save(directory,data)
        actual=ledger_snapshot(s,'a');self.assertEqual(actual['progress']['done'],1);self.assertEqual(actual['evidence_basis'],'STORED_REFERENCES_NOT_INDEPENDENTLY_VERIFIED')
        req=dict(version=1,request_id='qa',operation='job.ledger',job_id='a')
        self.assertEqual(dispatch(s,req,authorize=lambda *_:True)['result'],actual)
        self.assertEqual(dispatch(s,req)['error']['code'],'FORBIDDEN')
        self.assertEqual(self.call('ledger','a')[1]['result'],actual)
        c=Controller(self.root,self.license);self.assertEqual(c.snapshot('a')['ledger'],actual)
        self.assertEqual(c.run_form('ledger',{'job':'a'})[1]['result'],actual)
        self.assertEqual(execute_form(self.root,{'command':'ledger','values':{'job':'a'}},authorize=lambda _:True,license_path=self.license)['result']['result'],actual)
        self.assertFalse(actual['production_authorized'])
    def test_native_selection_no_profile_read_before_language(self):
        code,r=self.call('native-turn','--hint','ar','--profile',str(self.root/'missing'))
        self.assertEqual(code,0);self.assertEqual(r['step'],'SELECT_LANGUAGE')
        self.assertEqual(r['recommended'],'ar')
        self.assertEqual(self.call('native-turn','--language','en','--module','pricing')[1]['route']['module'],'pricing')

    def test_native_observed_forms_only(self):
        calls=[]
        r=native_entry('other',locale_hint='ar',probes={'native_forms':lambda:calls.append(1) or True})
        self.assertEqual(r['step'],'SELECT_LANGUAGE');self.assertEqual(calls,[])
        r=native_entry('other',confirmed_language='ar',module='pricing',reports={'native_forms':'VERIFIED'})
        self.assertEqual(r['presentation'],'text');self.assertEqual(r['capabilities']['native_forms'],'REPORTED')
        r=native_entry('other',confirmed_language='ar',module='pricing',probes={'native_forms':lambda:calls.append(1) or True})
        self.assertEqual(r['presentation'],'native_forms');self.assertEqual(calls,[1])
        self.assertFalse(r['route']['production_authorized']);self.assertEqual(r['host_acceptance'],'NOT_RUN')

    @unittest.skipUnless(os.environ.get('DISPLAY'),'display unavailable')
    def test_actual_desktop_session_form(self):
        import tkinter as tk
        from tkinter import ttk
        from snowrealm_factory.gui import build_window
        root=tk.Tk()
        def walk(w):
            yield w
            for child in w.winfo_children():yield from walk(child)
        try:
            frame=build_window(root,Controller(self.root,self.license));root.update()
            tabs=next(w for w in walk(frame) if isinstance(w,ttk.Notebook));tabs.select(1);root.update()
            panel=frame.nametowidget(tabs.tabs()[1])
            group=next(w for w in walk(panel) if isinstance(w,ttk.Combobox) and 'sessions' in w['values'])
            group.set('sessions');group.event_generate('<<ComboboxSelected>>');root.update()
            command=next(w for w in walk(panel) if isinstance(w,ttk.Combobox) and 'module-open' in w['values'])
            command.set('module-open');command.event_generate('<<ComboboxSelected>>');root.update()
            combos=[w for w in walk(panel) if isinstance(w,ttk.Combobox)]
            mod=next(w for w in combos if w not in (group,command) and 'pricing' in w['values'] and w.get()=='')
            mod.set('pricing')
            entry=next(w for w in walk(panel) if isinstance(w,ttk.Entry) and not isinstance(w,ttk.Combobox))
            entry.insert(0,'en')
            next(w for w in walk(panel) if isinstance(w,ttk.Button) and w['text']=='執行操作').invoke();root.update()
            result=json.loads(next(w for w in walk(panel) if isinstance(w,tk.Text)).get('1.0','end'))
            self.assertEqual(result['module'],'pricing');self.assertEqual(result['status'],'ACTIVE')
            self.assertFalse(result['production_authorized']);self.assertEqual(list((self.root/'jobs').iterdir()),[])
        finally:root.destroy()
