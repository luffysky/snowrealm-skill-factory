# P00 bootstrap evidence

Execution: local commercial working tree, Linux, Python 3.13.5.
Command: python -m unittest discover -s tests -v
Result: 37 tests, 0 failures, 0 errors (6.236s).
10 bootstrap cases, 8 routing cases, 19 existing prototype cases.
Manual probe: OS Linux; Python, subprocess, shell, workspace read/write VERIFIED; Git executable REPORTED; host/network/MCP/GitHub/UI UNKNOWN.

Relevant source commits: c39a479, 7f1a264; tests 810a512.
This is local execution evidence, not a GitHub Actions run or Windows/macOS/host AI integration test. Existing local prototype files are not all synchronized to the public repository.
P00-T005: local scoped probes implemented and exercised.
P00-T008: preferences.json and runtime.json separately persisted; stale capabilities discarded on reinitialization.
P00-T009: language/interface/interaction/cost/GitHub opt-in preferences validated, saved, and runtime refreshed. Actual enforcement and host verification remain separate tasks.
