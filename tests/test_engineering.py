"""P06 extended product engineering: signed entitlement, traceable scope, real QA script.

All content and observations in this fixture are original synthetic test data.
Only the known test script is executed; imported arbitrary code is never run.
"""
import base64
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from snowrealm_factory import licensing
from snowrealm_factory.core_cli import main
from snowrealm_factory.engineering import DIMENSIONS, contract_report, prepare_product, build_files
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve,scope_approved,scope_digest
from snowrealm_factory.production_gate import begin
from snowrealm_factory.product_blueprint import prepare,export_report
from snowrealm_factory.product_artifacts import prepare_artifacts,verify_artifacts,export_draft
from snowrealm_factory.quality import inspect
from snowrealm_factory.portable import export_snapshot,import_snapshot


SCRIPT='''"""Synthetic QA product: count nonempty text lines."""
import sys
import json

def count(text):
    return sum(bool(line.strip()) for line in text.splitlines())

if __name__ == '__main__':
    print(json.dumps({"count":count(sys.stdin.read())}))
'''
SCHEMA={"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object",
        "properties":{"count":{"type":"integer","minimum":0}},"required":["count"],"additionalProperties":False}


class EngineeringTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        key=Ed25519PrivateKey.generate();pub=self.root/'trust.pem';self.license=self.root/'qa-license.json'
        pub.write_bytes(key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        claims={'product':licensing.PRODUCT,'edition':'professional','license_id':'fixture','release_series':licensing.RELEASE_SERIES}
        self.license.write_text(json.dumps({'payload':claims,'signature':base64.b64encode(key.sign(licensing.canonical(claims))).decode()}))
        original=licensing.verify
        patcher=patch.object(licensing,'verify',side_effect=lambda path:original(path,pub));patcher.start();self.addCleanup(patcher.stop)
        self.s=IntakeService(self.root);self.s.store.create('a')
        (self.root/'brief.md').write_text('Count nonempty lines.\\nNo network or paid tools.\\nSynthetic original fixture: two nonempty lines.\\nHuman QA reviewed the example.\\nInternal-only QA marker.',encoding='utf-8')
        self.s.import_documents('a',self.root,['brief.md'])
        self.doc=self.s._read(self.s.store.directory('a'))['intake']['documents'][0]
        self.p=self.proposal()
        self.artifacts={'version':'0.1.0','files':[
            {'path':'scripts/count.py','content':SCRIPT,'requirement_ids':['R001']},
            {'path':'references/output.schema.json','content':json.dumps(SCHEMA),'requirement_ids':['R001']},
            {'path':'templates/report.md','content':'# Line count report\\nCount: {{count}}','requirement_ids':['R001']},
            {'path':'examples/fixture.json','content':json.dumps({'input':'one\\n\\ntwo','expected':{'count':2}}),'requirement_ids':['R001']},
            {'path':'tests/cases.json','content':json.dumps([{'input':'','expected':{'count':0}}]),'requirement_ids':['R001']}]}

    def cite(self,a=1,b=1):
        return {'source_id':'D001','start_line':a,'end_line':b,'sha256':self.doc['sha256']}

    def proposal(self):
        matrix=[]
        for i,dimension in enumerate(DIMENSIONS,1):
            matrix.append({'id':f'C{i:03}','dimension':dimension,'requirement_ids':['R001'],
                'requirement':'Review '+dimension,'responsible':'HUMAN' if dimension in ('human','safety') else 'AI',
                'user_status':'SKIPPED','resolution':'DECLARED_READY','mandatory':True,
                'knowledge_ids':['K001'],'dependency_ids':[],'prerequisite':'Read original brief',
                'deliverable':'Synthetic QA plan','acceptance':'Known two-line example returns two',
                'minutes':5,'cost_minor':0,'residual_risk':'Real deployment not tested',
                'observation':{'status':'REPORTED_REVIEWED','output':'Synthetic fixture reviewed','reviewer':'QA human role fixture','citations':[self.cite(3,4)]}})
        contract={'version':1,'slug':'line-count-helper','positioning':'Offline text counting for original text',
          'architecture':{'mode':'SCRIPT_ASSISTED','inputs':'Text','outputs':'JSON count',
                          'failure_boundary':'Reject unavailable tool; do not invent results','permissions':['SCRIPT']},
          'safety':{'domain':'GENERAL','jurisdiction':'Unspecified QA market','qualification':'NOT_REQUIRED','review':'NOT_REQUIRED',
                    'restriction':'Only ordinary text; no professional decisions','alternative':'Manual count'},
          'budget':{'currency':'USD','budget_minor':0,'free_ai_only':True},
          'knowledge':[{'id':'K001','requirement_ids':['R001'],'claim':'Count nonempty lines','citations':[self.cite()],
                        'url':None,'observed_on':'2025-01-01','rights':'ORIGINAL','terms':'Original QA fixture',
                        'use':'PRODUCT_REFERENCE','mandatory':True},
                       {'id':'K002','requirement_ids':['R001'],'claim':'Internal-only QA marker','citations':[self.cite(5,5)],
                        'url':None,'observed_on':'2025-01-01','rights':'REFERENCE_ONLY','terms':'Internal QA only',
                        'use':'INTERNAL_REFERENCE','mandatory':False}],
          'dependencies':[{'id':'D001','name':'python','version':'3.10+','source':'https://www.python.org/',
                           'license':'PSF declaration','purpose':'Local deterministic count','cost':'FREE',
                           'access':'REPORTED_AVAILABLE','mandatory':True,'permission':'SCRIPT'}],
          'capabilities':matrix,
          'workflow':[{'id':'W001','requirement_ids':['R001'],'actor':'HUMAN','instruction':'Provide text','input':'Original text',
                       'output':'Selected text','failure':'Ask for missing text','dependency_ids':[]},
                      {'id':'W002','requirement_ids':['R001'],'actor':'TOOL','instruction':'Run reviewed scripts/count.py with text on stdin',
                       'input':'Selected text','output':'JSON count','failure':'Report actual error or NOT_RUN','dependency_ids':['D001']}],
          'artifacts':[{'path':p,'role':r,'requirement_ids':['R001'],'knowledge_ids':['K001'],'dependency_ids':['D001'] if r=='script' else [],
                        'acceptance':'Check known synthetic fixture'} for p,r in [
                            ('scripts/count.py','script'),('references/output.schema.json','schema'),('templates/report.md','template'),
                            ('examples/fixture.json','example'),('tests/cases.json','test')]]}
        return {'title':'Line count helper','audience':'Text authors','goal':'Count nonempty lines','product_language':'en','out_of_scope':'Professional decisions',
          'items':[{'id':'R001','kind':'requirement','text':'Count lines','sources':[{'source_id':'D001','start_line':1,'end_line':1}]}],
          'features':[{'requirement_id':'R001','deliverable':'JSON count','test_input':'one\\n\\ntwo','expected_output':'{"count":2}',
              'examples':[{'id':'empty','kind':'boundary','input':'empty text','expected_output':'{"count":0}'}]}],
          'engineering':contract}

    def prepare(self,p=None,rev=0,amend=False):
        p=self.p if p is None else p
        v=prepare(self.s,'a',p,expected_revision=rev,amend=amend)
        return prepare(self.s,'a',p,expected_revision=rev,amend=amend,apply=True,expected_sha256=v['proposal_sha256'],license_path=self.license)

    def start(self):
        r=self.prepare();self.scope=r['scope_sha256']
        approve(self.s,'a',expected_revision=r['revision'],expected_digest=self.scope,confirm=lambda _:True)
        return begin(self.s,'a',action='start',expected_revision=0,expected_scope=self.scope,authorize=lambda *_:True,license_path=self.license)

    def build(self,p=None,apply=True):
        p=self.artifacts if p is None else p
        v=prepare_product(self.s,'a',p,expected_scope=self.scope,expected_revision=1)
        if not apply:return v
        return prepare_product(self.s,'a',p,expected_scope=self.scope,expected_revision=1,apply=True,expected_sha256=v['proposal_sha256'],license_path=self.license)

    def call(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            rc=main(['--workspace',str(self.root),'--license',str(self.license),*args])
        return rc,json.loads(out.getvalue())

    def test_prd_scope_and_report_traceability(self):
        r=self.prepare()
        self.assertIn('[D001:1-1]',r['prd']);self.assertIn('Offline text counting',r['prd'])
        self.assertEqual(r['engineering']['status'],'REVIEW_REQUIRED')
        self.assertEqual(r['engineering']['rights_verification'],'NOT_RUN')
        self.assertFalse(scope_approved(self.s._read(self.s.store.directory('a'))))
        out=self.root/'report';export_report(self.s,'a',out,expected_revision=1,license_path=self.license)
        self.assertEqual(json.loads((out/'engineering.json').read_text())['contract'],self.p['engineering'])
        self.assertEqual(self.call('engineering-report','a')[1],r['engineering'])

    def test_unresolved_gap_rights_budget_and_risk_block_approval(self):
        mutations=[
          (lambda c:c['capabilities'][0].update(resolution='PLAN',observation=None),'CAPABILITY_NOT_READY:C001'),
          (lambda c:c['knowledge'][0].update(rights='UNKNOWN'),'KNOWLEDGE_RIGHTS_UNRESOLVED:K001'),
          (lambda c:c['dependencies'][0].update(cost='PAID'),'PAID_DEPENDENCY:D001'),
          (lambda c:c['capabilities'][0].update(cost_minor=1),'BUDGET_EXCEEDED'),
          (lambda c:c['safety'].update(domain='MEDICAL',qualification='REQUIRED'),'PROFESSIONAL_SCOPE_REVIEW_REQUIRED')]
        for mutate,reason in mutations:
            p=copy.deepcopy(self.p);mutate(p['engineering'])
            v=prepare(self.s,'a',p,expected_revision=0)
            self.assertIn(reason,v['engineering']['blockers'])
        p=copy.deepcopy(self.p);mutations[0][0](p['engineering']);r=self.prepare(p)
        with self.assertRaises(ValueError):approve(self.s,'a',expected_revision=1,expected_digest=r['scope_sha256'],confirm=lambda _:True)
        with self.assertRaises(PermissionError):begin(self.s,'a',action='start',expected_revision=0,expected_scope=r['scope_sha256'],authorize=lambda *_:True,license_path=self.license)
        # New source-linked declaration, not inferred capability; reapprove only after amendment.
        a=self.prepare(self.p,rev=1,amend=True)
        self.assertEqual(a['engineering']['blockers'],[])
        self.assertNotEqual(a['scope_sha256'],r['scope_sha256'])
        self.assertEqual(a['revision'],2)

    def test_source_and_readiness_declarations_are_strict(self):
        for mutate in (
            lambda c:c['knowledge'][0]['citations'][0].update(sha256='0'*64),
            lambda c:c['capabilities'][0].update(observation=None),
            lambda c:c['capabilities'][-1].update(responsible='AI'),
            lambda c:c['artifacts'][0].update(knowledge_ids=['K002']),
            lambda c:c['workflow'].clear(),
            lambda c:c['dependencies'][0].update(permission='NETWORK')):
            p=copy.deepcopy(self.p);mutate(p['engineering'])
            with self.assertRaises((ValueError,TypeError)):prepare(self.s,'a',p,expected_revision=0)

    def test_amend_revokes_approval_and_keeps_prior_version(self):
        self.start();self.build()
        p=copy.deepcopy(self.p);p['goal']='Count original text only'
        with self.assertRaises(ValueError):prepare(self.s,'a',p,expected_revision=2,amend=True)
        self.s.store.apply('a','pause',expected_revision=1)
        v=prepare(self.s,'a',p,expected_revision=2,amend=True)
        p['goal']='Changed after preview'
        with self.assertRaises(ValueError):prepare(self.s,'a',p,expected_revision=2,amend=True,apply=True,expected_sha256=v['proposal_sha256'],license_path=self.license)
        r=self.prepare(p,rev=2,amend=True)
        self.assertTrue(r['approval_revoked'])
        directory=self.s.store.directory('a');state=self.s._read(directory)
        self.assertIsNone(state['approval'])
        self.assertTrue(all(t['status']=='TODO' for t in state['tasks']))
        historical=list((directory/'planning-history').glob('*.json'))
        self.assertEqual(len(historical),1);self.assertIsNone(json.loads(historical[0].read_text())['approval'])
        self.assertEqual(verify_artifacts(self.s,'a','0.1.0')['integrity'],'MATCH')
        self.assertEqual(inspect(self.s,'a','0.1.0')['static_status'],'FAIL')
        with self.assertRaises(PermissionError):begin(self.s,'a',action='resume',expected_revision=2,expected_scope=r['scope_sha256'],authorize=lambda *_:True,license_path=self.license)

    def test_no_direct_artifact_bypass_and_contract_not_dropped(self):
        self.start()
        with self.assertRaises(ValueError):prepare_artifacts(self.s,'a',self.artifacts,expected_scope=self.scope,expected_revision=1)
        plan=self.s._read(self.s.store.directory('a'))
        files=build_files(plan,self.artifacts['files'])
        next(f for f in files if f['path']=='SKILL.md')['content']='---\\nname: altered\\ndescription: Altered\\n---\\nWrong scope'
        with self.assertRaises(ValueError):prepare_artifacts(self.s,'a',{'version':'0.1.0','files':files},expected_scope=self.scope,expected_revision=1)
        with self.assertRaises(ValueError):self.s.review('a',self.p['items'],plan['tasks'],expected_revision=2)
        self.s.store.apply('a','pause',expected_revision=1)
        legacy={k:v for k,v in self.p.items() if k!='engineering'}
        with self.assertRaises(ValueError):prepare(self.s,'a',legacy,expected_revision=2,amend=True)

    def test_authored_file_schema_and_dependency_fail_closed(self):
        self.start()
        variants=[]
        for body in ('import snowrealm_factory\\n','import not_a_declared_dependency\\n','def invalid('):
            p=copy.deepcopy(self.artifacts);p['files'][0]['content']=body;variants.append(p)
        p=copy.deepcopy(self.artifacts);p['files'][1]['content']='{"$ref":"https://example.org/remote.json"}';variants.append(p)
        p=copy.deepcopy(self.artifacts);p['files'][1]['content']='{"type":123}';variants.append(p)
        p=copy.deepcopy(self.artifacts);p['files'].pop();variants.append(p)
        for p in variants:
            with self.assertRaises(ValueError):self.build(p,apply=False)
        self.assertFalse((self.s.store.directory('a')/'source').exists())

    def test_actual_draft_generation_and_independent_execution(self):
        from jsonschema import Draft202012Validator
        self.start();r=self.build();self.assertFalse(r['tests_executed'])
        d=self.s.store.directory('a')/'source/product-0.1.0'
        self.assertEqual(len(r['manifest']['files']),10)
        self.assertNotIn('Internal-only QA marker',(d/'references/KNOWLEDGE.md').read_text())
        self.assertIn('Count nonempty lines',(d/'references/KNOWLEDGE.md').read_text())
        self.assertIn('W002',(d/'references/WORKFLOW.md').read_text())
        self.assertEqual(inspect(self.s,'a','0.1.0')['static_status'],'PASS')
        z=self.root/'line-DRAFT.zip'
        export_draft(self.s,'a','0.1.0',z,expected_sha256=verify_artifacts(self.s,'a','0.1.0')['manifest_sha256'],license_path=self.license)
        isolated=self.root/'isolated';isolated.mkdir()
        with zipfile.ZipFile(z) as archive:archive.extractall(isolated)
        validator=Draft202012Validator(json.loads((isolated/'references/output.schema.json').read_text()))
        # Execute only original fixed QA script; no arbitrary imported user script.
        for value,count in [('one\\n\\ntwo',2),('',0),(' \\n  ',0),('中文\\n日本語',2)]:
            env={**os.environ,'PYTHONPATH':''}
            output=subprocess.run([sys.executable,'-I','-B',str(isolated/'scripts/count.py')],input=value,
                text=True,encoding='utf-8',capture_output=True,cwd=isolated,env=env,timeout=10,check=True)
            actual=json.loads(output.stdout);validator.validate(actual);self.assertEqual(actual,{'count':count})
        self.assertTrue(all(t['status']=='TODO' for t in self.s._read(self.s.store.directory('a'))['tasks']))
        self.assertFalse(r['release_authorized'])

    def test_cli_preview_write_and_handover(self):
        self.start()
        file=self.root/'artifact.json';file.write_text(json.dumps(self.artifacts),encoding='utf-8')
        args=['a',str(file),'--scope',self.scope,'--revision','1']
        rc,v=self.call('product-preview',*args);self.assertEqual(rc,0)
        self.assertEqual(self.call('product-write',*args,'--sha256',v['proposal_sha256'])[0],0)
        archive=self.root/'transfer.zip'
        export_snapshot(self.s,'a',archive,confirm=lambda _:True,license_path=self.license)
        import_snapshot(self.s,archive,'b',license_path=self.license)
        restored=self.s._read(self.s.store.directory('b'))
        self.assertEqual(restored['review']['product_blueprint']['engineering'],self.p['engineering'])
        self.assertFalse(scope_approved(restored))
        self.assertEqual(self.s.store.read('b')['status'],'QUEUED')
        self.assertEqual(verify_artifacts(self.s,'b','0.1.0')['integrity'],'MATCH')
