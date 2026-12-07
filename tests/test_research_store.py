import tempfile, unittest, json, contextlib, io
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.research_store import ResearchStore
from snowrealm_factory.navigation import next_action
from snowrealm_factory.economics import evaluate
from snowrealm_factory.core_cli import main

class ResearchStoreTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.s=IntakeService(self.root);self.s.store.create('a');self.r=ResearchStore(self.s)
        self.p={'mode':'pain','market':'TW','research_language':'zh-TW','sources':[], 'candidates':[{'id':'C001','name':'Example','audience':'Test','problem':'Test','alternatives':[],'factors':dict.fromkeys(('demand','gap','feasibility','maintenance'))}]}
        self.file=self.root/'research.json';self.mock=patch('snowrealm_factory.licensing.require');self.mock.start();self.addCleanup(self.mock.stop)
    def save(self):
        self.file.write_text(json.dumps(self.p));return self.r.save('a',self.file)['research_sha256']
    def test_history_idempotence(self):
        a=self.save();self.assertEqual(a,self.save());self.p['candidates'][0]['problem']='Updated';b=self.save();self.assertNotEqual(a,b);self.assertEqual(len(self.r.history('a')['research']),2)
        self.assertEqual(self.r.compare('a',a,b)['changed'],['example'])
    def test_comparison_context(self):
        a=self.save();self.p['market']='US';b=self.save();self.assertRaises(ValueError,self.r.compare,'a',a,b)
    def test_integrity(self):
        a=self.save();(self.r._root('a')/(a+'.json')).write_text('{}');self.assertEqual(self.r.history('a')['research'][0]['status'],'INVALID');self.assertRaises(ValueError,self.r.promote,'a',a,'C001',confirm=lambda _:True)
    def test_promote(self):
        a=self.save();self.assertRaises(PermissionError,self.r.promote,'a',a,'C001',confirm=lambda _:False);self.assertFalse((self.s.store.directory('a')/'planning.json').exists())
        r=self.r.promote('a',a,'C001',confirm=lambda _:True);self.assertFalse(r['production_authorized']);self.assertEqual(next_action(self.s,'a')['next'],'REVIEW_REQUIREMENTS')
        d=self.s._read(self.s.store.directory('a'));self.assertIsNone(d['approval']);self.assertIn(a,d['intake']['documents'][0]['content']);self.assertRaises(ValueError,self.r.promote,'a',a,'C001',confirm=lambda _:True)
    def test_cancel_during_confirmation(self):
        a=self.save()
        def consent(_):self.s.store.apply('a','cancel',expected_revision=0,reason='stop');return True
        self.assertRaises(ValueError,self.r.promote,'a',a,'C001',confirm=consent)
    def test_invalid_digest(self):self.assertRaises(ValueError,self.r.promote,'a','../x','C001',confirm=lambda _:True)
    def test_cli(self):
        self.file.write_text(json.dumps(self.p))
        def call(*args):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):rc=main(['--workspace',str(self.root),*args],confirm=lambda _:True)
            self.assertEqual(rc,0);return json.loads(out.getvalue())
        a=call('research-save','a',str(self.file))['research_sha256'];self.assertEqual(len(call('research-history','a')['research']),1)
        self.assertEqual(call('research-compare','a',a,a)['changed'],[]);self.assertFalse(call('research-promote','a','C001','--sha256',a)['production_authorized'])

class EconomicsTests(unittest.TestCase):
    def setUp(self):self.p=dict(currency='TWD',price_minor=10000,fee_bps=1000,unit_cost_minor=2000,setup_cost_minor=20000,fixed_cost_minor=10000,units=5)
    def test_margin(self):
        r=evaluate(self.p);self.assertEqual(r['contribution_per_unit_minor'],7000);self.assertEqual(r['break_even_units'],5);self.assertEqual(r['net_minor'],5000)
    def test_no_margin(self):self.p['unit_cost_minor']=10000;self.assertIsNone(evaluate(self.p)['break_even_units'])
    def test_rounding(self):self.p.update(price_minor=101,fee_bps=100);self.assertEqual(evaluate(self.p)['fee_per_unit_minor'],2)
    def test_invalid(self):
        for k,v in [('units',True),('fee_bps',10001),('price_minor',-1),('currency','')]:
            with self.subTest(k=k):self.assertRaises(ValueError,evaluate,self.p|{k:v})
    def test_zero(self):self.p.update(units=0,setup_cost_minor=0,fixed_cost_minor=0);self.assertEqual(evaluate(self.p)['break_even_units'],0)
