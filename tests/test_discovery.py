"""Standalone research acceptance. All complete favorable cases are synthetic."""
import base64
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from snowrealm_factory import licensing
from snowrealm_factory.core_cli import main
from snowrealm_factory.discovery import (DIMENSIONS, CLAIMS, start_research, report,
    select_review, ResearchLibrary, read_dossier)
from snowrealm_factory.gui import Controller
from snowrealm_factory.research_tools import experiment
from snowrealm_factory.interaction import ModuleSessions, execute_form
from snowrealm_factory.opportunity import MODES


def claim(text='Synthetic QA claim',refs=(),status=None):
    return {'status':status or ('SOURCE_REPORTED' if refs else 'UNKNOWN'),'text':text,'source_ids':list(refs)}


def source(identifier,metric,text):
    return {'id':identifier,'metric':metric,'observation':text,
            'url':'https://example.org/qa/'+identifier,'observed_on':'2025-01-01'}


def matrix():
    result=[]
    for i,dimension in enumerate(DIMENSIONS,1):
        result.append({'id':f'R{i:03}','dimension':dimension,'requirement':'Synthetic requirement '+dimension,
          'mandatory':True,'user_status':'SKIPPED','resolution':'PLAN','source_ids':[],
          'plan':{'method':'testing' if dimension=='safety' else 'learning',
                  'responsible':'USER','prerequisite':'Review actual inputs','minutes':30,'cost_minor':0,
                  'deliverable':'Synthetic deliverable','acceptance':'Check known fixture',
                  'source_ids':[],'residual_risk':'Actual implementation not tested'}})
    return result


def competitor(name,pricing,ref,price_ref,amount):
    return {'name':name,'source_id':ref,'pricing':pricing,
            'features':claim('Synthetic advertised functions',[ref]),
            'limitations':claim('Actual limits not independently tested'),
            'difference':claim('Proposed distinction only',status='HYPOTHESIS'),
            'price':None if price_ref is None else {'currency':'USD','minor':amount,
                  'basis':'free' if pricing=='free' else 'monthly','source_id':price_ref}}


def fixture():
    record={'mode':'competitor','market':'global','research_language':'en',
            'sources':[source('E001','qualitative','Synthetic stated demand and free product'),
                       source('E002','qualitative','Synthetic paid product'),
                       source('E003','price','Synthetic monthly price'),
                       source('E004','sales','Synthetic sales report; test only')],
            'candidates':[{'id':'C001','name':'Fixture planner','audience':'Synthetic audience',
                           'problem':'Synthetic problem','alternatives':[
                               {'name':'Free fixture','pricing':'free','source_id':'E001'},
                               {'name':'Paid fixture','pricing':'paid','source_id':'E002'}],
                           'factors':{k:{'score':5,'source_ids':['E001'],'rationale':'Synthetic score'}
                                      for k in ('demand','gap','feasibility','maintenance')}}]}
    assessment={'candidate_id':'C001','claims':{k:claim(refs=['E001']) for k in CLAIMS},
                'competitors':[competitor('Free fixture','free','E001',None,0),
                               competitor('Paid fixture','paid','E002','E003',1000)],
                'capabilities':matrix(),
                'tools':[{'name':'Text host','mandatory':True,'cost':'FREE','access':'REPORTED',
                          'source_ids':['E001'],'limitation':'Synthetic reported access'}],
                'safety':{'domain':'GENERAL','qualification':'NOT_REQUIRED','review':'NOT_REQUIRED',
                          'jurisdiction':'Unspecified synthetic market','responsibility':'Human',
                          'restriction':'Ordinary text planning only','alternative':'Narrow to harmless planning',
                          'source_ids':[]},
                'economics':{'base':{'currency':'USD','price_minor':1000,'fee_bps':1000,
                                     'unit_cost_minor':0,'setup_cost_minor':0,'fixed_cost_minor':0},
                             'volumes':[0,10],'learning_cost_minor':0,'verification_cost_minor':0,
                             'maintenance_cost_minor':0,'assumptions':'Hypothetical; no real sales forecast'},
                'experiment_plan':{'method':'manual_demo','minimum_sample':3,'minimum_positive':2,'budget_minor':0,'currency':'USD'},
                'experiment_observations':None}
    return {'version':1,'research':record,'constraints':{'budget_minor':0,'currency':'USD','free_ai_only':True},'assessments':[assessment]}


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.key=Ed25519PrivateKey.generate();self.pub=self.root/'public.pem';self.license=self.root/'license.json'
        self.pub.write_bytes(self.key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        original=licensing.verify
        p=patch.object(licensing,'verify',side_effect=lambda path:original(path,self.pub));p.start();self.addCleanup(p.stop)
        self.issue()
    def issue(self,**kw):
        claims={'product':licensing.PRODUCT,'edition':'professional','license_id':'fixture','release_series':licensing.RELEASE_SERIES}|kw
        self.license.write_text(json.dumps({'payload':claims,'signature':base64.b64encode(self.key.sign(licensing.canonical(claims))).decode()}))
    def ready(self):
        d=fixture();a=d['assessments'][0]
        trial=experiment(d['research'],'C001',a['experiment_plan'],license_path=self.license)
        a['experiment_observations']={'experiment_sha256':trial['experiment_sha256'],'sample':3,'positive':2,'spent_minor':0,
                                      'sources':[source('E005','qualitative','Synthetic demo result, not real sales')]}
        return d
    def evaluate(self,d):
        return report(d,license_path=self.license)['candidates'][0]
    def write(self,d,name='dossier.json'):
        p=self.root/name;p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8');return p
    def call(self,*args,confirm=None):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            rc=main(['--workspace',str(self.root),'--license',str(self.license),*args],confirm=confirm)
        return rc,json.loads(out.getvalue())
    def test_market_first_all_unknown_and_zero_budget(self):
        for mode in MODES:
            r=start_research(mode=mode,language='zh-TW',answers={'skills':{'status':'NONE'},
               'assets':{'status':'UNKNOWN'},'consumption':{'status':'SKIPPED'},'familiar_things':{'status':'UNKNOWN'}},
               limits={'budget_minor':0,'currency':'USD','free_ai_only':True})
            self.assertEqual(r['route'],'MARKET_FIRST');self.assertEqual(r['research_status'],'BLOCKED_LIVE_RESEARCH')
            self.assertEqual(r['profile']['ability_verification'],'NOT_RUN')
            self.assertEqual(len(r['profile']['answers']),4)
            self.assertEqual(len(r['profile']['unanswered_fields']),4)
            self.assertFalse(r['production_authorized']);self.assertFalse(r['automatic_spending'])
        self.assertEqual(start_research(network_verified=True)['research_status'],'READY_TO_RESEARCH')
        self.assertTrue(start_research(network_verified=True)['candidate_hypotheses_only'])
        with self.assertRaises(ValueError):start_research(answers={'skills':{'status':'VERIFIED'}})
        self.assertEqual(self.call('discovery-start','--language','ja')[1]['route'],'MARKET_FIRST')

    def test_unanswered_discovery_profile_is_not_marked_skipped(self):
        result=start_research(language='zh-TW')
        self.assertEqual(result['profile']['answers'],{})
        self.assertEqual(len(result['profile']['unanswered_fields']),8)
        self.assertEqual(result['profile']['answered_fields'],[])
        self.assertEqual(result['profile']['ability_verification'],'NOT_RUN')

        rc, cli_result=self.call('discovery-start','--language','zh-TW')
        self.assertEqual(rc,0)
        self.assertEqual(cli_result['profile']['answers'],{})
        self.assertEqual(len(cli_result['profile']['unanswered_fields']),8)
        self.assertEqual(cli_result['research_status'],'BLOCKED_LIVE_RESEARCH')
        self.assertFalse(cli_result['production_authorized'])
    def test_missing_trial_and_sources_are_blocked_not_sales(self):
        d=fixture();d['assessments'][0]['claims']['willingness']=claim('Unknown buyer willingness')
        r=self.evaluate(d)
        self.assertEqual(r['score'],100);self.assertEqual(r['decision'],'BLOCKED')
        self.assertIn('MISSING_WILLINGNESS',r['missing_evidence'])
        self.assertIn('DEMAND_EXPERIMENT_NOT_RUN',r['missing_evidence'])
        self.assertEqual(r['evidence_status'],'EXTERNAL_UNVERIFIED')
    def test_complete_synthetic_review_and_confirmation(self):
        d=self.ready();r=report(d,license_path=self.license);self.assertEqual(r['candidates'][0]['decision'],'GO_REVIEW')
        self.assertEqual(r['candidates'][0]['economics']['results'][0]['units'],0)
        self.assertEqual(r['candidates'][0]['economics']['results'][1]['net_minor'],9000)
        sha=r['dossier_sha256']
        with self.assertRaises(PermissionError):select_review(d,'C001',expected_sha256=sha,confirm=lambda _:False,license_path=self.license)
        selected=select_review(d,'C001',expected_sha256=sha,confirm=lambda _:True,license_path=self.license)
        self.assertEqual(selected['selection'],'USER_CONFIRMED_REVIEW_ONLY');self.assertFalse(selected['production_authorized'])
        self.assertFalse((self.root/'jobs').exists())
    def test_unfillable_capability_and_high_risk_override_score(self):
        for domain in ('MEDICAL','LEGAL','INVESTMENT','ENGINEERING_SAFETY','OTHER_HIGH_RISK'):
            d=self.ready();a=d['assessments'][0];a['safety'].update(domain=domain,qualification='REQUIRED',review='REQUIRED')
            r=self.evaluate(d);self.assertEqual(r['decision'],'BLOCKED');self.assertEqual(r['score'],100)
            a['safety']['review']='UNAVAILABLE';self.assertEqual(self.evaluate(d)['decision'],'NO_GO')
            a['safety']['review']='NOT_REQUIRED'
            with self.assertRaises(ValueError):self.evaluate(d)
        d=self.ready();a=d['assessments'][0];a['capabilities'][0].update(resolution='UNFILLABLE',plan=None)
        r=self.evaluate(d);self.assertEqual(r['decision'],'NO_GO')
        self.assertIn('UNFILLABLE_MANDATORY_CAPABILITY',r['hard_blocks'])
        with self.assertRaises(PermissionError):select_review(d,'C001',expected_sha256=report(d,license_path=self.license)['dossier_sha256'],confirm=lambda _:True,license_path=self.license)
    def test_budget_paid_tool_and_unknown_cost(self):
        for mutate,decision,reason in (
            (lambda d:d['assessments'][0]['tools'][0].update(cost='PAID'),'NO_GO','PAID_TOOL_REQUIRED'),
            (lambda d:d['assessments'][0]['tools'][0].update(access='UNKNOWN'),'BLOCKED','TOOL_ACCESS_OR_COST_UNKNOWN'),
            (lambda d:d['assessments'][0]['capabilities'][0]['plan'].update(cost_minor=1),'NO_GO','BUDGET_EXCEEDED'),
            (lambda d:d['assessments'][0]['capabilities'][0]['plan'].update(cost_minor=None),'BLOCKED','BUDGET_OR_COST_UNKNOWN')):
            d=self.ready();mutate(d);r=self.evaluate(d)
            self.assertEqual(r['decision'],decision);self.assertIn(reason,r['hard_blocks']+r['missing_evidence'])
    def test_proxy_rejected_for_willingness_and_prices(self):
        d=fixture();d['research']['sources'].append(source('E006','rank','Popularity only'))
        d['assessments'][0]['claims']['willingness']=claim('Not a sale',['E006'])
        with self.assertRaises(ValueError):self.evaluate(d)
        d=fixture();d['assessments'][0]['competitors'][1]['price']['source_id']='E001'
        with self.assertRaises(ValueError):self.evaluate(d)
        d=fixture();d['assessments'][0]['competitors'].pop()
        with self.assertRaises(ValueError):self.evaluate(d)
    def test_matrix_no_waiver_or_forged_verification(self):
        for mutate in (lambda a:a['capabilities'].pop(),
                       lambda a:a['capabilities'][0].update(user_status='VERIFIED'),
                       lambda a:a['capabilities'][0].update(resolution='NOT_REQUIRED',plan=None),
                       lambda a:a['capabilities'][-1]['plan'].update(responsible='AI_ASSISTED'),
                       lambda a:a['tools'][0].update(access='VERIFIED')):
            d=fixture();mutate(d['assessments'][0])
            with self.assertRaises(ValueError):self.evaluate(d)
    def test_library_and_session_without_product_job(self):
        d=fixture();p=self.write(d);lib=ResearchLibrary(self.root,self.license)
        r=lib.save(d);sha=r['dossier_sha256'];self.assertEqual(lib.save(d),r)
        self.assertEqual(ResearchLibrary(self.root,self.license).load(sha),r)
        self.assertEqual(len(lib.list()['records']),1)
        c=Controller(self.root,self.license)
        self.assertEqual(c.run_form('commercial-report',{'file':str(p)})[1],r)
        s=ModuleSessions(self.root);sid=s.open('commercial-assessment','en','expert')['session_id']
        r2=s.run(sid,{'command':'commercial-report','values':{'file':str(p)}},revision=0,license_path=self.license)
        self.assertEqual(r2['history'][0]['result'],r)
        s.action(sid,'SAVE',revision=1)
        self.assertEqual(list((self.root/'jobs').iterdir()),[])
        self.assertEqual(self.call('library-list')[1]['records'][0]['sha256'],sha)
        (lib.root/(sha+'.json')).write_text('{}')
        self.assertEqual(lib.list()['records'][0]['status'],'INVALID')
    def test_digest_change_during_confirmation_and_expiry(self):
        d=self.ready();sha=report(d,license_path=self.license)['dossier_sha256']
        def change(_):
            d['assessments'][0]['safety']['restriction']='New scope';return True
        with self.assertRaises(ValueError):select_review(d,'C001',expected_sha256=sha,confirm=change,license_path=self.license)
        d=self.ready();sha=report(d,license_path=self.license)['dossier_sha256']
        def expire(_):
            self.issue(expires_at='2000-01-01T00:00:00Z');return True
        with self.assertRaises(PermissionError):select_review(d,'C001',expected_sha256=sha,confirm=expire,license_path=self.license)
    def test_untrusted_json_and_edition(self):
        p=self.root/'bad.json';p.write_text('{"version":1,"version":1}')
        with self.assertRaises(ValueError):read_dossier(p)
        self.issue(edition='community')
        with self.assertRaises(PermissionError):report(fixture(),license_path=self.license)
        with self.assertRaises(PermissionError):ResearchLibrary(self.root,self.license).save(fixture())
    def test_form_selection_no_automatic_production(self):
        p=self.write(self.ready());r=self.call('commercial-report',str(p))[1]
        proposal={'command':'commercial-select','values':{'file':str(p),'candidate':'C001','sha256':r['dossier_sha256']}}
        denied=execute_form(self.root,proposal,authorize=lambda _:True,confirm=lambda _:False,license_path=self.license)
        self.assertNotEqual(denied['exit_code'],0)
        accepted=execute_form(self.root,proposal,authorize=lambda _:True,confirm=lambda _:True,license_path=self.license)
        self.assertEqual(accepted['exit_code'],0);self.assertFalse(accepted['result']['production_authorized'])
        self.assertEqual(list((self.root/'jobs').iterdir()),[])

    def test_ten_candidate_ranked_by_gate_before_score(self):
        d=fixture();base_c=d['research']['candidates'][0];base_a=d['assessments'][0]
        for n in range(2,11):
            c=copy.deepcopy(base_c);a=copy.deepcopy(base_a);key=f'C{n:03}'
            c['id']=key;c['name']='Fixture '+str(n);a['candidate_id']=key
            if n==2:
                for factor in c['factors'].values():factor['score']=1
            if n==3:a['capabilities'][0].update(resolution='UNFILLABLE',plan=None)
            d['research']['candidates'].append(c);d['assessments'].append(a)
        # Bind the experiment identity to the full immutable research record.
        for a in d['assessments']:
            if a['candidate_id']!='C002':continue
            trial=experiment(d['research'],a['candidate_id'],a['experiment_plan'],license_path=self.license)
            a['experiment_observations']={'experiment_sha256':trial['experiment_sha256'],'sample':3,'positive':2,
                 'spent_minor':0,'sources':[source('E005','qualitative','Synthetic experiment')]}
        r=report(d,license_path=self.license)
        self.assertEqual(len(r['candidates']),10)
        self.assertEqual(r['candidates'][0]['candidate_id'],'C002')
        self.assertEqual(r['candidates'][0]['decision'],'GO_REVIEW')
        self.assertEqual(r['candidates'][0]['score'],20)
        self.assertEqual(r['candidates'][-1]['candidate_id'],'C003')
        self.assertEqual(r['candidates'][-1]['score'],100)
        self.assertEqual(r['candidates'][-1]['decision'],'NO_GO')
        self.assertEqual(len(ResearchLibrary(self.root,self.license).save(d)['candidates']),10)

    def test_unknown_comparison_risk_and_mandatory_safety(self):
        d=self.ready();d['assessments'][0]['competitors'][1]['price']=None
        self.assertIn('COMPETITOR_COMPARISON_INCOMPLETE',self.evaluate(d)['missing_evidence'])
        d=self.ready();d['assessments'][0]['claims']['risks']=claim('Unknown')
        self.assertIn('RISK_ASSESSMENT_MISSING',self.evaluate(d)['missing_evidence'])
        d=self.ready();d['assessments'][0]['capabilities'][-1]['mandatory']=False
        with self.assertRaises(ValueError):self.evaluate(d)
        self.assertEqual(start_research(idea='  ')['route'],'MARKET_FIRST')

    def test_experiment_does_not_accept_rank_as_response(self):
        d=self.ready()
        d['assessments'][0]['experiment_observations']['sources'][0]['metric']='rank'
        with self.assertRaises(ValueError):self.evaluate(d)
