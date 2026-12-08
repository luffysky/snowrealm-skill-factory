import contextlib, io, json, unittest
from unittest.mock import patch
import test_acceptance
from snowrealm_factory.quality_score import benchmark_plan, score
from snowrealm_factory.core_cli import main


class QualityScoreTests(unittest.TestCase):
    def setUp(self):
        f=test_acceptance.AcceptanceTests('test_case_plan_from_approved_blueprint');f.setUp();self.addCleanup(f.doCleanups)
        self.f=f;f.build();self.s=f.s
        self.config=dict(profile=dict(model='fixture',toolset='none',settings='fixed'),baseline=dict(kind='free_competitor',name='fixture competitor',version='1'),repetitions=2)
        p=self.plan();self.a=f.observations();self.b=dict(plan_sha256=p['plan_sha256'],trials=[])
        for c in p['benchmark']['cases']:
            cid=c['id']; expected=c['expected_output']; path=f'{cid}-functional.txt'
            (f.e/path).write_text(expected);self.a['results'].append(dict(id=cid,status='COMPLETED',output='evidence/'+path))
            for rep in (1,2):
                row=dict(case_id=cid,repetition=rep)
                for arm in ('baseline','candidate'):
                    name=f'{cid}-{rep}-{arm}.txt';(f.e/name).write_text(expected if arm=='candidate' else 'wrong')
                    row[arm]=dict(status='COMPLETED',output='evidence/'+name)
                self.b['trials'].append(row)
    def plan(self):return benchmark_plan(self.s,'a',self.f.version,self.config)
    def score(self):return score(self.s,'a',self.f.version,self.config,self.a,self.b)
    def test_approved_cases(self):
        p=self.plan();self.assertEqual([c['id'] for c in p['benchmark']['cases']],['R001','R002']);self.assertEqual(p['expected_pairs'],4);self.assertEqual(p['execution'],'NOT_RUN')
    def test_match_not_release(self):
        r=self.score();self.assertEqual(r['recorded_score_percent'],100);self.assertEqual(r['status'],'READY_FOR_INDEPENDENT_REVIEW');self.assertFalse(r['release_authorized']);self.assertEqual(r['observations'],'EXTERNAL_UNVERIFIED')
    def test_incomplete_not_scored(self):
        self.b['trials'].pop();r=self.score();self.assertIsNone(r['recorded_score_percent']);self.assertIn('PAIRED_INCOMPLETE',r['blockers'])
    def test_failure_cannot_be_averaged_away(self):
        self.b['trials'][0]['candidate']['status']='ERROR';r=self.score();self.assertEqual(r['recorded_score_percent'],87.5);self.assertEqual(r['status'],'BLOCKED');self.assertIn('CANDIDATE_NOT_ALL_PASS',r['blockers'])
    def test_functional_failure(self):
        self.a['results'][0]['status']='ERROR';self.assertIn('FUNCTIONAL_NOT_MATCHED',self.score()['blockers'])
    def test_plan_change(self):
        self.config['profile']['model']='other';self.assertRaises(ValueError,self.score)
    def test_repetitions(self):
        for n in (1,True,11):
            self.config['repetitions']=n;self.assertRaises(ValueError,self.plan)
    def test_cli(self):
        paths=[]
        for name,data in [('config',self.config),('functional',self.a),('benchmark',self.b)]:
            p=self.f.root/(name+'.json');p.write_text(json.dumps(data));paths.append(str(p))
        out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.f.root),'quality-score','a',self.f.version,*paths]),0)
        self.assertEqual(json.loads(out.getvalue())['recorded_score_percent'],100)

    def test_failed_candidate_repair_and_new_version(self):
        self.b['trials'][0]['candidate']['status']='ERROR'
        old=self.score();self.assertEqual(old['repairs'][0]['arm'],'candidate')
        self.f.product['files'][1]['content']='Updated instructions.'
        self.f.build('0.2.0')
        self.assertRaises(ValueError,self.score)
        self.a=self.f.observations();self.b=dict(plan_sha256=self.plan()['plan_sha256'],trials=[])
        pending=self.score();self.assertEqual(pending['status'],'BLOCKED');self.assertIsNone(pending['recorded_score_percent'])
        self.assertNotEqual(old['manifest_sha256'],pending['manifest_sha256'])
        self.assertEqual(len(pending['repairs']),10)
    def test_missing_entitlement(self):
        with patch('snowrealm_factory.licensing.require',side_effect=PermissionError('fixture denial')):
            self.assertRaises(PermissionError,self.score)
    def test_output_recheck(self):
        from snowrealm_factory.quality_score import paired
        def change(*args,**kwargs):
            result=paired(*args,**kwargs)
            (self.f.e/'R001-functional.txt').write_text('changed')
            return result
        with patch('snowrealm_factory.quality_score.paired',side_effect=change):
            self.assertRaises(ValueError,self.score)
