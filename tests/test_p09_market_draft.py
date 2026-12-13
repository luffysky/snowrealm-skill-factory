import tempfile
import unittest
import sys
import json
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'packaging'))
from p09_market_preview import preview,generate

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
