# P07 approved-case benchmark and readiness score

Parent: 04d01a03b5b5a793bc80e3c66489de4f441b3e4d. Actual local Linux Python 3.13.5 commands:

- `PYTHONPATH=src:tests python -m unittest discover -s tests -p test_quality_score.py -v`: 11 tests, OK.
- `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`: 406 tests, OK (14.827 seconds).
- `python tests/browser_smoke.py`: 12 PASS groups, emulated viewport, not actual mobile hardware.

The new score evaluator fixes the cases to the approved blueprint, binds the plan to manifest and suite, checks repetitions and supported baseline kinds, recalculates observed output matches, rechecks evidence hashes, and reports failed/missing cases. Tests cover exact matches, incomplete runs, candidate and functional failure, altered configuration, repetition limits, CLI, missing entitlement, evidence mutation and new-version invalidation. Test observations are synthetic and allowed paths use mocked entitlements. No actual model or competitor execution occurred. Score policy (equal weighting, all candidate cases must match, no regression, no stale tasks or security findings) is a conservative engineering default, not an industry standard or owner-approved final commercial policy. It is a separate readiness assessment and is not yet a mandatory formal release gate. No additional master tasks are marked complete; P07-T004/T005/T009/T011 are partial. No real license or release generated.
