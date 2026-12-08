import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "owner_inventory", Path(__file__).resolve().parents[1] / "tools" / "owner_acceptance_inventory.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class OwnerInventoryTests(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            result = module.inventory(Path(directory))
            self.assertFalse(result["acceptance_granted"])
            self.assertEqual(len(result["records"]), 9)
            self.assertTrue(all(r["status"] == "NOT_RUN" for r in result["records"]))

    def test_claim_is_not_acceptance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "P09-T002.json").write_text('{"status":"PASS"}', encoding="utf-8")
            result = module.inventory(root)
            self.assertEqual(result["records"][0]["status"], "UNVERIFIED")
            self.assertFalse(result["acceptance_granted"])

    def test_oversized(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "P09-T002.json").write_bytes(b"x" * 1048577)
            self.assertEqual(module.inventory(root)["records"][0]["status"], "REJECTED")
