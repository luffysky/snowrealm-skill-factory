import tempfile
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
            self.assertIn('S04-T006',r['checklist'])

    def test_persisted_product_ledger_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); work=root/'workspace'; output=root/'market-DRAFT.zip'
            p=preview(work)
            r=generate(work,output,expected_scope=p['scope_sha256'],confirm=lambda _:True)
            resumed=resume_preview(work,output)
            self.assertEqual(resumed['scope_sha256'],p['scope_sha256'])
            self.assertEqual(resumed['version'],'0.1.0')
            self.assertEqual(len(resumed['pending_tasks']),6)
            self.assertEqual(resumed['handover'],'BLOCKED_PAID_ENTITLEMENT')
            self.assertFalse(resumed['production_authorized'])
            self.assertEqual(r['evidence']['behavioral_tests'],'NOT_RUN')
            output.write_bytes(b'changed')
            with self.assertRaises(ValueError):resume_preview(work,output)
