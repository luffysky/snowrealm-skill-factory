"""Original fixed-script evidence and temporary release-key/adapter fixtures."""
import copy
import contextlib
import io
import json
import unittest
from snowrealm_factory import commercial_workflow as workflow
from snowrealm_factory.bootstrap import save_preferences, preferences
from snowrealm_factory.locales import LANGUAGES
from snowrealm_factory.core_cli import main
from snowrealm_factory.workbench import schema
import test_quality_capture
import test_release


class MaterialsTests(unittest.TestCase):
    def setUp(self):
        f=test_quality_capture.QualityCaptureTests('test_actual_unit_integration_error_boundary_capture')
        f.setUp();self.addCleanup(f.doCleanups);self.f=f;f.build()
        self.capture=f.run_capture();self.inventory=f.inventory()
        self.details={k:'Original QA fixture only' for k in ('title','description','minimum_host','minimum_plan','limitations','support','license_summary')}

    def materials(self,**kw):
        args=dict(inventory=self.inventory,observations=self.capture['observations'],details=self.details,language='zh-TW',platform='itch.io',license_path=self.f.license)|kw
        return workflow.materials(self.f.s,'a','0.1.0',**args)

    def test_actual_demo_and_license_declarations(self):
        r=self.materials()
        self.assertEqual(r['demonstration']['counts']['PASS'],5)
        self.assertEqual(len(r['guide']['product_guides']),3)
        self.assertEqual(r['license']['blockers'],[])
        self.assertEqual(r['license']['legal_verification'],'NOT_RUN')
        self.assertIn('Not a commercial license',r['license']['text'])
        self.assertFalse(r['publication_authorized']);self.assertFalse(r['release_authorized'])
        self.assertNotIn('evidence/',json.dumps(r['demonstration']))
        self.assertEqual(r,self.materials())
        with self.assertRaises(ValueError):self.materials(details={**self.details,'description':'SRF_PRIVATE: synthetic internal note'})

    def test_incomplete_and_changed_outputs_not_claimed_pass(self):
        missing=copy.deepcopy(self.capture['observations']);missing['results']=[]
        self.assertEqual(self.materials(observations=missing)['demonstration']['counts']['NOT_RUN'],5)
        path=self.f.s.store.directory('a')/self.capture['observations']['results'][0]['output'];path.write_bytes(b'changed')
        self.assertEqual(self.materials()['demonstration']['counts']['FAIL'],1)
        missing['results']=[dict(id='R001',status='PASS',output=None)]
        with self.assertRaises(ValueError):self.materials(observations=missing)

    def test_explicit_observed_demo_selection(self):
        r=self.materials(public_examples=['R001'])
        ex=r['demonstration']['selected_examples'][0]
        self.assertEqual(ex['actual_output'],self.f.observed[0][1].decode('utf-8'))
        self.assertTrue(r['demonstration']['raw_inputs_outputs_included'])
        self.assertFalse(r['publication_authorized'])
        with self.assertRaises(ValueError):self.materials(public_examples=['unknown'])
        with self.assertRaises(ValueError):self.materials(public_examples=['R001','R001'])

    def test_rights_disagreement_and_cli(self):
        inventory=copy.deepcopy(self.inventory);inventory['entries'][0]['status']='UNRESOLVED'
        self.assertTrue(self.materials(inventory=inventory)['license']['blockers'])
        spec=dict(inventory=self.inventory,observations=self.capture['observations'],details=self.details,language='ar',platform='gumroad')
        path=self.f.root/'materials.json';path.write_text(json.dumps(spec),encoding='utf-8')
        out=io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(main(['--workspace',str(self.f.root),'--license',str(self.f.license),'commercial-materials','a','0.1.0',str(path)]),0)
        value=json.loads(out.getvalue());self.assertEqual(value['guide']['direction'],'rtl');self.assertEqual(value['marketplace']['status'],'ASK_PLATFORM_BEFORE_LISTING')
        self.assertIn('file',[f['name'] for f in schema('commercial-materials')['fields']])

    def test_all_fifteen_locales_and_platform_policy(self):
        self.assertEqual(set(workflow.GUIDES),set(LANGUAGES))
        for locale in LANGUAGES:
            r=workflow.guide(locale);self.assertEqual(len(r['steps']),4);self.assertFalse(r['release_authorized']);self.assertIn('SKILL.md',r['steps'][0]);self.assertEqual(r['direction'],'rtl' if locale=='ar' else 'ltr')
        self.assertEqual(workflow.marketplace('lemon-squeezy')['status'],'NO_NEW_STORE_WIND_DOWN')
        with self.assertRaises(ValueError):workflow.guide('unknown')
        with self.assertRaises(ValueError):workflow.marketplace('unknown')


class DraftAdapter:
    def __init__(self): self.calls=[];self.visibility='private';self.data=None
    def repository(self,name):return {'repository_full_name':name,'repository_id':1,'visibility':self.visibility,'permissions':{'push':True}}
    def resolve_commit(self,name,sha):return sha
    def find_release(self,name,tag):return self.data
    def create_draft(self,name,tag,commit):
        self.calls.append('create');self.data=dict(id=1,draft=True,tag=tag,commit=commit);return dict(self.data)
    def upload_asset(self,name,identifier,asset,raw):self.calls.append('upload');self.data['bytes']=raw
    def read_draft(self,name,identifier,asset):return dict(self.data)


class GitHubDraftTests(unittest.TestCase):
    def setUp(self):
        f=test_release.ReleaseTests('test_release');f.setUp();self.addCleanup(f.doCleanups);self.f=f
        f.deliver();self.archive=f.root/'test-RELEASE.zip';self.adapter=DraftAdapter()
        self.prefs=f.root/'profiles/preferences.json'
        save_preferences(self.prefs,preferences({'language_confirmed':True,'github_opt_in':True}))
    def plan(self,**kw):
        return workflow.github_draft(*self.f.args(),self.archive,'fixture/private','a'*40,quality=self.f.quality,**kw)
    def test_local_plan_and_exact_draft_readback(self):
        p=self.plan();self.assertEqual(p['remote_status'],'NOT_RUN');self.assertEqual(self.adapter.calls,[])
        r=self.plan(adapter=self.adapter,expected_sha256=p['draft_sha256'],confirm=lambda _:True)
        self.assertEqual(r['remote_status'],'ADAPTER_REPORTED_DRAFT_READBACK_MATCH');self.assertFalse(r['published'])
        self.assertEqual(self.adapter.data['bytes'],self.archive.read_bytes());self.assertEqual(self.adapter.calls,['create','upload'])
        with self.assertRaises(ValueError):self.plan(adapter=self.adapter,expected_sha256=p['draft_sha256'],confirm=lambda _:True)
    def test_denied_public_opt_out_decline_and_changed_destination(self):
        p=self.plan();opts=dict(adapter=self.adapter,expected_sha256=p['draft_sha256'])
        with self.assertRaises(PermissionError):self.plan(**opts,confirm=lambda _:False)
        self.adapter.visibility='public'
        with self.assertRaises(PermissionError):self.plan(**opts,confirm=lambda _:True)
        self.adapter.visibility='private'
        def consent(_):self.adapter.visibility='public';return True
        with self.assertRaises(PermissionError):self.plan(**opts,confirm=consent)
        self.adapter.visibility='private';save_preferences(self.prefs,preferences({'language_confirmed':True,'github_opt_in':False}))
        with self.assertRaises(PermissionError):self.plan(**opts,confirm=lambda _:True)
        self.assertEqual(self.adapter.calls,[])
    def test_changed_archive_and_bad_readback(self):
        p=self.plan();old=self.archive.read_bytes();self.archive.write_bytes(b'bad')
        with self.assertRaises(ValueError):self.plan()
        self.archive.write_bytes(old)
        self.adapter.read_draft=lambda *_:dict(self.adapter.data,bytes=b'wrong')
        with self.assertRaises(ValueError):self.plan(adapter=self.adapter,expected_sha256=p['draft_sha256'],confirm=lambda _:True)
        self.assertEqual(self.adapter.calls,['create','upload'])

    def test_opt_out_after_draft_stops_asset_upload(self):
        p=self.plan();original=self.adapter.create_draft
        def create(*args):
            draft=original(*args)
            save_preferences(self.prefs,preferences({'language_confirmed':True,'github_opt_in':False}))
            return draft
        self.adapter.create_draft=create
        with self.assertRaises(PermissionError):self.plan(adapter=self.adapter,expected_sha256=p['draft_sha256'],confirm=lambda _:True)
        self.assertEqual(self.adapter.calls,['create'])
