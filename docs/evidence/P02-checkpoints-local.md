# P02 checkpoint local regression

Command: `PYTHONPATH=src xvfb-run -a python -m unittest discover -s tests -v`
Result: 182 tests, all passed; 8.125 seconds. Nine additional checkpoint tests. Local commercial working tree, Linux; not remote CI. Handover entitlement is mocked in the new tests. Source commits: 49d49e0, c48fceb; tests c7b74e7.

Covered: creation and history, added/removed/changed files, recovery to new job, overwrite refusal, confirmation, invalid identifiers, corruption, job mismatch, CLI workflow. P02-T002 completed at local core level. P02-T009 remains partial: no in-place rollback, semantic merge, crash recovery or cross-platform acceptance. GUI checkpoint controls and real cross-agent recovery remain pending.
