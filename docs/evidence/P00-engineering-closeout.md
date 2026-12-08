# P00 language-first and low-capability engineering closeout

Parent 5a276ece868847f92598ff88114e190221dcb4ed. Tested code baseline: 9644a76da99cbe1d1fab609832e7a13f32f860bf (139 archive files, FNV-1a inventory cb95c0a43f7ae3bb); intervening commit changed TODO.md and HANDOVER.md only.

Linux Python 3.13.5:
- `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -p test_bootstrap_completion.py -v`: 5 tests passed, 1.964s.
- `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`: 420 tests passed, 17.732s.
- `python tests/browser_smoke.py`: 13 PASS groups, including actual Chromium DOM language confirmation and download, plus emulated mobile viewport.

P00-T007: native-name first-language selector, explicit confirmation, existing CLI setup, real Tk GUI confirmation test, optional HTML session-only language gate and independent product language. The GUI and HTML are not fully translated; HTML draft language still supports three values. Full i18n remains required. P00-T010: 30 low-capability route cases across 15 host labels and both DISCOVER/CREATE, with installation not required, text fallback, unverified research/tests and no production authority; these are simulated capability inputs, not actual 15 host executions. Actual Owner accounts, devices and novice end-to-end acceptance remain in P09 under the agreed split.

P00-T006 progressed: validation before callbacks, explicit GitHub opt-in before its capability probe and no inferred permission. External host adapters still need actual operation checks; this task remains open. Callback success tests and GUI entitlement use fixtures. No paid API, real external host integration, independent acceptance or formal release is claimed. The code changes were tested locally and checked against the remote Git blob SHAs before submission. No source files from customer workspaces included.
