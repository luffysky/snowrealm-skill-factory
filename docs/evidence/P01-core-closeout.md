# P01 core closeout — 2026-12-08

Base main: 7106bd77b4b2333e1d189a3552b0093d93b871d7. Verified program commit: fe1f6903c922dfb586f9980066a084e6afb4a160.

## Actual test evidence

- [Core CI 48018131800](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48018131800), job 147312144070: SUCCESS. 478 Python tests in 10.124s, OK; 14 Chromium groups PASS; public tree gate PASS (167 files, zero findings); compileall PASS; Ruff 0.11.13 selected fatal diagnostics PASS. HTTPS fixture, local MCP SDK and GitHub metadata read VERIFIED; public handover denied as expected.
- [Lock generation and install 48016720115](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48016720115): SUCCESS.
- [Clean installed-runtime matrix 48017374785](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48017374785): six jobs SUCCESS, both CLI aliases and pip check passed.

| Environment | Python | Job |
|---|---|---:|
| Linux | 3.10.22 | 147309622656 |
| Linux | 3.11.18 | 147309622568 |
| Linux | 3.12.16 | 147309622255 |
| Linux | 3.13.18 | 147309622679 |
| Windows | 3.12.10 | 147309622628 |
| macOS | 3.12.10 | 147309622640 |

## Accepted tasks

- P01-T002: runtime wheel hash lock (380 wheel hashes), build backend lock, conditional Python compatibility, fresh venv installs and both CLI entrypoints. Host file kit includes locks. Native bundler dependencies and other interpreter/architecture combinations remain later work.
- P01-T007: versioned job.progress, shared CLI/GUI/protocol stored-ledger progress, redacted JSON errors and audit metadata, audit failure warning without falsely reporting mutation failure. Old logs are not rewritten.
- P01-T011/T013: public lifecycle controls route production through the gated service; direct research entitlement enforced; consent-based operations recheck entitlement. 32 currently implemented paid service entrypoints exercised with seven negative license scenarios (224 subcases), five edition levels against 17 feature IDs, positive signed lifecycle and consent-time rechecks. Test signatures use temporary keys. Local source is not DRM; future endpoints require new checks.
- P01-T014: clean dependency installation, Linux regression, scoped static diagnostics, browser and actual local protocol probes in CI. Not comprehensive security or platform acceptance.

Earlier main run 48016386415 had an unavailable GitHub metadata response. The new CI read-only authentication corrected the observed issue; actual successful runs 48017374675, 48017661536 and 48018131800 supersede it.

11 additional Python tests relative to 467. P01 14/14, project 44/115 (38.26%) after acceptance. External AI integration, native binaries, real Owner devices/accounts, final security, independent review and commercial approval remain original later tasks. No additional website or payment system.
