import tempfile
import unittest
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'packaging'))
from p09_market_preview import preview

class MarketPreviewTests(unittest.TestCase):
    def test_actual_factory_scope_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=preview(Path(tmp))
            self.assertEqual(result['planning_revision'],1)
            self.assertEqual(len(result['scope_sha256']),64)
            self.assertFalse(result['production_authorized'])
            self.assertFalse(result['release_authorized'])
            self.assertIn('S04-T006',result['checklist'])
