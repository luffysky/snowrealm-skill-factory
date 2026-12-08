# P07 paired capture and P08 commercial boundary: observed engineering tests

Base main: b3f2e43e4b1b725020c96b6b8c496814bf108530. Source recovered from GitHub Actions artifact 16187477919 (213 archived files), SHA-256 of outer artifact matched prior metadata. Local Git clone DNS failed. All thirteen changed Python blobs below were individually matched against the GitHub-created blobs before main tree update.

## Observed local execution

Commands: from the source workspace, PYTHONPATH=src python -m unittest discover -s tests -p MODULE.py -v.

| Module | Passed |
| --- | ---: |
| test_paired_capture | 7 |
| test_commercial_delivery | 5 |
| test_catalog | 12 |
| test_release | 23 |
| test_delivery | 12 |
| test_edition_kit | 12 |
| test_public_entitlement_matrix | 5 |
| test_core_entry_gates | 5 |
| Total | 81 |

Compileall passed. Full local discovery timed out; three pre-existing catalog fixture tests failed because they used arbitrary text in a .zip filename, and the new validator correctly rejected it. Fixtures replaced with actual deterministic test ZIPs; the corrected five-method module passed. Full CI must be reported from its actual run, not assumed.

Paired capture: actual fixed original Python QA and naive original baseline, five approved cases, two repetitions, two arms (20 calls). Candidate 10/10, baseline 4/10, +60 percentage points. The initial statistical assertion incorrectly expected six baseline passes and was corrected to the observed four; approved inputs and expected output were not changed. Trigger and session identity are adapter-reported. No provider CLI or actual external model trial available; synthetic source competitor was only a validation fixture. No real reviewer identity. P07-T003/T004/T005/T010 stay open.

P08-T005: seller listing draft independently generated from strict declared fields and bound to the candidate; actual buyer ZIP readback excludes listing data and tests. P08-T006: actual buyer/development ZIP readback, deterministic repeated bytes, version/hash mismatch and injected-file rejection, staged publication entitlement recheck, no overwrite. P08-T007: five distinct extracted DEVELOPMENT packages executed with real temporary Ed25519 signature, effective ceiling and all feature permissions checked per package; no production key or private paid asset. P08-T010: actual signed synthetic review integration, missing/changed quality evidence, wrong signature/fingerprint, decline, stale preview, baseline error and repeated publication negative cases; final staged archive verification added. No actual independent reviewer or owner production release. P08-T009 partial: actual ZIP receipt validation and version-policy preview, feedback/revision integration; customer retrieval, update recovery and maintenance acceptance open.

## Changed blob SHA-1 values

- src/snowrealm_factory/paired_capture.py: 78279eb3968d721d293d9105b46f4cd34179a7ee
- tests/test_paired_capture.py: cfd61f3517c7ff584682a893e939e48ba18e98e5
- src/snowrealm_factory/commercial_delivery.py: 02a88d126fee06759b283d787b1ad374a5e25472
- src/snowrealm_factory/delivery.py: a07b1ddef3172465ef76ccb6af184dc1d5eb0d60
- src/snowrealm_factory/release.py: 0705a06293914342abbcfa9aeb75ac686cdf3ff2
- src/snowrealm_factory/catalog.py: 79cf9f2f66e75b3e95e76327b796fd54875b9403
- src/snowrealm_factory/core_cli.py: 2b3913418aeab5540d811799e929ead7f69af474
- tests/test_commercial_delivery.py: d64721622e5985c94d1193c904049f7729b0d536
- tests/test_catalog.py: 8298296ce56d7a8a42bd1c7da16b9d7d50c65e6e
- tests/test_edition_kit.py: 3b8ab92f07245b066306094895647bddfab6a2de
- tests/test_public_entitlement_matrix.py: 6a8fb823bf202711ffa09500b81eca3b5338805f
- packaging/build_host_kit.py: 98b0a38ff02ab24dae7dcc91f2a8367fd281a3a4
- tests/test_core_entry_gates.py: 774d67f6e9d6dfd05454cf42643f8ec031076adc

Four scoped engineering IDs: P08-T005/T006/T007/T010. P07 and P09 counts unchanged. Real professional/independent review, host/model trials, commercial keys, final customer authorization and production approval are not inferred from test fixtures. No new phase, no paid API, no website, no automatic publication.
