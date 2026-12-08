# Local product lifecycle

The lifecycle catalog is a local owner-side index, archive cache, feedback ledger and update-export helper. It is not a customer identity system, customer entitlement service, authenticity certificate, remote store, or release-approval substitute.

## Release receipts and managed archive storage

A successful `release-package` call records the job, version, archive SHA-256, approved review-preview SHA-256 and UTC timestamp in `WORKSPACE/product-catalog.sqlite3`. It also keeps a byte-identical, verified buyer ZIP at `WORKSPACE/product-releases/JOB/VERSION-SHA256.zip`. The database stores only a canonical relative archive path, byte count and digest; it never stores a signing key, buyer identity or absolute archive path. The catalog and archive folders use owner-only permissions where the operating system supports them (best-effort `0700` directory / `0600` file and database permissions).

The catalog database migrates its earlier schema in place. Legacy receipts are not silently treated as having a retained ZIP: `catalog-list` reports `archive_available=false` until a matching archive is recovered. Existing feedback rows are migrated into a single current-state history event with an explicit note that earlier transitions cannot be reconstructed. No historical evidence is fabricated.

A duplicate identical receipt is idempotent; a conflicting receipt for the same job/version is rejected. Each managed archive is re-read, hash-checked and validated as an SRF-PACKAGE/1 buyer archive before use. Missing or corrupt bytes block export. A corrupt stored file must be manually quarantined or removed before a known-good matching source can be recovered; the system never overwrites it silently.

## Commands

Prefix each command with `srf --workspace WORKSPACE`. Package/record mutations also require `--license LICENSE` where indicated by the existing entitlement gates.

- `catalog-list [--job JOB]` lists receipts and verified archive availability.
- `catalog-recover JOB VERSION SOURCE.zip --sha256 SHA256` rehydrates a missing managed archive only when a prior receipt exists with the exact same digest and package version. Requires package entitlement and explicit `RECOVER` confirmation. It cannot create a new receipt or grant release authority.
- `catalog-export JOB VERSION OUTPUT.zip --sha256 SHA256` exports a byte-identical owner-local copy of an existing catalogued buyer archive. Requires package entitlement, exact digest, explicit `EXPORT` confirmation, a new destination and readback. It is not customer download authorization.
- `update-preview JOB CURRENT TARGET` compares two recorded stable versions, requires the target to be newer, and reports same-major or major-upgrade review policy, retained backup availability and update archive availability.
- `update-export JOB CURRENT TARGET UPDATE.zip BACKUP.zip --sha256 TARGET_SHA256` requires both retained archives, exact target digest, package entitlement and explicit `UPDATE` confirmation. It writes the current version backup first, then the target ZIP, using exclusive atomic file creation and byte readback. Existing files are never overwritten. A major upgrade is visibly labelled `MAJOR_UPGRADE_REVIEW` and still requires explicit owner confirmation.
- `feedback-list JOB`, `feedback-add JOB VERSION CATEGORY DETAIL`, `feedback-transition ID STATUS --revision N --note NOTE`, and `feedback-history ID` manage version-bound feedback. Every transition is revision-checked and written to an append-only event table. The event table rejects update/delete operations. Feedback and transition text reject known private markers and credential patterns.
- `repair-brief JOB VERSION` produces a proposal from TRIAGED feedback and its recorded transition history. It is not permission to modify the product; approve a new scope, implement, retest and release a new version through the normal gates.

Categories: `bug`, `feature`, `documentation`, `compatibility`, `other`. Feedback attaches only to an existing catalogued version. Do not place customer names, contact details, private customer data or credentials in feedback text. The catalog is local and is not synchronized to a marketplace or other devices.

## Update and recovery boundaries

`catalog-recover` repairs the local retained copy for an already-existing receipt. `catalog-export` and `update-export` produce ZIP files for an owner to inspect and distribute through an eligible marketplace or another separately approved channel. The update helper does not authenticate a buyer, check customer entitlement, distribute to customer accounts, install or execute a Skill, change an installed product, or automatically roll back a customer environment. Its output explicitly reports `customer_entitlement=NOT_VERIFIED`, `customer_access=NOT_IMPLEMENTED`, and `installation=NOT_PERFORMED` where applicable. Customer licensing, real buyer update delivery, production signing-key custody and real update/rollback acceptance remain P09-T006/T008/T011.

The current-version ZIP is exported as a backup before the target ZIP. If target export fails, the backup remains and the user can inspect/retry without losing the original package. To recover a corrupted external export, re-export from the verified managed copy to a new destination. To recover a missing managed copy, use `catalog-recover` with an exact known-good source ZIP. No command overwrites an existing destination.

The catalog database and managed archive directory are outside job storage and are deliberately not automatically included in SAHP handover archives. Back them up using an owner-controlled, access-restricted workspace backup. Do not share the database or feedback store publicly.

## Verification

- `test_catalog.py`: 18 tests, including managed archive persistence, legacy schema migration, missing-copy recovery, hash/version binding, owner export, update backup-before-target, no automatic installation, feedback event history, append-only enforcement, and private-text rejection.
- `test_catalog_interfaces.py`: 7 tests covering CLI operations, GUI workbench forms, AI Native operation routing, shared state/profile, explicit consent, destination race/no-overwrite, and entitlement recheck after confirmation.
- `test_public_entitlement_matrix.py`: five test methods, 60 protected entry points; the three new package operations are denied for absent, community, expired, wrong-series, wrong-product, tampered and distribution-ceiling licenses.
- Existing release, delivery, commercial workflow, portable handover, checkpoint, CLI, GUI and browser regressions remain required.

The local full locked-dependency install could not be repeated in this network-isolated container because the clean venv could not reach PyPI to install the hash-pinned `attrs` dependency; a separate local system-site-packages install also lacked setuptools. This is NOT_RUN locally, not a pass. The GitHub locked-runtime matrix is the authority for clean dependency installation on Ubuntu/Python 3.10–3.13, Windows and macOS. See the commit-specific P08 lifecycle evidence for actual run IDs and outcomes.
