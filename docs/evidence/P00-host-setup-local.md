# P00 host setup local evidence

Command: python -m unittest discover -s tests -v
Result: 46 tests, 0 failures/errors, 6.221 seconds, local Linux commercial working tree.
New cases: 9 (no tools, untrusted claim, local, archive-only, no CLI, GitHub opt-in, probe outcomes, native forms, invalid input).
Source: 7b7685d; tests: c3b7ea8; first-run guide: 7784e94.
The new tests exercise pure routing and simulated callbacks. They do not verify actual external host tools, download delivery, or a real no-Python chat session. No GitHub Actions execution is claimed. The public repository does not yet contain the entire local working tree.
T007: first-run planning function and native beginner guide implemented and locally tested.
T006 remains open: actual authorized host probes and adapter integration.
T010 remains open: actual low-capability host acceptance.
