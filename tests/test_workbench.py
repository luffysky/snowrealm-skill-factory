"""Real core services and desktop widgets exercised via structured, local forms."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from snowrealm_factory import licensing
from snowrealm_factory.core_cli import main,ALIASES
from snowrealm_factory.gui import Controller,build_window
from snowrealm_factory.workbench import GROUPS,allowed_commands,arguments,schema,module_directory
import test_delivery
import test_acceptance
import test_release

class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        p=patch.object(licensing,'verify',return_value={'edition':'professional'});p.start();self.addCleanup(p.stop)
        self.c=Controller(self.root)
    def call(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):code=main(['--workspace',str(self.root),*args])
        return code,json.loads(out.getvalue())
    def test_all_curated_forms_and_aliases(self):
        commands={x for g in GROUPS.values() for x in g}
        self.assertTrue(commands<=allowed_commands());self.assertNotIn('gui',allowed_commands())
        for c in commands:
            form=schema(c);self.assertEqual(form['command'],c)
            self.assertFalse(form['production_authorized']);self.assertFalse(form['release_authorized'])
        for alias,canonical in ALIASES.items():
            self.assertEqual(schema(alias)['fields'],schema(canonical)['fields'])
        self.assertEqual(len(module_directory()),13)
        self.assertEqual(arguments('intake',{'job':'a','source_root':str(self.root),'files':['one.md','two.md'],'revision':0}),['intake','a',str(self.root),'one.md','two.md','--revision=0'])
    def test_independent_research_and_economics_no_job(self):
        a=self.c.run_form('discover',dict(mode='competitor',market='global',language='en'))
        self.assertEqual(a,self.call('research-brief','competitor','global','en'));self.assertEqual(a[1]['research_status'],'BLOCKED_LIVE_RESEARCH')
        path=self.root/'cost.json';path.write_text(json.dumps(dict(currency='USD',price_minor=100,fee_bps=1000,unit_cost_minor=10,setup_cost_minor=0,fixed_cost_minor=0,units=2)))
        code,r=self.c.run_form('economics',{'file':str(path)})
        self.assertEqual(code,0);self.assertEqual(r['net_minor'],160);self.assertEqual(r['scenario'],'HYPOTHETICAL')
        self.assertEqual(self.c.jobs(),[])
    def test_environment_and_lifecycle_controls(self):
        code,_=self.c.run_form('setup',{'language':'ja'},confirm=lambda _:False);self.assertEqual(code,1)
        self.assertEqual(self.c.run_form('setup',{'language':'ja'},confirm=lambda _:True)[0],0)
        self.assertEqual(self.c.run_form('config',{})[1]['language'],'ja')
        self.assertEqual(self.c.run_form('create',{'job':'a'})[1]['status'],'QUEUED')
        self.assertEqual(self.c.run_form('start',{'job':'a','revision':0,'scope':'a'*64})[0],1)
        self.assertEqual(self.c.run_form('cancel',{'job':'a','revision':0,'reason':'stop'})[0],0)
        self.assertEqual(self.c.snapshot('a')['state']['status'],'CANCELLED')
        code,r=self.c.run_form('adapt',{'host':'codex','language':'ja','module':'quality'})
        self.assertEqual(code,0);self.assertEqual(r['adaptation_status'],'PLAN_ONLY');self.assertEqual(r['host_acceptance'],'NOT_RUN')
    def test_form_injection_and_workspace_boundary(self):
        for command,values in [('gui',{}),('create',{'job':'--workspace'}),('create',{'job':'a','workspace':'outside'}),('cancel',{'job':'a','revision':True,'reason':'x'}),('doctor',{'network':'false'}),('mode-route',{'module':'unknown'})]:
            with self.subTest(command=command),self.assertRaises(ValueError):self.c.run_form(command,values)
        for args in [('gui',),('init','a','--workspace',str(self.root/'outside')),('init','a','--license=elsewhere'),('init','--help')]:
            with self.assertRaises(ValueError):self.c.run(*args)
        self.assertEqual(self.c.run_form('create',{'job':'../escape'})[0],1)
        self.assertFalse((self.root/'escape').exists());self.assertEqual(self.c.jobs(),[])
    def test_handover_alias_consent_and_output(self):
        self.c.run_form('create',{'job':'a'});(self.root/'idea.md').write_text('Plan')
        self.assertEqual(self.c.run_form('intake',{'job':'a','source_root':str(self.root),'files':['idea.md']})[0],0)
        self.assertEqual(self.c.run_form('handover',{'job':'a'},confirm=lambda _:False)[0],1)
        code,result=self.c.run_form('handover',{'job':'a'},confirm=lambda _:True)
        self.assertEqual(code,0);self.assertIn('SnowRealm text handover / 2',result['text'])
        self.assertEqual(self.c.run_form('export',{'job':'a','archive':str(self.root/'a.zip')},confirm=lambda _:False)[0],1)
        self.assertFalse((self.root/'a.zip').exists())
    def test_quality_and_draft_build_same_gates(self):
        f=test_delivery.DeliveryTests('test_gate');f.setUp();self.addCleanup(f.doCleanups);c=Controller(f.f.root)
        for alias,canonical in [('validate','artifact-verify'),('audit','quality-check'),('report','quality-summary')]:
            self.assertEqual(c.run_form(alias,{'job':'a','version':'0.2.0'}),c.run(canonical,'a','0.2.0'))
        _,p=c.run_form('delivery-preview',{'job':'a','version':'0.2.0'})
        out=f.f.root/'a-BUYER-DRAFT.zip';values=dict(job='a',version='0.2.0',output=str(out),kind='buyer',sha256=p['preview_sha256'])
        self.assertEqual(c.run_form('build',values,confirm=lambda _:False)[0],1);self.assertFalse(out.exists())
        code,r=c.run_form('build',values,confirm=lambda _:True);self.assertEqual(code,0);self.assertFalse(r['release_authorized']);self.assertTrue(out.is_file())
    def test_functional_test_alias_does_not_invent_execution(self):
        f=test_acceptance.AcceptanceTests('test_cli');f.setUp();self.addCleanup(f.doCleanups);f.build();c=Controller(f.root)
        path=f.root/'observations.json';path.write_text(json.dumps(f.observations()))
        code,r=c.run_form('test',{'job':'a','version':f.version,'file':str(path)})
        self.assertEqual(code,0);self.assertEqual(r['status'],'INCOMPLETE');self.assertFalse(r['release_authorized'])
        self.assertEqual(r['observations'],'EXTERNAL_UNVERIFIED')
    def test_release_alias_preserves_human_confirmation(self):
        f=test_release.ReleaseTests('test_cli');f.setUp();self.addCleanup(f.doCleanups);c=Controller(f.root)
        for name,data in [('rights',f.rights),('attestation',f.att),('quality',f.quality)]: (f.root/(name+'.json')).write_text(json.dumps(data))
        values=dict(job='a',version=f.version,rights=str(f.root/'rights.json'),attestation=str(f.root/'attestation.json'),reviewer_key=str(f.key_path),fingerprint=f.fingerprint,quality=str(f.root/'quality.json'))
        code,p=c.run_form('release-preview',values);self.assertEqual(code,0)
        output=f.root/'workbench-RELEASE.zip';values.update(output=str(output),sha256=p['preview_sha256'])
        self.assertEqual(c.run_form('release',values,confirm=lambda _:False)[0],1);self.assertFalse(output.exists())
        code,r=c.run_form('release',values,confirm=lambda _:True);self.assertEqual(code,0);self.assertFalse(r['published'])
    @unittest.skipUnless(os.environ.get('DISPLAY'),'display unavailable')
    def test_actual_tk_independent_module_and_pricing_form(self):
        import tkinter as tk
        from tkinter import ttk
        root=tk.Tk()
        def walk(w):
            yield w
            for child in w.winfo_children():yield from walk(child)
        try:
            with patch('socket.socket.bind',side_effect=AssertionError('no local listener')):
                frame=build_window(root,self.c);root.update()
                tabs=next(w for w in walk(frame) if isinstance(w,ttk.Notebook));tabs.select(1);root.update()
                panel=frame.nametowidget(tabs.tabs()[1]);widgets=list(walk(panel))
                module=next(w for w in widgets if isinstance(w,ttk.Combobox) and any(v.endswith('[market-research]') for v in w['values']))
                module.set(next(v for v in module['values'] if v.endswith('[pricing]')))
                next(w for w in widgets if isinstance(w,ttk.Button) and w['text']=='選擇模組').invoke();root.update()
                output=next(w for w in walk(panel) if isinstance(w,tk.Text));self.assertEqual(json.loads(output.get('1.0','end'))['module'],'pricing')
                path=self.root/'cost.json';path.write_text(json.dumps(dict(currency='USD',price_minor=100,fee_bps=0,unit_cost_minor=0,setup_cost_minor=0,fixed_cost_minor=0,units=1)))
                entry=next(w for w in walk(panel) if isinstance(w,ttk.Entry) and not isinstance(w,ttk.Combobox));entry.insert(0,str(path))
                next(w for w in walk(panel) if isinstance(w,ttk.Button) and w['text']=='執行操作').invoke();root.update()
                self.assertEqual(json.loads(output.get('1.0','end'))['net_minor'],100)
                self.assertEqual(self.c.jobs(),[])
        finally:root.destroy()
