# Quality Laboratory V1

## Scope and evidence separation
Scope digest v2 includes intake, reviewed requirements, and task IDs, titles, acceptance conditions and dependencies, but excludes execution status, reason and evidence. Existing v1 approvals and v1 product manifests are not automatically migrated; explicitly review and approve the scope again, then materialize a new product version. The revision guard still applies. Recording an outcome increments the planning revision and advances the approval revision only when the confirmed specification is unchanged.

## Static inspection
Run `srf --workspace WORKSPACE quality-check JOB VERSION`. It checks artifact inventory and hashes, current approved scope, basic metadata and declared requirement coverage, Python AST syntax and JSON syntax. Returns a JSON report and nonzero exit code when static checks fail. Product scripts are never executed. Functional tests and independent review remain NOT_RUN; a static PASS is not a product acceptance or a release authorization. The checks are intentionally limited: no full Skill schema, import resolution, dependency/rights verification or security analysis.

## Record an observed task outcome
Run `srf --workspace WORKSPACE --license LICENSE task-record JOB TASK VERSION --revision PLANNING_REV --scope SCOPE_SHA --manifest MANIFEST_SHA --status PASS --reason "Reviewed actual output" --evidence evidence/result.txt`.
Requires record entitlement, RUNNING job, current approved scope, current planning revision, exact product manifest and genuine confirmation. The evidence file must already exist within the job evidence directory, with no symlinks, and be nonempty and at most 1 MiB. The file digest plus version@manifest hash identify the evidence. The engine checks dependency completion and rechecks the outcome and state after confirmation. FAILED, REVIEW and BLOCKED are also accepted, without evidence path. This API does not authorize changing applicability to N/A.

On a successful record operation, prior PASS entries with mismatched/missing/changed evidence or product version are reopened, together with dependent passes. No automatic background scanning occurs; merely viewing the task list can still show older states until a record/reconciliation operation. A manual PASS records a user-confirmed result, not independent verification. The ledger stores reason and evidence references, not verified reviewer identity. Do not use a static report to pass unrelated functional tests.

No automatic script execution, A/B benchmark, independent reviewer or release authorization is provided by this module. Dynamic tests should use a separately authorized, isolated host with known capabilities and actual recorded outputs. The current task-record path requires an existing artifact version, so pre-artifact workflow evidence needs a separate recording path in later work.
