import copy,unittest
from unittest.mock import patch
from snowrealm_factory.opportunity import validate,select,MODES
from snowrealm_factory.host_adapter import start

class OpportunityTests(unittest.TestCase):
    def setUp(self):
        self.r={'mode':'pain','market':'JP','research_language':'ja','sources':[{'id':'E001','url':'https://example.org','observed_on':'2025-01-01','metric':'reviews','observation':'Synthetic fixture; not real research'}],'candidates':[{'id':'C001','name':'Example','audience':'Test','problem':'Test','alternatives':[{'name':'Demo','pricing':'free','source_id':'E001'}],'factors':dict.fromkeys(('demand','gap','feasibility','maintenance'))}]}
    def test_modes(self): self.assertEqual(len(MODES),12)
    def test_unknown(self):
        c=validate(self.r)['candidates'][0];self.assertIsNone(c['score']);self.assertEqual(len(c['missing']),4);self.assertFalse(c['paid_alternative_recorded'])
    def test_complete(self):
        self.r['candidates'][0]['factors']={k:dict(score=4,source_ids=['E001'],rationale='fixture') for k in self.r['candidates'][0]['factors']};self.assertEqual(validate(self.r)['candidates'][0]['score'],80)
    def test_source_required(self):
        self.r['candidates'][0]['factors']['demand']=dict(score=4,source_ids=[],rationale='unsupported');self.assertRaises(ValueError,validate,self.r)
    def test_bad_metric(self):
        self.r['sources'][0]['metric']='purchases_from_reviews';self.assertRaises(ValueError,validate,self.r)
    def test_duplicate(self):
        c=copy.deepcopy(self.r['candidates'][0]);c.update(id='C002',name=' example ');self.r['candidates'].append(c);self.assertRaises(ValueError,validate,self.r)
    def test_no_source(self):
        self.r['sources']=[];self.r['candidates'][0]['alternatives']=[];self.assertEqual(validate(self.r)['candidates'][0]['evidence_status'],'UNVERIFIED_RESEARCH_INPUT')
    def test_edition(self):
        self.assertRaises(PermissionError,select,self.r,'C001',expected_sha256=validate(self.r)['research_sha256'],confirm=lambda _:True)
    @patch('snowrealm_factory.opportunity.licensing.require')
    def test_selection(self,_):
        sha=validate(self.r)['research_sha256'];self.assertRaises(PermissionError,select,self.r,'C001',expected_sha256=sha,confirm=lambda _:False);self.assertFalse(select(self.r,'C001',expected_sha256=sha,confirm=lambda _:True)['production_authorized'])
    @patch('snowrealm_factory.opportunity.licensing.require')
    def test_changed(self,_):
        sha=validate(self.r)['research_sha256']
        def consent(_):self.r['market']='US';return True
        self.assertRaises(ValueError,select,self.r,'C001',expected_sha256=sha,confirm=consent)
    def test_host_unknown(self):
        p=start('chatgpt');self.assertEqual(p['capabilities']['network'],'UNKNOWN');self.assertFalse(p['production_authorized'])
    def test_host_report(self):
        p=start('claude',reports={'network':'VERIFIED'});self.assertEqual(p['capabilities']['network'],'REPORTED');self.assertFalse(p['can_research_live'])
    def test_host_probe(self):
        p=start('other',probes={'network':lambda:True});self.assertTrue(p['can_research_live']);self.assertFalse(p['mobile_app_required'])
    def test_cli(self):
        import tempfile, json, io, contextlib
        from pathlib import Path
        from snowrealm_factory.core_cli import main
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'research.json';p.write_text(json.dumps(self.r))
            def call(*args,confirm=None):
                out=io.StringIO()
                with contextlib.redirect_stdout(out):code=main(['--workspace',tmp,*args],confirm=confirm)
                return code,json.loads(out.getvalue())
            code,r=call('research-preview',str(p));self.assertEqual(code,0)
            args=('research-select',str(p),'C001','--sha256',r['research_sha256'])
            self.assertEqual(call(*args,confirm=lambda _:True)[0],1)
            with patch('snowrealm_factory.opportunity.licensing.require'):
                self.assertFalse(call(*args,confirm=lambda _:True)[1]['production_authorized'])
    def test_duplicate_json(self):
        import tempfile
        from pathlib import Path
        from snowrealm_factory.opportunity import read_record
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'research.json';p.write_text('{"mode":"pain","mode":"market"}')
            self.assertRaises(ValueError,read_record,p)

    def test_metric_categories_and_dates(self):
        from datetime import date, timedelta
        from snowrealm_factory.opportunity import METRICS
        self.assertEqual(METRICS,set('sales rank reviews downloads users price qualitative estimate'.split()))
        for metric in METRICS:
            self.r['sources'][0]['metric']=metric
            self.assertIsNone(validate(self.r)['candidates'][0]['score'])
        self.r['sources'][0]['observed_on']=(date.today()+timedelta(days=1)).isoformat()
        self.assertRaises(ValueError,validate,self.r)
        self.r['sources'][0]['observed_on']='2025-01-01'
        self.r['sources'][0]['url']='not-a-source'
        self.assertRaises(ValueError,validate,self.r)
