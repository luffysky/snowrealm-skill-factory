"""Actual fixed synthetic QA executions; no arbitrary user scripts executed."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from snowrealm_factory import test_capture,rights_review
from snowrealm_factory.acceptance import evaluate
from snowrealm_factory.product_artifacts import verify_artifacts
from snowrealm_factory.release import review_request
from snowrealm_factory.production_gate import begin
import test_production_modes as modes_fixture
import test_release as release_fixture

# Deliberately original known fixture. Exact bytes are checked before execution.
SCRIPT='''import json
import sys

def count(text):
    if text == "INVALID":
        return {"error":"INVALID_INPUT"}
    return {"count":sum(bool(line.strip()) for line in text.splitlines())}

if __name__ == "__main__":
    sys.stdout.buffer.write((json.dumps(count(sys.stdin.buffer.read().decode("utf-8")),separators=(",",":"))+"\\n").encode("utf-8"))
'''
BUG=SCRIPT.replace('bool(line.strip())','bool(line)')


class QualityCaptureTests(unittest.TestCase):
    def setUp(self):
        f=modes_fixture.ModeTests('test_create_multilingual_standalone_and_transfer')
        f.setUp();self.addCleanup(f.doCleanups);self.f=f
        self.s=f.s;self.root=f.root;self.license=f.license
        feature=f.p['features'][0];feature['expected_output']='{"count":2}\n'
        feature['examples']=[
            {'id':'boundary','kind':'boundary','level':'unit','input':'   ','expected_output':'{"count":0}\n'},
            {'id':'error','kind':'error','level':'integration','input':'INVALID','expected_output':'{"error":"INVALID_INPUT"}\n'},
            {'id':'unicode','kind':'normal','level':'unit','input':'繁體\n简体','expected_output':'{"count":2}\n'},
            {'id':'empty','kind':'boundary','level':'integration','input':'','expected_output':'{"count":0}\n'}]
        next(x for x in f.art['files'] if x['path']=='scripts/count.py')['content']=SCRIPT
        self.observed=[]

    def build(self,bug=False):
        if bug:next(x for x in self.f.art['files'] if x['path']=='scripts/count.py')['content']=BUG
        p=self.f.run_mode('CREATE',self.f.row());scope,rev=self.f.start(p);self.f.build(scope,rev)
        return scope,rev

    def adapter(self,case,payload):
        self.assertNotIn('expected_output',case)
        raw=payload['scripts/count.py']
        self.assertIn(raw,(SCRIPT.encode(),BUG.encode()))
        # Execute only the exact original QA fixture in a fresh directory.
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'count.py';path.write_bytes(raw)
            env={**os.environ,'PYTHONPATH':''}
            if case['level']=='unit':
                cmd=[sys.executable,'-I','-B','-c',
                     'import runpy,json,sys; f=runpy.run_path(sys.argv[1]); sys.stdout.buffer.write((json.dumps(f["count"](sys.stdin.buffer.read().decode("utf-8")),separators=(",",":"))+"\\n").encode("utf-8"))',str(path)]
            else:cmd=[sys.executable,'-I','-B',str(path)]
            actual=subprocess.run(cmd,input=case['input'].encode('utf-8'),cwd=tmp,env=env,capture_output=True,timeout=10,check=True)
        self.observed.append((case['id'],actual.stdout))
        return {'status':'COMPLETED','output':actual.stdout}

    def run_capture(self,version='0.1.0',adapter=None):
        p=test_capture.plan(self.s,'a',version)
        return test_capture.capture(self.s,'a',version,expected_sha256=p['capture_sha256'],adapter=adapter or self.adapter,
                    confirm=lambda _:True,license_path=self.license)

    def test_actual_unit_integration_error_boundary_capture(self):
        self.build();p=test_capture.plan(self.s,'a','0.1.0')
        self.assertEqual(p['levels'],{'unit':2,'integration':3})
        self.assertEqual(p['kinds'],{'normal':2,'error':1,'boundary':2})
        r=self.run_capture()
        self.assertEqual(r['report']['status'],'MATCH');self.assertEqual(r['report']['counts']['PASS'],5)
        self.assertEqual(len(self.observed),5);self.assertFalse(r['release_authorized'])
        self.assertEqual(r['report']['observations'],'EXTERNAL_UNVERIFIED')
        self.assertEqual(evaluate(self.s,'a','0.1.0',r['observations'],license_path=self.license),r['report'])
        self.assertTrue(all(t['status']=='TODO' for t in self.s._read(self.s.store.directory('a'))['tasks']))
        for case,raw in self.observed:
            row=next(x for x in r['observations']['results'] if x['id']==case)
            self.assertEqual((self.s.store.directory('a')/row['output']).read_bytes(),raw)

    def test_capture_missing_error_and_invalid_forged_output(self):
        self.build()
        r=self.run_capture(adapter=lambda case,payload:{'status':'NOT_RUN','output':None})
        self.assertEqual(r['report']['status'],'INCOMPLETE');self.assertEqual(r['report']['counts']['NOT_RUN'],5)
        r=self.run_capture(adapter=lambda case,payload:{'status':'ERROR','output':b'Observed synthetic tool error'})
        self.assertEqual(r['report']['counts']['ERROR'],5)
        for fake in ({'status':'PASS','output':b'false'},{'status':'NOT_RUN','output':b'false'},
                     {'status':'COMPLETED','output':b''},{'status':'COMPLETED','output':b'\x00'}):
            with self.assertRaises(ValueError):self.run_capture(adapter=lambda *_:fake)

    def test_community_capture_consent_and_scope_recheck(self):
        scope,rev=self.build();p=test_capture.plan(self.s,'a','0.1.0')
        called=[]
        def invoke(*args):called.append(1);return self.adapter(*args)
        for confirm in (lambda _:False,):
            with self.assertRaises(PermissionError):test_capture.capture(self.s,'a','0.1.0',expected_sha256=p['capture_sha256'],adapter=invoke,confirm=confirm,license_path=self.license)
        self.assertEqual(called,[])
        def change(_):
            self.s.store.apply('a','pause',expected_revision=rev);return True
        with self.assertRaises(ValueError):test_capture.capture(self.s,'a','0.1.0',expected_sha256=p['capture_sha256'],adapter=invoke,confirm=change,license_path=self.license)
        self.assertEqual(called,[])
        self.assertFalse((self.s.store.directory('a')/'evidence').exists())
        begin(self.s,'a',action='resume',expected_revision=rev+1,expected_scope=scope,authorize=lambda *_:True)
        refreshed=test_capture.plan(self.s,'a','0.1.0')
        accepted=test_capture.capture(self.s,'a','0.1.0',expected_sha256=refreshed['capture_sha256'],adapter=invoke,confirm=lambda _:True)
        self.assertTrue(accepted['run_id'].startswith('capture-'))
        self.assertFalse(accepted['release_authorized'])
        self.assertEqual(len(called),len(refreshed['cases']))

    def test_real_failure_repair_and_version_bound_retest(self):
        self.build(bug=True)
        old=self.run_capture();self.assertEqual(old['report']['counts']['FAIL'],1)
        prior=test_capture.retest_plan(self.s,'a','0.1.0',old['observations'],license_path=self.license)
        self.assertEqual([x['case_id'] for x in prior['failures']],['R001-boundary'])
        self.assertEqual(prior['next'],'REVIEW_REPAIR_SCOPE')
        self.s.store.apply('a','pause',expected_revision=1)
        feedback=self.root/'repair.md';feedback.write_text('Observed whitespace count 1; expected 0.',encoding='utf-8')
        intake=self.s.import_documents('a',self.root,['brief.md','repair.md'],expected_revision=2)
        doc=intake['intake']['documents'][1]
        row=self.f.row(revision=3,base='0.1.0',targets=['scripts/count.py'],rights={'basis':'ORIGINAL','terms':'Original QA fixture'},
            reason_citations=[{'source_id':doc['source_id'],'start_line':1,'end_line':1,'sha256':doc['sha256']}])
        # Unchanged authored bytes must carry their existing origin.
        for name,origin in row['blueprint']['engineering']['provenance'].items():
            if name!='scripts/count.py':origin['origin']='EXISTING'
        p=self.f.run_mode('REPAIR',row);scope,rev=self.f.start(p,action='resume',rev=2)
        art=copy.deepcopy(self.f.art);art['version']='0.2.0'
        next(x for x in art['files'] if x['path']=='scripts/count.py')['content']=SCRIPT
        self.f.build(scope,rev,art)
        current=self.run_capture('0.2.0')
        result=test_capture.compare_retest(self.s,'a','0.2.0',prior,current['observations'],license_path=self.license)
        self.assertEqual(result['status'],'MATCH')
        self.assertEqual(result['previous_failed_cases'][0]['current_status'],'PASS')
        self.assertFalse(result['release_authorized'])
        forged=copy.deepcopy(prior);forged['failures'][0]['expected_output']='forged'
        with self.assertRaises(ValueError):test_capture.compare_retest(self.s,'a','0.2.0',forged,current['observations'],license_path=self.license)
        ev=prior['failures'][0]['evidence'];(self.s.store.directory('a')/ev['path']).write_bytes(b'tampered')
        with self.assertRaises(ValueError):test_capture.compare_retest(self.s,'a','0.2.0',prior,current['observations'],license_path=self.license)

    def inventory(self,version='0.1.0'):
        directory=self.s.store.directory('a')
        from snowrealm_factory.product_artifacts import _read_version
        from snowrealm_factory.product_locales import generated_paths
        manifest,payload=_read_version(directory,version)
        plan=self.s._read(directory);c=plan['review']['product_blueprint']['engineering']
        evidence=directory/'evidence';evidence.mkdir(exist_ok=True)
        (evidence/'rights-note.txt').write_text('Original synthetic authorship declaration; not independent verification.',encoding='utf-8')
        entries=[]
        for n in sorted(payload):
            if n.startswith('tests/'):continue
            p=c['provenance'].get(n)
            entries.append({'path':n,'origin':rights_review.ORIGIN[p['origin']] if p else 'generated',
                'license':p['terms'] if p else 'Generated synthetic fixture','source':p['source'] if p else 'Approved scope',
                'status':'CLEARED','evidence_path':'evidence/rights-note.txt'})
        return {'protocol':'SRF-RIGHTS/1','manifest_sha256':verify_artifacts(self.s,'a',version)['manifest_sha256'],'entries':entries}

    def test_license_tamper_during_confirmation(self):
        self.build();p=test_capture.plan(self.s,'a','0.1.0')
        calls=[]
        def consent(_):
            value=json.loads(self.license.read_text())
            value['payload']['edition']='enterprise'
            self.license.write_text(json.dumps(value));return True
        with self.assertRaises(PermissionError):test_capture.capture(self.s,'a','0.1.0',expected_sha256=p['capture_sha256'],
            adapter=lambda *_:calls.append(1),confirm=consent,license_path=self.license)
        self.assertEqual(calls,[])

    def test_blank_approved_boundary_is_valid_in_paired_evaluator(self):
        self.build()
        from snowrealm_factory.quality_score import benchmark_plan
        from snowrealm_factory.benchmark import evaluate as compare
        config={'profile':{'model':'synthetic fixture','toolset':'none','settings':'fixed'},
                'baseline':{'kind':'no_skill','name':'fixture','version':'1'},'repetitions':2}
        p=benchmark_plan(self.s,'a','0.1.0',config)
        self.assertEqual(p['expected_pairs'],10)
        r=compare(self.s,'a','0.1.0',{**p['benchmark'],'trials':[]},license_path=self.license)
        self.assertEqual(r['status'],'INCOMPLETE');self.assertIsNone(r['candidate_score_percent'])

    def test_rights_crosscheck_and_direct_release_request(self):
        self.build();inventory=self.inventory()
        r=rights_review.review(self.s,'a','0.1.0',inventory)
        self.assertEqual(r['blockers'],[]);self.assertEqual(r['rights_verification'],'NOT_RUN')
        self.assertEqual(r['provenance']['status'],'DECLARATIONS_CONSISTENT')
        for name,changes,code in [('scripts/count.py',{'origin':'third_party'},'ORIGIN_MISMATCH'),
                                  ('scripts/count.py',{'license':'Different terms'},'SOURCE_OR_TERMS_MISMATCH'),
                                  ('SKILL.md',{'origin':'original'},'GENERATED_ORIGIN_MISMATCH')]:
            modified=copy.deepcopy(inventory);next(x for x in modified['entries'] if x['path']==name).update(changes)
            result=rights_review.review(self.s,'a','0.1.0',modified)
            self.assertIn(code+':'+name,result['blockers'])
            request=review_request(self.s,'a','0.1.0',modified)['request']
            self.assertIn(code+':'+name,request['blockers'])
        modified=copy.deepcopy(inventory);modified['entries'].pop()
        with self.assertRaises(ValueError):rights_review.review(self.s,'a','0.1.0',modified)

    def test_cli_shared_quality_plan(self):
        self.build()
        rc,result=self.f.f.call('test-capture-plan','a','0.1.0')
        self.assertEqual(rc,0);self.assertEqual(result,test_capture.plan(self.s,'a','0.1.0'))
        from snowrealm_factory.gui import Controller
        self.assertEqual(Controller(self.root,self.license).run_form('test-capture-plan',{'job':'a','version':'0.1.0'})[1],result)


class PublicationBoundaryTests(unittest.TestCase):
    def test_staged_archive_no_overwrite_and_readback(self):
        f=release_fixture.ReleaseTests('test_release');f.setUp();self.addCleanup(f.doCleanups)
        result=f.deliver();out=f.root/'test-RELEASE.zip';before=out.read_bytes()
        self.assertTrue(result['release_authorized']);self.assertFalse(result['published'])
        with self.assertRaises(FileExistsError):f.deliver()
        self.assertEqual(out.read_bytes(),before)
        self.assertFalse(any(f.root.glob('.release-stage-*')))

    def test_stale_evidence_at_publication_boundary(self):
        from snowrealm_factory import release as release_module
        f=release_fixture.ReleaseTests('test_release');f.setUp();self.addCleanup(f.doCleanups)
        # Simulate a cooperating call's evidence changing during archive staging.
        real_zip=release_module.zipfile.ZipFile
        class ChangingZip(real_zip):
            def close(self):
                writing=self.mode=='x' and self.fp is not None
                super().close()
                if writing and Path(self.filename).name=='release.zip':
                    (f.job/'evidence/candidate-1.txt').write_text('changed',encoding='utf-8')
        sha=f.pre()['preview_sha256']
        with patch.object(release_module.zipfile,'ZipFile',ChangingZip):
            with self.assertRaises(ValueError):f.deliver(expected_sha256=sha)
        self.assertFalse((f.root/'test-RELEASE.zip').exists())
