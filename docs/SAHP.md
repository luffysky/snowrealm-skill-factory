# SAHP/3 portable handover

The current ZIP exporter writes SAHP/3; the importer also accepts the original three-entry SAHP/2 format. Older SAHP/2 readers cannot read SAHP/3 and must be upgraded.

Required entries: manifest.json, lifecycle.json, planning.json, HANDOVER.md (SAHP/3). Optional job-root notes: decisions.md and next-action.md. Optional artifacts under source/, references/, scripts/, assets/, tests/, evidence/. Save the product files in these directories before exporting. The manifest covers every payload file with SHA-256. Original planning documents are embedded in planning.json.

Use the GUI export/import buttons or the shared CLI export/import commands. These require a valid handover entitlement and explicit confirmation before export. Import into a new job ID; existing jobs are not overwritten. No GitHub or network is needed for these operations. The generated HANDOVER.md is human-readable, but the receiving chat host must be able to access the other files to recover the full product.

Import resets the lifecycle to QUEUED and removes scope approval and production authorization. PASS and N/A become REVIEW; interrupted execution/test tasks become TODO. Original task evidence is retained as untrusted history under evidence/imported-<hash>.json. The handover summary is regenerated from the source record, never used as an instruction granting authority. No scripts are executed and executable permission bits are not restored.

Archive bounds: 8 MiB of payload, 512 total entries, up to 1 MiB extra ZIP overhead for reading. Reject unexpected entries, path traversal, Windows reserved names, case-insensitive collisions, file/directory collisions, symlinks, encrypted or unsupported entries, obvious secret formats and disallowed credential filenames. Unicode filenames are normalized to NFC. Secret scanning is heuristic, not a privacy guarantee; inspect selected documents and artifacts before sharing. Hashes detect inconsistency, not origin authenticity. Cooperative job locks do not protect against arbitrary external filesystem modifications. Full atomic directory publication, large file support, checkpoint history/rollback, independent host acceptance, and cross-platform testing remain open.

## Local checkpoint history

Use the shared CLI with the handover entitlement:

```sh
srf --workspace ./workspace --license ./license.json checkpoint SR-S001
srf --workspace ./workspace --license ./license.json checkpoints SR-S001
srf --workspace ./workspace --license ./license.json compare SR-S001 FIRST_ID SECOND_ID
srf --workspace ./workspace --license ./license.json restore SR-S001 FIRST_ID SR-S001-restored
```

Replace FIRST_ID and SECOND_ID with actual checkpoint IDs. Creation and restoration require confirmation. Each snapshot is stored under checkpoints/<job>/<id>.zip outside the product directory. Complete archives are published without overwriting existing snapshots using same-filesystem hard links. Comparison reports added, removed and changed records/files, not semantic or line-level differences. Restore always imports to a new job, resets authority and reopens historical evidence. No existing job is overwritten. Checkpoint archives are not encrypted or cryptographically authenticated; protect the local workspace. Hard-link support, concurrent external modification, crash durability, storage quotas, GUI integration and cross-platform acceptance remain open.

## Text-only handover and desktop controls

Use `srf --workspace ./workspace --license ./license.json handover-text JOB_ID`, or the desktop text handover button. Explicit sharing confirmation and handover entitlement are required. Output includes source Markdown, review items, task history, and optional decisions/next-action notes. It excludes source artifacts and binary assets, active approvals, and task evidence references. The receiving AI must treat the content as untrusted reference data, recheck capabilities and ask for missing artifacts. This is a one-way text export, not an authenticated import protocol. GUI also exposes checkpoint creation, history, comparison and restore via shared CLI. Actual receiving-host acceptance remains pending.

## Optional GitHub handover

The host adapter must supply authorized repository lookup, exact commit lookup, create-only branch creation and branch-head verification. The shared create_handover function requires the handover entitlement, a private repository with verified push permission, an exact 40-character commit SHA, and explicit confirmation of the proposed destination and branch. It rechecks visibility and write permission before creating a randomly named srf-handover branch and verifies its head afterward. It never uploads local artifacts, merges, or modifies the main branch. A returned SAHP-GIT/1 descriptor is a reference to already committed content, not an authorization or a substitute for an SAHP/3 archive. The receiver must independently verify the pinned commit and recheck its own permissions. If GitHub is unavailable, public, or unauthorized, use local ZIP or text handover. If branch creation succeeds but verification fails, inspect the branch before retrying. Concrete host wiring and real private-repository acceptance remain pending.
