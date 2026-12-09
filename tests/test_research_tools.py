import contextlib, io, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.research_tools import brief, portfolio, scenarios, experiment, QUESTIONS
from snowrealm_factory.opportunity import MODES
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.research_store import ResearchStore
from snowrealm_factory.core_cli import main

class ResearchToolsTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.s=IntakeService(self.root);self.s.store.create('a');self.s.store.create('b')
        self.record=dict(mode='pain',market='TW',research_language='zh-TW',sources=[dict(id='E001',url='https://example.org',observed_on='2025-01-01',metric='qualitative',observation='Synthetic fixture')],candidates=[dict(id='C001',name='Example',audience='Test',problem='Test',alternatives=[],factors=dict.fromkeys(('demand','gap','feasibility','maintenance')))])
        self.plan=dict(method='waitlist',minimum_sample=10,minimum_positive=3,budget_minor=100,currency='TWD')
        self.base=dict(currency='TWD',price_minor=100,fee_bps=0,unit_cost_minor=10,setup_cost_minor=100,fixed_cost_minor=50)
    def save(self,job):
        f=self.root/'research.json';f.write_text(json.dumps(self.record));return ResearchStore(self.s).save(job,f)['research_sha256']
    def test_modes(self):
        self.assertEqual(set(QUESTIONS),MODES)
        for mode in MODES:self.assertEqual(brief(mode,'TW','zh-TW')['research_status'],'BLOCKED_LIVE_RESEARCH')
    def test_pool(self):
        with patch('snowrealm_factory.licensing.require'):
            self.save('a');self.record['candidates'][0]['name']='ＥＸＡＭＰＬＥ';self.save('b')
            p=portfolio(self.s);self.assertEqual(len(p['groups']),1);self.assertEqual(len(p['groups'][0]['observations']),2)
            self.record['market']='US';self.save('b');self.assertEqual(len(portfolio(self.s)['groups']),2)
    def test_pool_corruption(self):
        with patch('snowrealm_factory.licensing.require'):
            sha=self.save('a');(ResearchStore(self.s)._root('a')/(sha+'.json')).write_text('{}');self.assertEqual(len(portfolio(self.s)['invalid_records']),1)
    def test_community_pool_access(self):self.assertEqual(portfolio(self.s)['groups'],[])
    def test_scenarios(self):
        r=scenarios(self.base,[3000,0,2]);self.assertEqual([x['net_minor'] for x in r['results']],[-150,30,269850]);self.assertFalse(r['production_authorized'])
    def test_invalid_scenarios(self):
        for v in ([1,1],[True],[-1],[]):self.assertRaises(ValueError,scenarios,self.base,v)
    @patch('snowrealm_factory.licensing.require')
    def test_experiment(self, entitlement):
        r=experiment(self.record,'C001',self.plan);self.assertEqual(r['decision'],'NOT_RUN')
        o=dict(experiment_sha256=r['experiment_sha256'],sample=10,positive=3,spent_minor=50,sources=[dict(id='E002',url='https://example.org/results',observed_on='2025-01-02',metric='qualitative',observation='Synthetic experiment')])
        for update,status in [({},'GO_REVIEW'),({'positive':2},'NO_GO_REVIEW'),({'sample':5},'INCONCLUSIVE'),({'spent_minor':101},'NO_GO_BUDGET')]:
            q=experiment(self.record,'C001',self.plan,o|update);self.assertEqual(q['decision'],status);self.assertFalse(q['production_authorized'])
        self.assertRaises(ValueError,experiment,self.record,'C001',self.plan,o|{'sources':[]})
        self.assertRaises(ValueError,experiment,self.record,'C001',self.plan|{'minimum_positive':4},o)
    def test_cli(self):
        def call(*args):
            out=io.StringIO()
            with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.root),*args]),0)
            return json.loads(out.getvalue())
        self.assertEqual(call('research-brief','pain','TW','zh-TW')['research_status'],'BLOCKED_LIVE_RESEARCH')
        f=self.root/'scenarios.json';f.write_text(json.dumps(dict(base=self.base,volumes=[0,2])))
        self.assertEqual(call('economics-scenarios',str(f))['results'][1]['net_minor'],30)
        with patch('snowrealm_factory.licensing.require'):
            self.save('a');self.assertEqual(len(call('research-portfolio')['groups']),1)
            p=self.root/'plan.json';p.write_text(json.dumps(self.plan));self.assertEqual(call('research-experiment',str(self.root/'research.json'),'C001',str(p))['decision'],'NOT_RUN')
