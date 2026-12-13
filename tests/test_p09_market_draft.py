import tempfile
import os
import shutil
import unittest
import sys
import json
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'packaging'))
from p09_market_preview import preview,generate,resume_preview

class MarketDraftTests(unittest.TestCase):
    def test_real_factory_community_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); work=root/'workspace'; output=root/'market-DRAFT.zip'
            p=preview(work)
            with self.assertRaises(PermissionError):
                generate(work,output,expected_scope=p['scope_sha256'],confirm=lambda _:False)
            self.assertFalse(output.exists())
            r=generate(work,output,expected_scope=p['scope_sha256'],confirm=lambda _:True)
            self.assertEqual(r['verification']['integrity'],'MATCH')
            self.assertFalse(r['release_authorized'])
            self.assertEqual(r['archive']['status'],'UNTESTED_DRAFT')
            with zipfile.ZipFile(output) as z:
                m=json.loads(z.read('manifest.json'))
                self.assertEqual(m['scope_sha256'],p['scope_sha256'])
                self.assertEqual(len(m['files']),5)
                self.assertEqual(m['status'],'UNTESTED')
                instructions = z.read('SKILL.md').decode('utf-8')
                self.assertIn('plain-text examples', instructions)
                self.assertIn('no radio buttons, selection widgets or default answer', instructions)
                self.assertIn('An unknown answer does not select a market', instructions)
                self.assertIn('Matched comparison: NOT_RUN', instructions)
                self.assertIn('name the specific differing or unknown conditions', instructions)
                self.assertIn('Never cite or claim to have read an unavailable file', instructions)
                self.assertIn('Do not rank speed, quality, capability, value, or sales potential', instructions)
                evidence_method = z.read('references/evidence-method.md').decode('utf-8')
                self.assertIn('means NOT_RUN and no ranking', evidence_method)
                self.assertIn('Live research: NOT_RUN; Current price: UNKNOWN; Market demand: UNKNOWN', instructions)
                memo = z.read('templates/decision-memo.md').decode('utf-8')
                self.assertIn('recipient rules from the decision memo verbatim', instructions)
                self.assertIn('wait for an explicit typed confirmation', memo)
                self.assertIn('Do not use checkboxes, selection widgets, selected-by-default actions', memo)
            self.assertIn('S04-T006',r['checklist'])

    def test_persisted_product_ledger_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); work=root/'workspace'; output=root/'market-DRAFT.zip'
            p=preview(work)
            r=generate(work,output,expected_scope=p['scope_sha256'],confirm=lambda _:True)
            resumed=resume_preview(work,output)
            self.assertEqual(resumed['scope_sha256'],p['scope_sha256'])
            self.assertEqual(resumed['version'],'0.1.6')
            self.assertEqual(len(resumed['pending_tasks']),6)
            self.assertEqual(resumed['handover'],'BLOCKED_PAID_ENTITLEMENT')
            self.assertFalse(resumed['production_authorized'])
            self.assertEqual(r['evidence']['behavioral_tests'],'NOT_RUN')
            capture=os.environ.get('SRF_P09_CAPTURE_DIR')
            if capture:
                target=Path(capture)
                target.mkdir(parents=True,exist_ok=True)
                directory=__import__('snowrealm_factory.intake_service',fromlist=['IntakeService']).IntakeService(work).store.directory('market-intelligence-pro')
                for name in ('tasks.json','TODO.md','draft-evidence.json'):
                    shutil.copyfile(directory/name,target/name)
                shutil.copyfile(output,target/'market-intelligence-pro-QA-DRAFT.zip')
                (target/'resume.json').write_text(json.dumps(resumed,indent=2),encoding='utf-8')
                (target/'QA-NOT-RELEASE.md').write_text('Isolated test approval only. Behavioral tests and actual owner approval NOT_RUN. No release authorization.\n',encoding='utf-8')
            output.write_bytes(b'changed')
            with self.assertRaises(ValueError):resume_preview(work,output)

    def test_activate_and_restore_version_bound_resume_record(self):
        from p09_market_preview import activate_draft
        from p09_market_proposal import proposal
        from snowrealm_factory.intake_service import IntakeService
        from snowrealm_factory.product_artifacts import export_draft, prepare_artifacts, verify_artifacts

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = root / 'workspace'
            old_zip = root / 'original-DRAFT.zip'
            new_zip = root / 'candidate-DRAFT.zip'
            job = 'market-intelligence-pro'
            initial = preview(workspace)
            generate(workspace, old_zip, expected_scope=initial['scope_sha256'], confirm=lambda _: True)
            original = resume_preview(workspace, old_zip)
            service = IntakeService(workspace)

            candidate = proposal()
            candidate['version'] = '0.1.7'
            scope_args = {
                'expected_scope': initial['scope_sha256'],
                'expected_revision': service.store.read(job)['revision'],
            }
            proposed = prepare_artifacts(service, job, candidate, **scope_args)
            prepare_artifacts(service, job, candidate, apply=True,
                              expected_sha256=proposed['proposal_sha256'], **scope_args)
            manifest = verify_artifacts(service, job, candidate['version'])['manifest_sha256']
            export_draft(service, job, candidate['version'], new_zip, expected_sha256=manifest)

            tampered = root / 'tampered-DRAFT.zip'
            tampered.write_bytes(new_zip.read_bytes() + b'changed')
            with self.assertRaisesRegex(ValueError, 'candidate archive differs'):
                activate_draft(workspace, old_zip, tampered,
                               version=candidate['version'], expected_manifest=manifest)
            self.assertEqual(resume_preview(workspace, old_zip), original)
            activate_draft(workspace, old_zip, new_zip,
                           version=candidate['version'], expected_manifest=manifest)
            self.assertEqual(resume_preview(workspace, new_zip),
                             {**original, 'version': candidate['version']})
            with self.assertRaises(ValueError):
                resume_preview(workspace, old_zip)
            old_manifest = verify_artifacts(service, job, original['version'])['manifest_sha256']
            activate_draft(workspace, new_zip, old_zip,
                           version=original['version'], expected_manifest=old_manifest)
            self.assertEqual(resume_preview(workspace, old_zip), original)

    def test_entitled_snapshot_restore_of_market_product(self):
        import base64
        from unittest.mock import patch
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
        from snowrealm_factory import licensing
        from snowrealm_factory.intake_service import IntakeService
        from snowrealm_factory.portable import export_snapshot,import_snapshot
        from snowrealm_factory.planning_gate import scope_approved
        from snowrealm_factory.product_artifacts import verify_artifacts
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);work=root/'workspace';out=root/'market-DRAFT.zip'
            initial=preview(work)
            result=generate(work,out,expected_scope=initial['scope_sha256'],confirm=lambda _:True)
            service=IntakeService(work)
            key=Ed25519PrivateKey.generate()
            public=root/'fixture-public.pem'
            public.write_bytes(key.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
            payload={'product':licensing.PRODUCT,'release_series':licensing.RELEASE_SERIES,'edition':'creator','license_id':'market-qa-only'}
            license_file=root/'fixture-license.json'
            license_file.write_text(json.dumps({'payload':payload,'signature':base64.b64encode(key.sign(licensing.canonical(payload))).decode()}),encoding='utf-8')
            snapshot=root/'snapshot.zip'
            verifier=licensing.verify
            # Inject only the ephemeral trust anchor, not an authorization result.
            with patch.object(licensing,'verify',side_effect=lambda path:verifier(path,key_path=public)):
                self.assertEqual(licensing.require('handover',license_file)['edition'],'creator')
                export_snapshot(service,'market-intelligence-pro',snapshot,license_path=license_file,confirm=lambda:True)
                import_snapshot(service,snapshot,'market-restored',license_path=license_file)
            restored=service._read(service.store.directory('market-restored'))
            self.assertFalse(scope_approved(restored))
            self.assertEqual([x['id'] for x in restored['tasks']],[x['id'] for x in service._read(service.store.directory('market-intelligence-pro'))['tasks']])
            self.assertTrue(all(x['status'] in ('TODO','REVIEW') for x in restored['tasks']))
            self.assertEqual(verify_artifacts(service,'market-restored','0.1.6')['manifest_sha256'],result['verification']['manifest_sha256'])
