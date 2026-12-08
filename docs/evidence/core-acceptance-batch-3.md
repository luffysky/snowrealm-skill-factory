# Core acceptance batch 3 — safe handover and compact host kits

Tested source snapshot: 94334155b957aa24dfb8e5551988c9c8a97f1b32 (119 tracked files). Local file inventory and Git blob digest summary matched the remote tree (FNV-1a-64 fingerprint 8ea250059c5a70f8). Documentation and checklist updates follow this test snapshot.

Actual verification in Linux Python 3.13.5:
- `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`: 347 tests passed in 13.138 s (14 more than the previous 333-test batch).
- `python tests/browser_smoke.py`: 12 grouped checks passed, using the Chromium harness, not actual mobile hardware.
- Offline wheel build using existing dependencies (`python -m pip wheel --no-deps --no-build-isolation --no-index .`), temporary target installation and successful execution of both installed entry points (`srf init` and `snowrealm-skill-fac next`), against a fresh temporary workspace. This is not a native executable or dependency-lock acceptance.
- Host kit tests generate both manual file and text variants for 15 target labels (30 combinations), verify archive CRC and the shared entry, and confirm that host reports do not grant verified capabilities. Actual native host installation and activation are NOT_RUN.

Scoped engineering acceptance:
- P02-T006: bounded snapshot member reads, archive size/count, path, symlink, duplicate entry and duplicate JSON checks; test_portable, test_portable_artifacts and test_handover_acceptance.
- P02-T008: no automatic script execution; import removes approval, requires a fresh approval and entitlement before start; test_portable_artifacts and test_handover_acceptance. Actual cross-agent acceptance remains P02-T011.
- P03-T001: built and installed CLI wheel, both registered commands executed successfully. Dependency lock and independent native binaries remain separate open work.
- P04-T001: shared entry specification, capability contract and manual host routing across all target labels; test_host_kit, test_host_setup and test_language_entry. Actual platform-specific installation is still open.
- P06-T002: deterministic S00-S09 checklist compiler, requirement-linked build/test tasks and dependencies; test_product_blueprint.test_phases, test_stable_ids and test_report. The report is a derived planning view, not execution evidence.
- P06-T003: proposal acceptance requires an expected output and test input for every required feature before generation; test_product_blueprint.test_missing_feature, test_phases and test_report. Dynamic test execution and real product acceptance remain open.

Usage efficiency: compact SKILL.md 5069 UTF-8 bytes, previous entry 8626 bytes, reduction 41.24% in file size, not a measured token or cost reduction. ECO default, bounded initial resource selection, explicit consent before extra spending, and unknown telemetry when unavailable. These are host-guidance policies, not a universal enforcement mechanism. See docs/TOKEN-EFFICIENCY.md. No paid API calls or marketplace publication performed. Entitlement and host probe tests include synthetic fixtures and mocked permissions. All actual host, commercial acceptance and issuer key gates remain open.
