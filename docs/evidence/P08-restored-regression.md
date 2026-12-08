# Restored repository regression

Source: user-provided official GitHub ZIP of commit 1bc31c43e72d18732c82959396b351e1aeecadef.
ZIP SHA-256: dbc19972245a3329722a531921a48211c023dcdf339d44dbcc8554c6170f15f5.
CRC verified; 111 files, 393423 expanded bytes, including 36 source Python files and 36 Python test files (including browser_smoke.py). Extracted into a fresh workspace. Remote recursive tree at the pinned commit and local file inventory have equal counts and matching FNV-1a-64 fingerprints of sorted path/Git blob SHA-1 records (eeecf98b374a723a). This is an inventory cross-check, not a signature.

Linux Python 3.13.5; installed cryptography and jsonschema. First unittest run: 323 tests, one GUI error (could not connect to display :0). Re-run with xvfb:
```
xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v
```
323 tests passed, 9.057 s, no skips. test_catalog_receipt_and_cli and test_window passed.
Browser harness: python tests/browser_smoke.py, 12 grouped checks passed.
The count reflects the actual recovered GitHub snapshot, not previous local working trees. No comparison of missing historical local-only tests is claimed. Native OS binaries, actual independent review, real mobile hosts and final commercial acceptance remain unverified. P08 lifecycle release/CLI integration regression is no longer blocked by missing source files. No new master checklist checkbox is claimed.
