# P07 local quality regression

Linux local commercial working tree: `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`, 297 tests passed in 8.983 seconds. Fourteen new quality tests cover static success/failure, failure exit status, manual review, dependencies, consent, changed evidence, stale revisions, pause, reopening, version change, symlink rejection, legacy approval and CLI. Entitlement and approval callbacks are simulated in the fixtures; no independent reviewer, real customer product, dynamic script execution or remote CI run is claimed.

Local and GitHub blob IDs matched: quality.py 23e495bb718ad7bdb074d767137d8eea5b05466c, planning_gate.py 44ab8b9bd5d800005f97de8e0cc1dfe07b0fbd55, core_cli.py 0d794b514a8cdb591613f88a057d20e9e5334a60, test_quality.py 9395fd0c03fec5e226c7a6ed9fe20eb52b04d21c. Commits 5b979e2, 83df451, f33cd8a, 0b701a6, edfcda3.

P07-T001/T002/T009/T010 and P01-T008 integration progressed. Full independent acceptance, dynamic testing, security/rights checks and reconciliation on read remain open. Scope v2 requires reapproval and new version for existing v1 artifact manifests. No master checklist completion change.
