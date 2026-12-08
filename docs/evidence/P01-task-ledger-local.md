# P01 task ledger local evidence

Command: `python -m unittest discover -s tests -v` in local commercial working tree.
Result: 56 tests, 0 failures/errors, 8.268 seconds. Ten new task-ledger tests; previous 46 regression tests passed.
Source commits: 6d0f726, 4c76b87; test commits: 9ed91ca, 4a51865.
Verified: stable IDs, dependency cycles/missing dependencies, evidence required for PASS, N/A handling, atomic JSON replacement, evidence hash/version invalidation, dependent task reopening, path containment, Markdown rendering.
Limitations: evidence hashes establish integrity, not truth. Caller must supply current source version; GUI/CLI integration, concurrency locks and independent acceptance remain pending. Local tree not fully synchronized to public repository. No remote CI run claimed.
