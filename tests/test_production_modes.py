"""Real mode planning, generated three-language product, exact provenance and transfer.

All authored data here is an original synthetic QA fixture, not a commercial product.
Only the fixed known test script is executed.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import zipfile
from snowrealm_factory import production_modes as modes
from snowrealm_factory.engineering import prepare_product,build_files
from snowrealm_factory.product_blueprint import prepare
from snowrealm_factory.planning_gate import approve,scope_approved,scope_digest
from snowrealm_factory.production_gate import begin
from snowrealm_factory.product_artifacts import verify_artifacts,export_draft
from snowrealm_factory.quality import inspect
from snowrealm_factory.portable import export_snapshot,import_snapshot
from snowrealm_factory.bootstrap import save_preferences
import test_engineering as fixture


def translations(p):
    c=p['engineering']
    en={k:p[k] for k in ('title','audience','goal','out_of_scope')}
    en.update(positioning=c['positioning'],inputs=c['architecture']['inputs'],outputs=c['architecture']['outputs'],
        failure_boundary=c['architecture']['failure_boundary'],safety_restriction=c['safety']['restriction'],
        workflow={r['id']:{k:r[k] for k in ('instruction','input','output','failure')} for r in c['workflow']},
        knowledge={r['id']:{k:r[k] for k in ('claim','terms')} for r in c['knowledge'] if r['use']=='PRODUCT_REFERENCE'},
        dependencies={r['id']:{'purpose':r['purpose']} for r in c['dependencies']},
        artifacts={r['path']:{'acceptance':r['acceptance']} for r in c['artifacts']})
    zh={'title':'非空白行計數器','audience':'文字作者','goal':'計算非空白行數','out_of_scope':'專業決策',
        'positioning':'離線計算原創文字行數','inputs':'文字','outputs':'JSON 計數',
        'failure_boundary':'工具不可用時停止；不得捏造結果','safety_restriction':'僅處理一般文字，不作專業決策',
        'workflow':{'W001':{'instruction':'提供文字','input':'原創文字','output':'選定文字','failure':'缺少文字時詢問'},
                    'W002':{'instruction':'確認後將文字透過 stdin 傳給 scripts/count.py','input':'選定文字','output':'JSON 計數','failure':'回報實際錯誤或 NOT_RUN'}},
        'knowledge':{'K001':{'claim':'計算非空白行','terms':'原創測試資料'}},
        'dependencies':{'D001':{'purpose':'本地確定性計數'}},
        'artifacts':{r['path']:{'acceptance':'核對已知測試資料'} for r in c['artifacts']}}
    cn={'title':'非空白行计数器','audience':'文字作者','goal':'计算非空白行数','out_of_scope':'专业决策',
        'positioning':'离线计算原创文字行数','inputs':'文字','outputs':'JSON 计数',
        'failure_boundary':'工具不可用时停止；不得捏造结果','safety_restriction':'仅处理一般文字，不作专业决策',
        'workflow':{'W001':{'instruction':'提供文字','input':'原创文字','output':'选定文字','failure':'缺少文字时询问'},
                    'W002':{'instruction':'确认后将文字通过 stdin 传给 scripts/count.py','input':'选定文字','output':'JSON 计数','failure':'报告实际错误或 NOT_RUN'}},
        'knowledge':{'K001':{'claim':'计算非空白行','terms':'原创测试数据'}},
        'dependencies':{'D001':{'purpose':'本地确定性计数'}},
        'artifacts':{r['path']:{'acceptance':'核对已知测试数据'} for r in c['artifacts']}}
    return {'en':en,'zh-TW':zh,'zh-CN':cn}


def primary(p,language):
    c=p['engineering'];x=c['localization'][language];p['product_language']=language
    for k in ('title','audience','goal','out_of_scope'):p[k]=x[k]
    c['positioning']=x['positioning']
    for k in ('inputs','outputs','failure_boundary'):c['architecture'][k]=x[k]
    c['safety']['restriction']=x['safety_restriction']
    for row in c['workflow']:row.update(x['workflow'][row['id']])
    for row in c['knowledge']:
        if row['use']=='PRODUCT_REFERENCE':row.update(x['knowledge'][row['id']])
    for row in c['dependencies']:row.update(x['dependencies'][row['id']])
    for row in c['artifacts']:row.update(x['artifacts'][row['path']])
    return p


class ModeTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.EngineeringTests('test_prd_scope_and_report_traceability')
        self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.s=self.f.s;self.root=self.f.root;self.license=self.f.license
        self.p=copy.deepcopy(self.f.p);self.art=copy.deepcopy(self.f.artifacts)
        c=self.p['engineering'];c['version']=2
        for path,content in [('LICENSE.md','Original synthetic QA fixture. Not a commercial license.'),('CHANGELOG.md','Original QA version 0.1.0.')]:
            c['artifacts'].append({'path':path,'role':'document','requirement_ids':['R001'],'knowledge_ids':['K001'],'dependency_ids':[],'acceptance':'Review original test documentation'})
            self.art['files'].append({'path':path,'content':content,'requirement_ids':['R001']})
        c['provenance']={a['path']:{'origin':'ORIGINAL','basis':'ORIGINAL','source':'Original synthetic QA authorship','terms':'Test fixture only'} for a in c['artifacts']}
        c['localization']=translations(self.p)

    def row(self,job='a',revision=0,blueprint=None,base=None,source=None,targets=None,reason_citations=None,rights=None):
        return {'job':job,'revision':revision,'blueprint':copy.deepcopy(self.p if blueprint is None else blueprint),
                'base_version':base,'source_directory':source,'rights':rights,'reason':'Original QA request',
                'targets':targets or [],'reason_citations':reason_citations or []}

    def run_mode(self,mode,*items):
        req={'mode':mode,'jobs':list(items)}
        pre=modes.preview(self.s,req,license_path=self.license)
        applied=modes.apply(self.s,req,expected_sha256=pre['sha256'],confirm=lambda _:True,license_path=self.license)
        self.assertTrue(applied['ok'],applied);self.assertFalse(applied['production_authorized'])
        return applied['results'][0]['plan']

    def start(self,report,job='a',action='start',rev=0):
        scope=report['scope_sha256']
        approve(self.s,job,expected_revision=report['revision'],expected_digest=scope,confirm=lambda _:True)
        state=begin(self.s,job,action=action,expected_revision=rev,expected_scope=scope,authorize=lambda *_:True,license_path=self.license)
        return scope,state['revision']

    def build(self,scope,rev,art=None,job='a'):
        proposal=self.art if art is None else art
        p=prepare_product(self.s,job,proposal,expected_scope=scope,expected_revision=rev)
        return prepare_product(self.s,job,proposal,expected_scope=scope,expected_revision=rev,apply=True,
             expected_sha256=p['proposal_sha256'],license_path=self.license)

    def test_create_multilingual_standalone_and_transfer(self):
        save_preferences(self.root/'profiles/preferences.json',{'language':'ja','research_language':'ko','product_language':'en'})
        p=primary(copy.deepcopy(self.p),'zh-TW')
        report=self.run_mode('CREATE',self.row(blueprint=p))
        scope,rev=self.start(report)
        r=self.build(scope,rev)
        self.assertFalse(r['tests_executed']);self.assertEqual(len(r['manifest']['files']),27)
        directory=self.s.store.directory('a')/'source/product-0.1.0'
        self.assertIn('商品語言: zh-TW',(directory/'SKILL.md').read_text(encoding='utf-8'))
        self.assertIn('計算非空白行數',(directory/'locales/zh-TW/INSTRUCTIONS.md').read_text(encoding='utf-8'))
        self.assertIn('计算非空白行数',(directory/'locales/zh-CN/INSTRUCTIONS.md').read_text(encoding='utf-8'))
        self.assertIn('Count nonempty lines',(directory/'locales/en/KNOWLEDGE.md').read_text(encoding='utf-8'))
        self.assertNotIn('Internal-only QA marker',''.join(x.read_text(encoding='utf-8') for x in directory.rglob('*.md')))
        self.assertEqual(inspect(self.s,'a','0.1.0')['static_status'],'PASS')
        report=modes.originality(self.s,'a','0.1.0')
        self.assertEqual(report['independent_originality'],'NOT_RUN')
        self.assertFalse(any(r['exact_baseline_match'] for r in report['files']))
        z=self.root/'localized-DRAFT.zip'
        export_draft(self.s,'a','0.1.0',z,expected_sha256=report['manifest_sha256'],license_path=self.license)
        target=self.root/'isolated';target.mkdir()
        with zipfile.ZipFile(z) as arc:arc.extractall(target)
        from jsonschema import Draft202012Validator
        schema=Draft202012Validator(json.loads((target/'references/output.schema.json').read_text()))
        for lang,value,count in [('en','one\n\ntwo',2),('zh-TW','第一行\n第二行',2),('zh-CN','一行\n  ',1),('en','',0)]:
            self.assertTrue((target/f'locales/{lang}/GUIDE.md').exists())
            actual=subprocess.run([sys.executable,'-I','-B',str(target/'scripts/count.py')],input=value,text=True,encoding='utf-8',
                    cwd=target,env={**os.environ,'PYTHONPATH':''},capture_output=True,check=True,timeout=10)
            obj=json.loads(actual.stdout);schema.validate(obj);self.assertEqual(obj,{'count':count})
        transfer=self.root/'transfer.zip'
        export_snapshot(self.s,'a',transfer,confirm=lambda:True,license_path=self.license)
        import_snapshot(self.s,transfer,'restored',license_path=self.license)
        restored=self.s._read(self.s.store.directory('restored'))
        self.assertFalse(scope_approved(restored))
        self.assertEqual(restored['review']['product_blueprint']['engineering']['localization'],p['engineering']['localization'])
        self.assertEqual(verify_artifacts(self.s,'restored','0.1.0')['manifest_sha256'],report['manifest_sha256'])

    def test_batch_preview_consent_and_no_automatic_start(self):
        self.s.store.create('b');self.s.import_documents('b',self.root,['brief.md'])
        req={'mode':'BATCH','jobs':[self.row(),self.row(job='b')]}
        v=modes.preview(self.s,req,license_path=self.license)
        with self.assertRaises(PermissionError):modes.apply(self.s,req,expected_sha256=v['sha256'],confirm=lambda _:False,license_path=self.license)
        self.assertIsNone(self.s._read(self.s.store.directory('a'))['review'])
        r=modes.apply(self.s,req,expected_sha256=v['sha256'],confirm=lambda _:True,license_path=self.license)
        self.assertTrue(r['ok']);self.assertEqual(len(r['results']),2)
        for job in ('a','b'):
            self.assertEqual(self.s.store.read(job)['status'],'QUEUED')
            self.assertFalse(scope_approved(self.s._read(self.s.store.directory(job))))

    def test_convert_hash_bound_and_no_source_execution(self):
        source=self.root/'original';source.mkdir()
        (source/'SKILL.md').write_text('---\nname: old-fixture\ndescription: Original fixture\n---\nOld instructions',encoding='utf-8')
        (source/'scripts').mkdir();(source/'scripts/count.py').write_text('raise RuntimeError("never execute imported baseline")',encoding='utf-8')
        targets=['SKILL.md']+[r['path'] for r in self.p['engineering']['artifacts']]
        row=self.row(source=str(source),targets=targets,rights={'basis':'ORIGINAL','terms':'Original QA conversion'})
        req={'mode':'CONVERT','jobs':[row]}
        pre=modes.preview(self.s,req,license_path=self.license)
        def mutate(_):
            (source/'SKILL.md').write_text('Changed original',encoding='utf-8');return True
        with self.assertRaises(ValueError):modes.apply(self.s,req,expected_sha256=pre['sha256'],confirm=mutate,license_path=self.license)
        (source/'SKILL.md').write_text('---\nname: old-fixture\ndescription: Original fixture\n---\nOld instructions',encoding='utf-8')
        p=self.run_mode('CONVERT',row);scope,rev=self.start(p)
        r=self.build(scope,rev);self.assertFalse(r['tests_executed'])
        self.assertNotIn('never execute imported baseline',(self.s.store.directory('a')/'source/product-0.1.0/scripts/count.py').read_text())
        self.assertEqual((source/'scripts/count.py').read_text(),'raise RuntimeError("never execute imported baseline")')

    def test_upgrade_and_repair_real_versions_and_delta(self):
        # Intentionally defective ORIGINAL fixture: whitespace-only lines counted.
        next(x for x in self.art['files'] if x['path']=='scripts/count.py')['content']=fixture.SCRIPT.replace('bool(line.strip())','bool(line)')
        p=self.run_mode('CREATE',self.row());scope,rev=self.start(p)
        self.build(scope,rev)
        baseline=verify_artifacts(self.s,'a','0.1.0')['manifest_sha256']
        self.s.store.apply('a','pause',expected_revision=rev)
        row=self.row(revision=2,base='0.1.0',targets=['templates/report.md'],rights={'basis':'ORIGINAL','terms':'Original QA update'})
        p=self.run_mode('UPGRADE',row);scope,rev=self.start(p,action='resume',rev=2)
        a=copy.deepcopy(self.art);a['version']='0.2.0';next(x for x in a['files'] if x['path']=='templates/report.md')['content']+='\nUpdated template'
        unchanged=copy.deepcopy(self.art);unchanged['version']='0.2.0'
        with self.assertRaises(ValueError):self.build(scope,rev,unchanged)
        bad=copy.deepcopy(a);next(x for x in bad['files'] if x['path']=='scripts/count.py')['content']+='\n# unrelated change'
        with self.assertRaises(ValueError):self.build(scope,rev,bad)
        self.build(scope,rev,a)
        self.assertEqual(verify_artifacts(self.s,'a','0.1.0')['manifest_sha256'],baseline)
        def observed(version):
            path=self.s.store.directory('a')/('source/product-'+version)/'scripts/count.py'
            result=subprocess.run([sys.executable,'-I','-B',str(path)],input='   ',text=True,encoding='utf-8',
                                  capture_output=True,check=True,timeout=10)
            return json.loads(result.stdout)
        self.assertEqual(observed('0.2.0'),{'count':1})
        self.s.store.apply('a','pause',expected_revision=rev)
        feedback=self.root/'feedback.md';feedback.write_text('Observed count=1 for whitespace-only input; expected count=0.',encoding='utf-8')
        intake=self.s.import_documents('a',self.root,['brief.md','feedback.md'],expected_revision=4)
        source=intake['intake']['documents'][1]
        citation={'source_id':source['source_id'],'start_line':1,'end_line':1,'sha256':source['sha256']}
        row=self.row(revision=5,base='0.2.0',targets=['scripts/count.py'],rights={'basis':'ORIGINAL','terms':'Original QA repair'},reason_citations=[citation])
        row['reason']='Fix reproduced whitespace-only error: expected 0, observed 1.'
        p=self.run_mode('REPAIR',row);scope,rev=self.start(p,action='resume',rev=4)
        a['version']='0.3.0';next(x for x in a['files'] if x['path']=='scripts/count.py')['content']=fixture.SCRIPT
        self.build(scope,rev,a)
        self.assertEqual(observed('0.3.0'),{'count':0})
        self.assertEqual(observed('0.2.0'),{'count':1})
        r=modes.originality(self.s,'a','0.3.0')
        self.assertTrue(any(x['exact_baseline_match'] for x in r['files']))
        self.assertFalse(next(x for x in r['files'] if x['path']=='scripts/count.py')['exact_baseline_match'])
        self.assertEqual(inspect(self.s,'a','0.3.0')['static_status'],'PASS')
        self.assertFalse(r['release_authorized'])

    def test_missing_translation_and_rights_block_or_reject(self):
        p=copy.deepcopy(self.p);p['engineering']['localization'].pop('zh-CN')
        with self.assertRaises(ValueError):modes.preview(self.s,{'mode':'CREATE','jobs':[self.row(blueprint=p)]},license_path=self.license)
        p=copy.deepcopy(self.p);p['engineering']['localization']['en']['goal']='Unapproved goal'
        with self.assertRaises(ValueError):modes.preview(self.s,{'mode':'CREATE','jobs':[self.row(blueprint=p)]},license_path=self.license)
        p=copy.deepcopy(self.p);p['engineering']['provenance']['scripts/count.py']['basis']='UNKNOWN'
        r=self.run_mode('CREATE',self.row(blueprint=p))
        self.assertIn('ARTIFACT_RIGHTS_UNRESOLVED:scripts/count.py',r['engineering']['blockers'])
        with self.assertRaises(ValueError):approve(self.s,'a',expected_revision=r['revision'],expected_digest=r['scope_sha256'],confirm=lambda _:True)

    def test_baseline_tamper_and_no_downgrade(self):
        p=self.run_mode('CREATE',self.row());scope,rev=self.start(p);self.build(scope,rev)
        self.s.store.apply('a','pause',expected_revision=rev)
        with self.assertRaises(ValueError):prepare(self.s,'a',self.f.p,expected_revision=2,amend=True)
        row=self.row(revision=2,base='0.1.0',targets=['scripts/count.py'],rights={'basis':'ORIGINAL','terms':'QA'})
        req={'mode':'UPGRADE','jobs':[row]};pre=modes.preview(self.s,req,license_path=self.license)
        def mutate(_):
            (self.s.store.directory('a')/'source/product-0.1.0/scripts/count.py').write_text('changed',encoding='utf-8');return True
        with self.assertRaises(ValueError):modes.apply(self.s,req,expected_sha256=pre['sha256'],confirm=mutate,license_path=self.license)

    def test_cli_and_gui_forms_use_same_mode(self):
        request={'mode':'CREATE','jobs':[self.row()]}
        file=self.root/'mode.json';file.write_text(json.dumps(request),encoding='utf-8')
        rc,r=self.f.call('product-mode-preview',str(file));self.assertEqual(rc,0)
        from snowrealm_factory.gui import Controller
        c=Controller(self.root,self.license)
        self.assertEqual(c.run_form('product-mode-preview',{'file':str(file)})[1],r)
        rc,applied=c.run_form('product-mode-apply',{'file':str(file),'sha256':r['sha256']},confirm=lambda _:True)
        self.assertEqual(rc,0);self.assertFalse(applied['production_authorized'])
        self.assertIsNone(self.s._read(self.s.store.directory('a'))['approval'])

    def test_batch_fail_stop_after_first_plan(self):
        from unittest.mock import patch
        self.s.store.create('b');self.s.import_documents('b',self.root,['brief.md'])
        self.s.store.create('c');self.s.import_documents('c',self.root,['brief.md'])
        request={'mode':'BATCH','jobs':[self.row(),self.row(job='b'),self.row(job='c')]}
        v=modes.preview(self.s,request,license_path=self.license)
        original=modes.prepare
        def race(service,job,proposal,**kwargs):
            if job=='b' and kwargs.get('apply'):raise ValueError('simulated concurrent revision conflict')
            return original(service,job,proposal,**kwargs)
        with patch.object(modes,'prepare',side_effect=race):
            r=modes.apply(self.s,request,expected_sha256=v['sha256'],confirm=lambda _:True,license_path=self.license)
        self.assertFalse(r['ok']);self.assertEqual(r['not_run'],1)
        self.assertEqual([x['status'] for x in r['results']],['PLANNED','FAILED'])
        self.assertIsNone(self.s._read(self.s.store.directory('c'))['review'])
        self.assertFalse(scope_approved(self.s._read(self.s.store.directory('a'))))
