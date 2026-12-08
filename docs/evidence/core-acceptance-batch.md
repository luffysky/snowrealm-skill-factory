# Core acceptance batch — language, contracts and command integration

Tested on the recovered GitHub snapshot (baseline 1bc31c43e72d18732c82959396b351e1aeecadef) plus this batch. Linux Python 3.13.5:
- xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v: 333 tests passed in 13.837 seconds.
- python tests/browser_smoke.py: 12 grouped browser checks passed, using Chromium DOM harness, not actual file:// or mobile-device acceptance.
- New tests: 10 total compared with the recovered 323-test snapshot.

Scope: first-language options expose 15 native language names and an RTL hint; full translations are NOT complete. The host launch adapter returns the selector before probes until the caller supplies a confirmed language. CLI language-options shows the selector; setup requires explicit confirmation and stores independent interface/conversation/research/product/documentation language preferences and target market. env and doctor refresh capabilities without silently saving a default language; config reads preferences. Paid API and GitHub opt-in are preferences only, not tool permission or permission to spend. Existing setup profiles can be migrated via setup. Onboarding now requires production approval for both discovery and specified ideas.

Completed core checklist items and scoped evidence:
- P00-T008: separate confirmed preferences and runtime profiles (test_bootstrap, test_language_entry).
- P00-T009: independent language/market, cost and GitHub preference switches and fresh capability checks (test_language_entry.test_cli_setup and test_explicit_opt_in_and_reprobe).
- P01-T003: task, product, lifecycle state, capabilities and evidence JSON schemas; product language codes share the locale catalog (test_contracts, test_tasks).
- P01-T005: lifecycle including start, pause, resume, block, review, revise and cancel; public submit-review command and signed transition tests (test_job_state, test_job_store, test_production_gate, test_signed_protocol, test_core_cli).
- P03-T002: setup/doctor/env/config/init/list/status/next commands verified via test_language_entry, test_core_cli, test_navigation and test_bootstrap.
- P05-T003: structured dated source records, market/research-language settings and job-local history (test_opportunity.test_metric_categories_and_dates, test_research_store).
- P05-T004: explicit metric categories, no conversion of proxy metrics to sales (test_opportunity.test_bad_metric and test_metric_categories_and_dates; docs/OPPORTUNITY-LAB.md).
- P05-T007: equal-weight assessment with null overall score for missing factors and required evidence references (test_opportunity.test_unknown, test_complete, test_source_required).

These are engineering-level gates, not end-to-end commercial acceptance. P00-T007 remains open because actual first-use interaction across interfaces and complete localization are unverified. P04/P09 actual hosts, true market research, real independent product review, native binaries, issuer trust anchor, full i18n, release and commercial listing remain open. Signed test fixtures use temporary keys; no production key or entitlement is included.

Verified changed blobs: locales.py fc7dbe8ccf302107a45b0097b9049eb5ef7c6fbe; bootstrap.py 5d101d2dca49de21a135fd07017e4b39094e5afc; host_setup.py 85cf7797bebf841315e7ffcbf72084310d238665; host_adapter.py 6926827cc410f7d7e3d286f10f6b3a56e66f93cb; core_cli.py 4ea286a38487a2f41ed19316864610289e15df76; contracts.py 74041096a7231e7e65e5463fd1e3d44e9f5893a7; protocol.py 771846fcceaf46325b44f39771f3798a6a956956; gui.py 166e3498d3a8442c8b2cdb52f9a254331e01a24d; test_language_entry.py 48853a198f5a35ceb057abb596466587bc3ab0fc; test_opportunity.py aa83fe54dbea487c73c797f7956995c145555927; test_contracts.py 5c21c919c029d1993146b1f426b4c268f0ad7c28; test_signed_protocol.py 048d535f5cbba202c8adee6737f4df2da5aae125; test_core_cli.py 5f8fb11fc6169b998656857f4a11262e084906cb; SKILL.md 14685e90c02cbf9cfd1b1a8bf1775425e3f9a781.
