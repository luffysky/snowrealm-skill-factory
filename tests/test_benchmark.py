import contextlib, io, json, unittest
import test_quality
from snowrealm_factory.benchmark import evaluate, read_suite, summary
from snowrealm_factory.core_cli import main

class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        # Reuse the established synthetic product and approved scope fixture.
        fixture=test_quality.QualityTests('test_static');fixture.setUp();self.addCleanup(fixture.doCleanups)
        self.f=fixture;self.s=fixture.s;self.job=fixture.job
        self.suite=dict(protocol='SRF-BENCHMARK/1',manifest_sha256=fixture.manifest,
            profile=dict(model='fixture-model',toolset='none',settings='fixed'),
            baseline=dict(kind='no_skill',name='plain',version='1'),
            cases=[dict(id='case1',input='one',expected_output='correct',repetitions=2)],trials=[])
        for i in (1,2):
            for name,text in [('base','wrong'),('skill','correct')]:
                (self.job/f'evidence/{name}{i}.txt').write_text(text)
            self.suite['trials'].append(dict(case_id='case1',repetition=i,baseline=dict(status='COMPLETED',output=f'evidence/base{i}.txt'),candidate=dict(status='COMPLETED',output=f'evidence/skill{i}.txt')))
    def run_suite(self): return evaluate(self.s,'a','0.1.0',self.suite)
    def test_complete(self):
        r=self.run_suite();self.assertEqual(r['candidate_score_percent'],100);self.assertEqual(r['delta_percentage_points'],100);self.assertFalse(r['release_authorized']);self.assertEqual(r['observations'],'EXTERNAL_UNVERIFIED')
    def test_incomplete(self):
        self.suite['trials'].pop();r=self.run_suite();self.assertEqual(r['completed_pairs'],1);self.assertIsNone(r['candidate_score_percent']);self.assertEqual(r['rows'][1]['candidate']['status'],'NOT_RUN')
    def test_error(self):
        self.suite['trials'][0]['candidate']['status']='ERROR';self.assertEqual(self.run_suite()['candidate_score_percent'],50)
    def test_bad_manifest(self): self.suite['manifest_sha256']='0'*64;self.assertRaises(ValueError,self.run_suite)
    def test_duplicate_trial(self): self.suite['trials'].append(self.suite['trials'][0]);self.assertRaises(ValueError,self.run_suite)
    def test_reused_output(self): self.suite['trials'][1]['candidate']['output']='evidence/skill1.txt';self.assertRaises(ValueError,self.run_suite)
    def test_missing_output(self): (self.job/'evidence/skill1.txt').unlink();self.assertRaises(ValueError,self.run_suite)
    def test_stale_summary(self):
        self.f.rec();self.f.rec('S05-T001');self.f.e.write_text('changed');r=summary(self.s,'a','0.1.0');self.assertEqual(r['stored_progress']['done'],2);self.assertEqual(r['current_evidence_progress']['done'],0);self.assertEqual(len(r['stale_tasks']),2);self.assertEqual(self.s._read(self.job)['tasks'][0]['status'],'PASS')
    def test_cli(self):
        p=self.f.root/'suite.json';p.write_text(json.dumps(self.suite));out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.f.root),'benchmark-report','a','0.1.0',str(p)]),0)
        self.assertEqual(json.loads(out.getvalue())['status'],'COMPLETE')
    def test_duplicate_keys(self):
        p=self.f.root/'suite.json';p.write_text('{"protocol":1,"protocol":2}');self.assertRaises(ValueError,read_suite,p)
