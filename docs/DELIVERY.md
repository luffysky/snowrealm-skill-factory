# Product delivery and release readiness

Use the shared CLI with --workspace WORKSPACE and the appropriate --license LICENSE:
- delivery-preview JOB VERSION
- delivery-package JOB VERSION Product-BUYER-DRAFT.zip --kind buyer --sha256 PREVIEW_SHA
- delivery-package JOB VERSION Product-DEVELOPMENT.zip --kind development --sha256 PREVIEW_SHA

The preview checks current scope, product manifest, static inspection, required delivery documents (SKILL.md, README.md, LICENSE.md, CHANGELOG.md), buyer requirement coverage, S00–S08 phase coverage, and version-bound task evidence. S09 post-release maintenance is not required for first release. All pre-release tasks currently must PASS; a future applicability policy must handle justified N/A separately. Independent review is always NOT_VERIFIED in this implementation; there is no formal release command or publish operation. A clean local checklist cannot grant release.

Package creation requires the package entitlement, matching preview digest and genuine confirmation. Rechecks the snapshot after confirmation; writes a deterministic uncompressed ZIP without overwriting. Buyer draft excludes tests/ and internal planning/requirement metadata from its manifest. Development ZIP includes the selected product version, test files, planning with approval removed, TODO.md, original manifest and delivery review. Evidence files and full job history require separate SAHP export. Neither archive is authorized for sale. The package manifest lists payload hashes, not a signature. Structural separation does not guarantee that product source content itself contains no private material. User review is required, and the existing heuristic secret scan can miss sensitive information. Limit: 4 MiB combined payload, subject to the underlying text artifact limits. Draft packaging may proceed despite release blockers; draft labels are mandatory. No binary assets, store upload, independent reviewer verification or formal release approval are implemented here.

## Verification
Local Linux: PYTHONPATH=src python -m unittest discover -s tests -p test_delivery.py -v (12 passed); xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v (319 passed, 9.184 seconds). Synthetic product and mocked entitlements; not actual commercial product acceptance or remote CI. Matching local/remote blobs: delivery.py 3f685cfdf726ebaec05469b0a9a44ed01f7c9559; core_cli.py 7dbcc8241e8c31670203803821c2e762151cec07; test_delivery.py b66f0cc28c9cdff51abe111bcea00e9ec602c056. Commits e167783, 2036119, 4b87cd8.
