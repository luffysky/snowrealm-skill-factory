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
    def test_gate(self):self.assertRaises(PermissionError,prepare,self.s,'a',self.p,expected_revision=0,apply=True,expected_sha256=self.preview()['proposal_sha256'])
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


def export_report(service, job, output, *, expected_revision, license_path=None):
    """Export derived planning views; planning.json remains authoritative."""
    licensing.require('scaffold',license_path)
    directory = service.store.directory(job)
    output = Path(output).resolve()
    if output.is_relative_to(service.store.root):
        raise ValueError('report must be outside job storage')
    with service.store.locked(directory):
        service.store.read(job)
        data = service._read(directory)
        if data['revision'] != expected_revision or not data.get('review') or 'product_blueprint' not in data['review']:
            raise ValueError('blueprint or revision unavailable')
        proposal = {**data['review']['product_blueprint'],'items':data['review']['items']}
        _,_,prd = compile_plan(data['intake'],proposal)
        tasks = validate(data['tasks'])
        from .planning_gate import scope_approved
        payload = {'schema_version':1,'job_id':job,'revision':expected_revision,
                   'scope_sha256':scope_digest(data),'scope_approved':scope_approved(data),
                   'production_authorized':False,'derived_report':True}
        files = {'PRD.md':prd,'TODO.md':markdown(tasks),
                 'tasks.json':json.dumps({'schema_version':1,'tasks':tasks},ensure_ascii=False,indent=2),
                 'report.json':json.dumps(payload,ensure_ascii=False,indent=2)}
    output.mkdir(exist_ok=False)
    created = []
    try:
        for name, body in files.items():
            target = output/name
            with target.open('x',encoding='utf-8') as f:
                created.append(target); f.write(body)
    except BaseException:
        for target in created: target.unlink(missing_ok=True)
        output.rmdir()
        raise
    return {**payload,'files':list(files)}
