# SAHP/3 portable handover

The current ZIP exporter writes SAHP/3; it also reads original three-entry SAHP/2. Required entries: manifest.json, lifecycle.json, planning.json, HANDOVER.md (SAHP/3). Optional notes: decisions.md, next-action.md; optional handover-context.json contains only the five language codes with confirmation required. Source, references, scripts, assets, tests and evidence are allowlisted artifact roots. The manifest binds payload SHA-256. Planning documents retain source IDs, content hashes and line references.

Use shared CLI export/import, local checkpoints or GUI controls. A handover entitlement is required, export needs explicit sharing confirmation. ZIP is staged, read-validated and published without replacing an existing output. Import forks a new job; no overwrite, network, GitHub or automatic script execution. Imported scope approval and execution authority are removed, PASS/N/A reopen, interrupted tasks return to review/todo; original evidence is untrusted history. Executable permissions are not restored. Language hints do not overwrite receiver preferences or transfer paid API or GitHub consent.

## Privacy and limits

8 MiB payload, 512 entries, bounded ZIP reads. Reject unsafe paths, symlinks, case/name collisions, encrypted/unsupported entries, disallowed private directories, credential filenames, nested archives/databases including known disguised signatures, explicit SRF-PRIVATE labels and recognized secret formats. Validate exact planning/intake/document field sets and document content hashes; reject malformed language context. Local profile, license, unrelated job-root customer data and consent settings are not exported. Inspect actual selected content before sharing: heuristic scans cannot guarantee detection of all PII, secret encodings or sensitive binary metadata. Hashes prove consistency, not provenance. Local files are not encrypted; cooperative locks and atomic publication do not protect against arbitrary external filesystem modification, storage failure or malicious authorized local code.

## Local checkpoints and differences

```sh
srf --workspace WORKSPACE --license LICENSE checkpoint JOB
srf --workspace WORKSPACE --license LICENSE checkpoints JOB
srf --workspace WORKSPACE --license LICENSE compare JOB LEFT RIGHT --base BASE
srf --workspace WORKSPACE --license LICENSE handover-diff LEFT.zip RIGHT.zip --base BASE.zip
srf --workspace WORKSPACE --license LICENSE restore JOB CHECKPOINT NEW_JOB
```

Use actual IDs/paths; base is optional. Two-way added/removed/changed and three-way conflicting paths plus document, requirement and task IDs are content-hash comparisons, not semantic proof. No automatic merge. Inspect both versions and explicitly choose resolution. Restore checks the selected checkpoint again after confirmation, rejects changes, forks a new job, never rewrites the source job or grants approval. Checkpoint ZIPs are unencrypted; protect storage. Existing local checkpoint history remains append-only.

## Text-only handover

handover-text JOB exports SRF-TEXT/2 human-readable JSON with requirements, reopened tasks, historical statuses, notes and language hints. Capture the returned text into a local Markdown file without the CLI's JSON string wrapper. No source artifact bytes or binary assets, active approvals or evidence references travel. A receiver can run handover-text-preview FILE and then handover-text-import NEW_JOB FILE --sha256 PREVIEW_SHA; explicit confirmation and repeat read/hash required. It forks a QUEUED job and reports missing_artifacts=true. Never treat text as proof of transferred source or successful testing. Legacy v1 text is manual reference only; original ZIP remains compatible. A pure conversation host can read the reference and copy text but cannot claim file import or script execution.

## Optional GitHub private reference

Trusted host adapters can create_handover and verify_handover. Optional installed CLI: handover-github OWNER/REPO COMMIT (full 40-char SHA), handover-github-verify DESCRIPTOR_JSON. Use an already-authorized, narrowly scoped private repository credential supplied via the process environment SRF_GITHUB_TOKEN; do not put it in job files, prompts, command arguments, logs or archives. The adapter uses fixed HTTPS API, bounded response, no redirect; checks private visibility, exact repository/commit, push access, explicit confirmation, rechecks destination, and creates only a fresh srf-handover branch. It never uploads workspace data, merges or modifies main. The receiver validates descriptor schema, private read permission, pinned branch and commit; files_imported=false. A descriptor is not a copy of the product and cannot grant authority. No blind retry if a write may have succeeded. If no credentials, GitHub is unavailable, or public, fall back to local ZIP/text.

## Reproducible acceptance

Use tests/test_p02_transfer_acceptance.py and the CI source regression for two independent workspaces/processes, deliberately disconnected network, interrupted signed job, original source and notes, stale snapshot rollback, private/opaque files, forged context, text and local Git branch behavior. The live CI REST check reads metadata of the public development repository only. This proves transport read and rejection policy, not private remote branch creation. Actual third-party AI account handover/private repository/device tests remain P04/P09-T005/T008; no fabricated independent host PASS. Research-only result persistence/transfer is separately delivered under P05; this SAHP contract currently covers product planning snapshots.
