import tempfile, unittest, json, contextlib, io
from pathlib import Path
from unittest.mock import patch
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.product_blueprint import prepare, read_proposal
from snowrealm_factory.planning_gate import eligible, scope_digest, scope_approved
from snowrealm_factory.core_cli import main

class BlueprintTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.s=IntakeService(self.root);self.s.store.create('a');(self.root/'a.md').write_text('Invoice export\nReview totals')
        self.s.import_documents('a',self.root,['a.md'])
        self.p=dict(title='Invoice helper',audience='Small teams',goal='Export invoices',product_language='en',out_of_scope='Payments',items=[dict(id='R001',kind='requirement',text='Export invoices',sources=[dict(source_id='D001',start_line=1,end_line=1)]),dict(id='R002',kind='requirement',text='Review totals',sources=[dict(source_id='D001',start_line=2,end_line=2)])],features=[dict(requirement_id='R001',deliverable='Invoice CSV',test_input='one invoice',expected_output='one CSV row'),dict(requirement_id='R002',deliverable='Totals report',test_input='two invoices',expected_output='correct sum')])
    def preview(self):return prepare(self.s,'a',self.p,expected_revision=0)
    def test_phases(self):
        r=self.preview();self.assertEqual({t['id'][:3] for t in r['tasks']},{f'S{i:02}' for i in range(10)});self.assertEqual(len(r['tasks']),12);self.assertTrue(all(t['status']=='TODO' for t in r['tasks']));self.assertIn('one CSV row',r['prd']);self.assertFalse(r['production_authorized']);self.assertIsNone(self.s._read(self.s.store.directory('a'))['review'])
    def test_stable_ids(self):
        a=self.preview();self.p['features'].reverse();b=self.preview();self.assertEqual(a['tasks'],b['tasks'])
    def test_missing_feature(self):self.p['features'].pop();self.assertRaises(ValueError,self.preview)
    def test_bad_source(self):self.p['items'][0]['sources'][0]['end_line']=99;self.assertRaises(ValueError,self.preview)
    def test_injected_authority(self):self.p['production_authorized']=True;self.assertRaises(ValueError,self.preview)
    def test_community_can_apply_scope_proposal(self):
        result=prepare(self.s,'a',self.p,expected_revision=0,apply=True,expected_sha256=self.preview()['proposal_sha256'])
        self.assertFalse(result['production_authorized'])
    @patch('snowrealm_factory.product_blueprint.licensing.require')
    def test_apply(self,_):
        r=self.preview();a=prepare(self.s,'a',self.p,expected_revision=0,apply=True,expected_sha256=r['proposal_sha256']);d=self.s._read(self.s.store.directory('a'));self.assertEqual(scope_digest(d),a['scope_sha256']);self.assertFalse(scope_approved(d));self.assertTrue(eligible(d));self.assertRaises(ValueError,self.preview)
    @patch('snowrealm_factory.product_blueprint.licensing.require')
    def test_stale(self,_):
        r=self.preview();self.p['goal']='Different';self.assertRaises(ValueError,prepare,self.s,'a',self.p,expected_revision=0,apply=True,expected_sha256=r['proposal_sha256'])
    @patch('snowrealm_factory.product_blueprint.licensing.require')
    def test_conflict_blocks(self,_):
        self.p['items'].append(dict(id='R003',kind='conflict',text='Unresolved',sources=[dict(source_id='D001',start_line=1,end_line=1)]));r=self.preview();prepare(self.s,'a',self.p,expected_revision=0,apply=True,expected_sha256=r['proposal_sha256']);self.assertFalse(eligible(self.s._read(self.s.store.directory('a'))))
    def test_duplicate_json(self):
        f=self.root/'p.json';f.write_text('{"title":"a","title":"b"}');self.assertRaises(ValueError,read_proposal,f)
    @patch('snowrealm_factory.product_blueprint.licensing.require')
    def test_cli(self,_):
        p=self.root/'p.json';p.write_text(json.dumps(self.p));out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.root),'blueprint-preview','a',str(p),'--revision','0']),0)
        sha=json.loads(out.getvalue())['proposal_sha256'];out=io.StringIO()
        with contextlib.redirect_stdout(out):self.assertEqual(main(['--workspace',str(self.root),'blueprint-apply','a',str(p),'--revision','0','--sha256',sha]),0)
        self.assertFalse(json.loads(out.getvalue())['production_authorized'])
    @patch('snowrealm_factory.product_blueprint.licensing.require')
    def test_report(self,_):
        from snowrealm_factory.product_blueprint import export_report
        r=self.preview();prepare(self.s,'a',self.p,expected_revision=0,apply=True,expected_sha256=r['proposal_sha256'])
        output=self.root/'report';a=export_report(self.s,'a',output,expected_revision=1)
        self.assertFalse(a['production_authorized']);self.assertIn('[D001:1-1]',(output/'PRD.md').read_text());self.assertEqual(json.loads((output/'tasks.json').read_text())['tasks'],r['tasks']);self.assertIn('0/12',(output/'TODO.md').read_text())
        self.assertRaises(FileExistsError,export_report,self.s,'a',output,expected_revision=1)
        self.assertRaises(ValueError,export_report,self.s,'a',self.s.store.directory('a')/'report',expected_revision=1)
        self.assertRaises(ValueError,export_report,self.s,'a',self.root/'stale',expected_revision=0)
    @patch('snowrealm_factory.product_blueprint.licensing.require')
    def test_demo_examples_export(self,_):
        from snowrealm_factory.product_blueprint import export_report
        self.p['features'][0]['examples']=[dict(id='bad',kind='error',input='invalid invoice',expected_output='reject'),dict(id='empty',kind='boundary',input='zero invoices',expected_output='empty CSV')]
        r=self.preview();self.assertIn('Additional cases',next(t['acceptance'] for t in r['tasks'] if t['id']=='S05-T001'))
        prepare(self.s,'a',self.p,expected_revision=0,apply=True,expected_sha256=r['proposal_sha256'])
        out=self.root/'report';export_report(self.s,'a',out,expected_revision=1)
        data=json.loads((out/'examples.json').read_text());self.assertEqual(data['status'],'SYNTHETIC_EXPECTATIONS');self.assertEqual({c['kind'] for c in data['cases']},{'normal','error','boundary'});self.assertEqual(len(data['cases']),4)
    def test_invalid_examples(self):
        good=dict(id='bad',kind='error',input='bad input',expected_output='reject')
        for rows in ([good,good],[good|{'kind':'observed'}],[good|{'id':'../bad'}],[good|{'expected_output':''}]):
            self.p['features'][0]['examples']=rows;self.assertRaises(ValueError,self.preview)
