"""Independent workspace handover and privacy acceptance with real test signatures."""
import base64
import hashlib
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
from snowrealm_factory import licensing, text_handover
from snowrealm_factory.bootstrap import save_preferences
from snowrealm_factory.checkpoints import Checkpoints
from snowrealm_factory.github_handover import create_handover, verify_handover
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import approve, scope_digest
from snowrealm_factory.portable import export_snapshot, import_snapshot, read_snapshot, compare_snapshots
from snowrealm_factory.production_gate import begin
from snowrealm_factory.tasks import evidence


class TransferAcceptance(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.s=IntakeService(self.root/'sender');self.s.store.create('a');self.job=self.s.store.directory('a')
        key=Ed25519PrivateKey.generate();self.pub=self.root/'trust.pem'
        self.pub.write_bytes(key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.license=self.root/'license.json'
        claims=dict(product=licensing.PRODUCT,edition='creator',license_id='test',release_series=licensing.RELEASE_SERIES)
        self.license.write_text(json.dumps(dict(payload=claims,signature=base64.b64encode(key.sign(licensing.canonical(claims))).decode())))
        original=licensing.verify
        p=patch.object(licensing,'verify',side_effect=lambda path:original(path,self.pub));p.start();self.addCleanup(p.stop)
        (self.root/'idea.md').write_text('Build invoice helper',encoding='utf-8')
        self.s.import_documents('a',self.root,['idea.md'])
        self.s.review('a',[dict(id='R001',kind='requirement',text='Invoice',sources=[dict(source_id='D001',start_line=1,end_line=1)])],
                      [dict(id='S00-T001',title='Plan',acceptance='Review',depends_on=[],status='TODO')],expected_revision=0)
        self.path=self.root/'source.zip';self.receiver=IntakeService(self.root/'receiver')
    def put(self,name,raw):
        p=self.job/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    def export(self):
        return export_snapshot(self.s,'a',self.path,license_path=self.license,confirm=lambda:True)
    def languages(self):
        save_preferences(self.s.store.root.parent/'profiles/preferences.json',dict(language='ja',language_confirmed=True,
            conversation_language='zh-TW',research_language='en',product_language='de',documentation_language='ar',
            github_opt_in=True,allow_paid_api=True,target_market='private-market-label'))
    def assert_recovered(self,job):
        self.assertEqual(self.receiver.store.read(job)['status'],'QUEUED')
        p=self.receiver._read(self.receiver.store.directory(job))
        self.assertIsNone(p['approval']);self.assertFalse(p['production_authorized'])
        self.assertEqual(p['intake']['documents'][0]['content'],'Build invoice helper')
        self.assertEqual(p['review']['items'][0]['id'],'R001');self.assertEqual(p['tasks'][0]['id'],'S00-T001')
        return p
    def test_zip_independent_process_offline_resume(self):
        self.languages();self.put('source/SKILL.md',b'# Invoice helper');self.put('scripts/inert.py',b'raise RuntimeError("must not execute")')
        self.put('decisions.md',b'Keep offline');self.put('next-action.md',b'Review output')
        self.put('private/customer.txt',b'customer record not shared');self.put('license.json',b'local only')
        self.put('evidence/result.txt',b'PASS')
        p=self.s._read(self.job);p['tasks'][0].update(status='PASS',evidence=evidence(self.job,'evidence/result.txt','0.2.0'));self.s._save(self.job,p)
        d=scope_digest(p);approve(self.s,'a',expected_revision=1,expected_digest=d,confirm=lambda _:True)
        begin(self.s,'a',action='start',expected_revision=0,expected_scope=d,authorize=lambda *_:True,license_path=self.license)
        self.export();records=read_snapshot(self.path)
        self.assertNotIn('private/customer.txt',records);self.assertNotIn('license.json',records)
        ctx=json.loads(records['handover-context.json']);self.assertEqual(ctx['languages']['documentation_language'],'ar')
        self.assertTrue(ctx['requires_confirmation']);self.assertNotIn('private-market-label',str(records));self.assertNotIn('allow_paid_api',str(ctx))
        profile=self.receiver.store.root.parent/'profiles/preferences.json'
        save_preferences(profile,dict(language='en',language_confirmed=True));old=profile.read_bytes()
        script='''import sys,socket,json
from unittest.mock import patch
from snowrealm_factory import licensing
from snowrealm_factory.core_cli import main
from snowrealm_factory.host_adapter import launch
from pathlib import Path
original=licensing.verify
with patch.object(licensing,'verify',side_effect=lambda p:original(p,Path(sys.argv[1]))), patch.object(socket.socket,'connect',side_effect=AssertionError('offline')):
    assert main(['--workspace',sys.argv[2],'--license',sys.argv[3],'import','b',sys.argv[4]])==0
    ctx=json.loads((Path(sys.argv[2])/'jobs/b/handover-context.json').read_text())
    state=launch('other',locale_hint=ctx['languages']['language'])
    assert state['step']=='SELECT_LANGUAGE' and state['recommended']=='ja'
'''
        env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'src')}
        proc=subprocess.run([sys.executable,'-c',script,str(self.pub),str(self.receiver.store.root.parent),str(self.license),str(self.path)],env=env,capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stderr)
        plan=self.assert_recovered('b');b=self.receiver.store.directory('b')
        self.assertEqual((b/'source/SKILL.md').read_bytes(),b'# Invoice helper');self.assertEqual((b/'next-action.md').read_bytes(),b'Review output')
        self.assertEqual(profile.read_bytes(),old);self.assertEqual(plan['tasks'][0]['status'],'REVIEW');self.assertNotIn('evidence',plan['tasks'][0])
        with self.assertRaises(PermissionError):
            begin(self.receiver,'b',action='start',expected_revision=0,expected_scope=scope_digest(plan),authorize=lambda *_:True,license_path=self.license)
    def test_text_roundtrip_stale_preview(self):
        self.languages();self.put('source/SKILL.md',b'not shared as text');self.put('decisions.md',b'Use offline')
        content=text_handover.render(self.s,'a',license_path=self.license,confirm=lambda:True)
        self.assertNotIn('not shared as text',content);path=self.root/'handover.md';path.write_text(content,encoding='utf-8')
        sha=text_handover.preview(path,license_path=self.license)['sha256']
        def change(_):
            path.write_text(content.replace('Use offline','Use local'),encoding='utf-8');return True
        with self.assertRaises(ValueError):text_handover.restore(self.receiver,path,'b',expected_sha256=sha,confirm=change,license_path=self.license)
        self.assertFalse(self.receiver.store.directory('b').exists());path.write_text(content,encoding='utf-8')
        r=text_handover.restore(self.receiver,path,'b',expected_sha256=sha,confirm=lambda _:True,license_path=self.license)
        self.assertTrue(r['missing_artifacts']);self.assert_recovered('b');b=self.receiver.store.directory('b')
        self.assertFalse((b/'source').exists());self.assertEqual((b/'decisions.md').read_bytes(),b'Use offline')
        self.assertEqual(json.loads((b/'handover-context.json').read_text())['languages']['language'],'ja')
    def test_text_crlf_normalization_preserves_raw_preview_digest(self):
        content=text_handover.render(self.s,'a',license_path=self.license,confirm=lambda:True)
        path=self.root/'native-editor.md'
        lf=content.encode('utf-8');crlf=lf.replace(b'\n',b'\r\n')
        path.write_bytes(crlf)
        preview=text_handover.preview(path,license_path=self.license)
        self.assertEqual(preview['sha256'],hashlib.sha256(crlf).hexdigest())
        path.write_bytes(lf)
        with self.assertRaises(ValueError):
            text_handover.restore(self.receiver,path,'b',expected_sha256=preview['sha256'],confirm=lambda _:True,license_path=self.license)
        self.assertFalse(self.receiver.store.directory('b').exists())
        path.write_bytes(crlf)
        text_handover.restore(self.receiver,path,'b',expected_sha256=preview['sha256'],confirm=lambda _:True,license_path=self.license)
        self.assert_recovered('b')
    def test_private_paths_and_content(self):
        for name in ('source/private/customer.md','assets/backup.zip','evidence/customer-data/list.csv','source/settings.db'):
            with self.subTest(name=name):
                self.put(name,b'fixture')
                with self.assertRaises(ValueError):self.export()
                (self.job/name).unlink();parent=(self.job/name).parent
                while parent!=self.job and not list(parent.iterdir()):parent.rmdir();parent=parent.parent
        for raw in (b'SRF-PRIVATE: do not share',b'password = "'+b'x'*16+b'"'):
            self.put('decisions.md',raw)
            with self.assertRaises(ValueError):self.export()
            with self.assertRaises(ValueError):text_handover.render(self.s,'a',license_path=self.license,confirm=lambda:True)
        (self.job/'decisions.md').unlink();p=self.s._read(self.job);p['intake']['documents'][0]['path']='private/idea.md';self.s._save(self.job,p)
        with self.assertRaises(ValueError):self.export()
        self.assertFalse(self.path.exists())
    def test_recomputed_manifest_does_not_authorize_private_data(self):
        self.languages();self.export()
        with zipfile.ZipFile(self.path) as z:original={n:z.read(n) for n in z.namelist()}
        def check(name,raw):
            files=dict(original);files[name]=raw;manifest=json.loads(files['manifest.json']);manifest['files'][name]=hashlib.sha256(raw).hexdigest();files['manifest.json']=json.dumps(manifest).encode()
            with zipfile.ZipFile(self.path,'w') as z:
                for k,v in files.items():z.writestr(k,v)
            with self.assertRaises(ValueError):import_snapshot(self.receiver,self.path,'b',license_path=self.license)
            self.assertFalse(self.receiver.store.directory('b').exists())
        check('source/private/data.md',b'fixture')
        ctx=json.loads(original['handover-context.json']);ctx['requires_confirmation']=False;check('handover-context.json',json.dumps(ctx).encode())
        p=json.loads(original['planning.json']);p['intake']['documents'][0]['private_metadata']='fixture';check('planning.json',json.dumps(p).encode())
    def test_conflict_and_exact_rollback(self):
        cp=Checkpoints(self.s,self.license);self.put('source/a.md',b'base');base=cp.create('a',confirm=lambda:True)['checkpoint_id']
        self.put('source/a.md',b'left');left=cp.create('a',confirm=lambda:True)['checkpoint_id']
        self.put('source/a.md',b'right');right=cp.create('a',confirm=lambda:True)['checkpoint_id']
        report=cp.compare('a',left,right,base=base);self.assertEqual(report['conflicts'],['source/a.md']);self.assertFalse(report['auto_merge'])
        self.assertEqual(compare_snapshots(cp._archive('a',left),cp._archive('a',right),base=cp._archive('a',base),license_path=self.license)['conflicts'],['source/a.md'])
        def swap():cp._archive('a',base).write_bytes(cp._archive('a',right).read_bytes());return True
        with self.assertRaises(ValueError):cp.restore('a',base,'rollback',confirm=swap)
        self.assertFalse(self.s.store.directory('rollback').exists());cp.restore('a',left,'rollback',confirm=lambda:True)
        self.assertEqual((self.s.store.directory('rollback')/'source/a.md').read_bytes(),b'left');self.assertEqual((self.job/'source/a.md').read_bytes(),b'right')
    def test_actual_local_git_ref_isolation(self):
        work=self.root/'git';work.mkdir()
        def git(*args):return subprocess.run(['git','-C',str(work),*args],capture_output=True,text=True,check=True,timeout=20).stdout.strip()
        git('init','-b','main');git('config','user.name','QA');git('config','user.email','qa@example.invalid')
        (work/'README.md').write_text('synthetic');git('add','README.md');git('commit','-m','fixture');sha=git('rev-parse','HEAD')
        class Adapter:
            def repository(self,name):return dict(repository_full_name=name,visibility='private',permissions=dict(push=True,pull=True),repository_id=123)
            def resolve_commit(self,name,commit):return git('rev-parse',commit+'^{commit}')
            def create_branch(self,name,branch,commit):git('update-ref','refs/heads/'+branch,commit,'0'*40)
            def branch_head(self,name,branch):return git('rev-parse','refs/heads/'+branch)
        adapter=Adapter();r=create_handover(adapter,'owner/fixture',sha,license_path=self.license,confirm=lambda _:True)
        self.assertEqual(git('rev-parse','main'),sha);self.assertEqual(git('symbolic-ref','--short','HEAD'),'main')
        self.assertEqual(verify_handover(adapter,r,license_path=self.license)['status'],'VERIFIED_REFERENCE')
        git('update-ref','-d','refs/heads/'+r['branch'])
        with self.assertRaises(subprocess.CalledProcessError):verify_handover(adapter,r,license_path=self.license)
    def test_disguised_archive_and_document_digest(self):
        self.put('assets/opaque.bin',b'PK\x03\x04' + b'data')
        with self.assertRaises(ValueError):self.export()
        (self.job/'assets/opaque.bin').unlink()
        p=self.s._read(self.job);p['intake']['documents'][0]['content']='Forged document';self.s._save(self.job,p)
        with self.assertRaises(ValueError):self.export()
        self.assertFalse(self.path.exists())
    def test_receiver_permissions_and_tampered_descriptor(self):
        class Adapter:
            def __init__(self):self.info=dict(repository_full_name='owner/repo',visibility='private',permissions=dict(push=True,pull=True));self.head='a'*40
            def repository(self,name):return self.info
            def resolve_commit(self,name,sha):return sha
            def create_branch(self,name,branch,sha):self.head=sha
            def branch_head(self,name,branch):return self.head
        a=Adapter();r=create_handover(a,'owner/repo','a'*40,license_path=self.license,confirm=lambda _:True)
        with self.assertRaises(ValueError):verify_handover(a,{**r,'production_authorized':True},license_path=self.license)
        a.info['permissions']['pull']=False
        with self.assertRaises(PermissionError):verify_handover(a,r,license_path=self.license)
        a.info['permissions']['pull']=True;a.head='b'*40
        with self.assertRaises(ValueError):verify_handover(a,r,license_path=self.license)
