# Reference change preview integration

Local Linux execution: PYTHONPATH=src xvfb-run -a python -m unittest discover -s tests -v
Result: 206 tests, 8.064 seconds, OK. Three new tests cover preview digest rejecting changed files without revoking prior approval, applying the exact previewed files, and the GUI controller/CLI integration rejecting stale previews. The full run also re-exercised the previous seven change-impact tests.

Commits: 0bb5c15 intake preview digest; 24e7707 CLI option; c4c0091 GUI preview and confirmation; 86e184a and d40bb5a regression tests.

Limitations: GUI button/dialog interaction is not independently exercised by the new controller test. The preview digest is optional for direct CLI callers, mandatory in the GUI update path. All requirements are conservatively reopened; no semantic equivalence claim. No remote CI, actual cross-agent, or cross-OS acceptance claimed. P06-T001 and P02-T009 remain partial.
