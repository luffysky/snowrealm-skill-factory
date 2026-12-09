"""Public paid-entry inventory and actual signature/edition-negative matrix.

The application gates are not DRM; private local storage primitives and
modified clients are outside the entitlement trust boundary.
"""
import base64
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from snowrealm_factory import (licensing, acceptance, benchmark, quality_score, quality,
    product_artifacts, product_blueprint, opportunity, research_tools, delivery,
    release, portable, text_handover, github_handover)
from snowrealm_factory.interaction import batch_preview, batch_run
from snowrealm_factory.engineering import prepare_product
from snowrealm_factory import production_modes, test_capture, paired_capture, commercial_delivery, quality_workflow, commercial_workflow
from snowrealm_factory.discovery import report, select_review, ResearchLibrary
from snowrealm_factory.catalog import Catalog
from snowrealm_factory.checkpoints import Checkpoints
from snowrealm_factory.core_cli import main
from snowrealm_factory.gui import Controller
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.production_gate import begin
from snowrealm_factory.research_store import ResearchStore


class PublicEntitlementMatrixTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.s=IntakeService(self.root);self.s.store.create('a')
        self.key=Ed25519PrivateKey.generate();self.pub=self.root/'public.pem'
        self.pub.write_bytes(self.key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
        self.license=self.root/'license.json'
        original=licensing.verify
        p=patch.object(licensing,'verify',side_effect=lambda path:original(path,self.pub))
        p.start();self.addCleanup(p.stop)
        self.issue()
    def issue(self,**kw):
        p=dict(product=licensing.PRODUCT,edition='enterprise',license_id='fixture',release_series=licensing.RELEASE_SERIES)|kw
        self.license.write_text(json.dumps(dict(payload=p,signature=base64.b64encode(self.key.sign(licensing.canonical(p))).decode())))
    def paid(self,path):
        s=self.s;root=self.root;bad=root/'absent';yes=lambda *_:True;sha='a'*64
        c=Catalog(root,path);cp=Checkpoints(s,path);rs=ResearchStore(s,path)
        return [
            ('advance',lambda:begin(s,'a',action='start',expected_revision=0,expected_scope=sha,authorize=yes,license_path=path)),
            ('discover',lambda:opportunity.select({},'C001',expected_sha256=sha,confirm=yes,license_path=path)),
            ('discover',lambda:research_tools.experiment({},'C001',{},license_path=path)),
            ('discover',lambda:research_tools.portfolio(s,license_path=path)),
            ('discover',lambda:rs.save('a',bad)),
            ('discover',lambda:rs.history('a')),
            ('discover',lambda:rs.compare('a',sha,sha)),
            ('discover',lambda:rs.promote('a',sha,'C001',confirm=yes)),
            ('scaffold',lambda:product_blueprint.prepare(s,'a',{},expected_revision=0,apply=True,license_path=path)),
            ('scaffold',lambda:product_blueprint.export_report(s,'a',bad,expected_revision=0,license_path=path)),
            ('scaffold',lambda:product_artifacts.prepare_artifacts(s,'a',{},expected_scope=sha,expected_revision=0,apply=True,license_path=path)),
            ('record',lambda:quality.record(s,'a','S00-T001','scope',expected_revision=0,expected_scope=sha,expected_manifest=sha,status='PASS',reason='fixture',confirm=yes,license_path=path)),
            ('record',lambda:acceptance.evaluate(s,'a','0.2.0',{},license_path=path)),
            ('benchmark',lambda:benchmark.evaluate(s,'a','0.2.0',{},license_path=path)),
            ('benchmark',lambda:quality_score.score(s,'a','0.2.0',{},{},{},license_path=path)),
            ('package',lambda:product_artifacts.export_draft(s,'a','0.2.0',bad,expected_sha256=sha,license_path=path)),
            ('package',lambda:delivery.package(s,'a','0.2.0',bad,kind='buyer',expected_sha256=sha,confirm=yes,license_path=path)),
            ('package',lambda:release.release(s,'a','0.2.0',{},{},bad,sha,bad,expected_sha256=sha,confirm=yes,license_path=path)),
            ('package',lambda:c.record_release('a','0.2.0',sha,sha,bad)),
            ('package',lambda:c.recover_release('a','0.2.0',bad,expected_sha256=sha,confirm=yes)),
            ('package',lambda:c.export_release('a','0.2.0',bad,expected_sha256=sha,confirm=yes)),
            ('package',lambda:c.export_update('a','1.0.0','1.1.0',bad,bad,expected_sha256=sha,confirm=yes)),
            ('record',lambda:c.add_feedback('a','0.2.0','bug','fixture')),
            ('record',lambda:c.transition('a'*32,'TRIAGED',expected_revision=0,note='fixture')),
            ('record',lambda:c.repair_brief('a','0.2.0')),
            ('handover',lambda:portable.export_snapshot(s,'a',bad,confirm=yes,license_path=path)),
            ('handover',lambda:portable.import_snapshot(s,bad,'b',license_path=path)),
            ('handover',lambda:portable.compare_snapshots(bad,bad,license_path=path)),
            ('handover',lambda:text_handover.preview(bad,license_path=path)),
            ('handover',lambda:text_handover.restore(s,bad,'b',expected_sha256=sha,confirm=yes,license_path=path)),
            ('handover',lambda:github_handover.verify_handover(None,{},license_path=path)),
            ('handover',lambda:text_handover.render(s,'a',confirm=yes,license_path=path)),
            ('handover',lambda:github_handover.create_handover(None,'owner/private','a'*40,confirm=yes,license_path=path)),
            ('handover',lambda:cp.create('a',confirm=yes)),
            ('handover',lambda:cp.list('a')),
            ('handover',lambda:cp.records('a','a'*32)),
            ('handover',lambda:cp.compare('a','a'*32,'b'*32)),
            ('handover',lambda:cp.restore('a','a'*32,'b',confirm=yes)),
            ('batch',lambda:batch_preview(bad,license_path=path)),
            ('batch',lambda:batch_run(root,bad,expected_sha256=sha,authorize=yes,license_path=path)),
            ('discover',lambda:report({},license_path=path)),
            ('discover',lambda:select_review({},'C001',expected_sha256=sha,confirm=yes,license_path=path)),
            ('discover',lambda:ResearchLibrary(root,path).save({})),
            ('discover',lambda:ResearchLibrary(root,path).load(sha)),
            ('discover',lambda:ResearchLibrary(root,path).list()),
            ('scaffold',lambda:prepare_product(s,'a',{},expected_scope=sha,expected_revision=0,apply=True,license_path=path)),
            ('scaffold',lambda:production_modes.preview(s,{'mode':'CREATE','jobs':[{'job':'a'}]},license_path=path)),
            ('scaffold',lambda:production_modes.apply(s,{'mode':'CREATE','jobs':[{'job':'a'}]},expected_sha256=sha,confirm=yes,license_path=path)),
            ('batch',lambda:production_modes.preview(s,{'mode':'BATCH','jobs':[{'job':'a'},{'job':'b'}]},license_path=path)),
            ('batch',lambda:production_modes.apply(s,{'mode':'BATCH','jobs':[{'job':'a'},{'job':'b'}]},expected_sha256=sha,confirm=yes,license_path=path)),
            ('record',lambda:test_capture.capture(s,'a','0.1.0',expected_sha256=sha,adapter=yes,confirm=yes,license_path=path)),
            ('record',lambda:test_capture.retest_plan(s,'a','0.1.0',{},license_path=path)),
            ('record',lambda:test_capture.compare_retest(s,'a','0.1.0',{},{},license_path=path)),
            ('record',lambda:paired_capture.capture(s,'a','0.1.0',{},expected_sha256=sha,adapter=yes,confirm=yes,license_path=path)),
            ('package',lambda:commercial_delivery.listing_preview(s,'a','0.1.0',{},license_path=path)),
            ('benchmark',lambda:quality_workflow.register(s,'a','0.1.0',{},expected_sha256=sha,confirm=yes,license_path=path)),
            ('benchmark',lambda:quality_workflow.report(s,'a','0.1.0',{},{},license_path=path)),
            ('package',lambda:commercial_workflow.materials(s,'a','0.1.0',{},{},{},'en','itch.io',license_path=path)),
            ('package',lambda:commercial_workflow.github_draft(s,'a','0.1.0',{},{},bad,sha,bad,'a/b','a'*40,quality={},license_path=path)),
            ('gui',lambda:Controller(root,path)),
        ]
    def deny_all(self,path,mode):
        ops=self.paid(path)
        self.assertEqual(len(ops),60)
        for index,(feature,operation) in enumerate(ops):
            with self.subTest(mode=mode,feature=feature,entry=index):
                community_allowed = mode in ('absent','community','distribution-ceiling') and licensing.FEATURES[feature] == 0
                if community_allowed:
                    self.assertEqual(licensing.require(feature,path)['edition'],'community')
                    continue
                with self.assertRaisesRegex(PermissionError,'requires a higher edition|License verification failed'):
                    operation()
        self.assertEqual(self.s.store.read('a')['revision'],0)
        self.assertFalse(self.s.store.directory('b').exists())
        self.assertFalse((self.root/'absent').exists())
    def test_absent_and_community(self):
        self.deny_all(None,'absent')
        self.issue(edition='community');self.deny_all(self.license,'community')

    def test_community_full_single_skill_core_and_paid_scale_gates(self):
        self.issue(edition='community')
        for feature in ('discover','scaffold','advance','record','package','gui','validate'):
            with self.subTest(feature=feature):
                self.assertEqual(licensing.require(feature,self.license)['edition'],'community')
        for feature in ('batch','benchmark','adapt','custom_policy','enterprise_policy'):
            with self.subTest(feature=feature),self.assertRaises(PermissionError):
                licensing.require(feature,self.license)
    def test_expired_wrong_series_wrong_product_and_tampered(self):
        for mode,claims in [('expired',{'expires_at':'2000-01-01T00:00:00Z'}),
                            ('wrong-series',{'release_series':'1.0'}),
                            ('wrong-product',{'product':'other'})]:
            self.issue(**claims);self.deny_all(self.license,mode)
        self.issue(edition='creator')
        envelope=json.loads(self.license.read_text())
        envelope['payload']['edition']='enterprise'
        self.license.write_text(json.dumps(envelope));self.deny_all(self.license,'tampered')
    def test_all_edition_levels_and_ceiling(self):
        for edition,level in licensing.LEVELS.items():
            self.issue(edition=edition)
            for feature,minimum in licensing.FEATURES.items():
                with self.subTest(edition=edition,feature=feature):
                    if level>=minimum:self.assertEqual(licensing.require(feature,self.license)['edition'],edition)
                    else:self.assertRaises(PermissionError,licensing.require,feature,self.license)
        policy=self.root/'policy.json'
        policy.write_text(json.dumps(dict(schema_version=1,product=licensing.PRODUCT,release_series=licensing.RELEASE_SERIES,edition='community')))
        with patch.object(licensing,'EDITION_POLICY',policy):
            self.issue();self.deny_all(self.license,'distribution-ceiling')
    def test_recheck_handover_after_confirmation(self):
        def expire(*_):
            self.issue(expires_at='2000-01-01T00:00:00Z')
            return True
        for operation in (
            lambda:portable.export_snapshot(self.s,'a',self.root/'out.zip',confirm=expire,license_path=self.license),
            lambda:text_handover.render(self.s,'a',confirm=expire,license_path=self.license),
        ):
            self.issue()
            with self.assertRaisesRegex(PermissionError,'License verification failed'):operation()
        self.assertFalse((self.root/'out.zip').exists())
    def test_malformed_cli_json_is_redacted(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            code=main(['--workspace',str(self.root),'secret-argument-not-a-command'])
        self.assertEqual(code,2)
        self.assertEqual(json.loads(out.getvalue()),{'ok':False,'error':{'code':'INVALID_OR_CONFLICT'}})
        self.assertNotIn('secret-argument',out.getvalue())
