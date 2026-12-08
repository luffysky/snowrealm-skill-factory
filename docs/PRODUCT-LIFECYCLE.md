# Local product lifecycle

A successful release-package call now attempts to record a local receipt in WORKSPACE/product-catalog.sqlite3. The receipt associates job ID, version, SHA-256 of the generated archive, SHA-256 of the approved release preview and UTC record time. No buyer identity, signing key or absolute archive path is stored. A duplicate identical receipt is idempotent; a conflicting receipt for the same job/version is rejected. The catalog is local history, not a certificate or release gate; it cannot grant production or publication authority. The archive is already generated before catalog recording. If the catalog fails, the result explicitly reports catalog_status=NOT_RECORDED while preserving the archive. Inspect that failure before proceeding; automatic recovery/re-registration is not yet provided. Neither catalog rows nor feedback prove authorship or independent review.

## Commands

Prefix each command with srf --workspace WORKSPACE. Feedback mutation and repair-brief also require --license LICENSE with record entitlement.

- catalog-list [--job JOB]
- feedback-list JOB
- feedback-add JOB VERSION CATEGORY DETAIL
- feedback-transition FEEDBACK_ID TRIAGED --revision 0 --note NOTE
- repair-brief JOB VERSION

Categories: bug, feature, documentation, compatibility, other. Feedback attaches to an existing recorded version. OPEN may transition to TRIAGED or CLOSED; TRIAGED may return to OPEN or close; CLOSED may reopen. Revision checks prevent stale updates. Notes hold the latest transition, not a complete audit history. Avoid entering private or sensitive customer data in shell arguments; keep the local database private.

The repair brief includes triaged feedback for a specified base version. It is an unapproved REPAIR proposal, not permission to edit or release; review requirements and obtain a new approved scope before implementation, retest the new version, and follow the release procedure. No automatic repair, update distribution, GitHub publication or cross-device catalog synchronization. The database sits outside job storage and is not automatically included in SAHP archives.

## Verification

Ten standalone catalog tests executed in a fresh local source subset using PYTHONPATH=src python -m unittest discover -s tests -v (10 passed, 0.064s). Synthetic archive byte fixtures verify SHA-256, persistence, idempotency, conflict, version lists, feedback transitions, revision checking and repair briefs. These tests do not establish valid ZIP contents or independent release review.

Matching tested local and GitHub blobs: catalog.py 67e9e69e592549ed8009e8dad9575113a55ecd44; test_catalog.py d69d2f69f22582c7a025914cb0404ead3755aded. Commits 5f67c38, b7616e1. Release/CLI integration and an additional integration test were committed (129ce70, 6dc0644, 935f3b4), but not run: the current container lacks the complete working tree and GitHub clone fails DNS resolution. No fresh full regression is claimed. P08-T009 remains partial pending integration and maintenance acceptance.


## Archive-bound receipt and update preview increment

Catalog receipt recording now verifies actual SRF-PACKAGE/1 buyer release ZIP, manifest/file hashes, archive hash and exact version, not arbitrary bytes with a matching hash. It still represents local history only, not independent proof of approval. New update-preview JOB CURRENT TARGET checks two recorded stable versions and requires an increasing version, reports SAME_MAJOR_UPDATE_INCLUDED or MAJOR_UPGRADE_REVIEW, preserves prior receipts and requires a backup; entitlement NOT_VERIFIED and automatic_install false. Existing feedback revision and repair brief remain. Actual customer retrieval/authorization, update recovery and maintenance acceptance are not yet verified; P08-T009 stays open. See [evidence](evidence/P07-P08-commercial-boundary.md).


## Commercial materials and draft publication history

The local receipt is a necessary input to the optional private draft plan, not sufficient approval. Recompute signed review, current quality and rights, and compare the actual archive against the current buyer inventory before preparing a GitHub draft. No automatic marketplace publication, update retrieval or new customer authorization. P08-T009 still requires update retrieval/recovery and maintenance engineering acceptance. See DELIVERY.md and [commercial workflow evidence](evidence/P08-commercial-workflow.md).
