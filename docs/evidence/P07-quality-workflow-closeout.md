# P07 quality laboratory engineering closeout

Base main: 9b10b505305353373612f771932e2e34d67bc324. Prior main core regression [48112914396](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48112914396) 588 Python OK, 16 Chromium groups, selected Ruff success; locked runtime [48112914554](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48112914554) six environments SUCCESS; Codex/Gemini local discovery workflows SUCCESS (mock inference endpoint is not a real external model). Current local worktree used recovered source plus previous tested source overlays, not a fresh clone; changed source blobs below matched exactly before update. Current local complete discovery timed out (no final success recorded); local Ruff module unavailable. Actual current targeted tests and browser smoke below; current remote full regression and locked install not yet observed.

## Current observed local execution

From source root: PYTHONPATH=src python -m unittest discover -s tests -p MODULE.py -v.

| Module | Passed |
|---|---:|
| test_quality_workflow | 8 |
| test_paired_capture | 7 (first six in split run, last rerun separately) |
| test_release | 23 |
| test_public_entitlement_matrix | 5 |
| Total | 43 |

New workflow 8 tests ran 17.963 seconds after explicit UTF-8 LF fixed script output (preserves exact comparison for Windows). Release 23 tests ran 4.005 seconds. 55 public paid-entry negative cases per mode, actual temporary Ed25519 signatures. Compileall src/tests/packaging passed; Chromium browser smoke actual 16 groups passed. Locked-install smoke now includes new workflow module. No full current Python or platform CI PASS claimed until observed.

## P07-T003/T004 external host trial runbook

Prerequisites: currently approved candidate, exact version and manifest, record/benchmark entitlement, reviewed test data without secrets. Use actual supported host with fresh session per slot. No paid API or account use without permission.

1. Create SPEC_JSON with exactly host (e.g. codex, gemini-cli, claude-code, chatgpt, other), config (profile: model/toolset/settings strings; baseline: kind/name/version; repetitions 2–10), source and bundle. For no_skill use null source/bundle. For previous_version use a distinct stored version. For free_competitor use public HTTPS URL, declared terms, FREE, SHA256 digest of the canonical file-name to SHA256 mapping and a reviewed text bundle including SKILL.md and required runtime files. No automatic fetch/install.
2. Run srf --workspace WORKSPACE --license LICENSE host-trial-plan JOB VERSION SPEC_JSON; inspect host profile, file hashes, candidate/baseline, exact profile and alternating slots. Do not hand evaluator expectations to the host. Confirm registration using host-trial-register JOB VERSION SPEC_JSON --sha256 PACKET_SHA, type REGISTER. The local create-only record cannot prove trusted chronology against a malicious local user.
3. Export the exact reviewed runtime files using the existing artifact/package workflow. In separate fresh sessions install/enable the indicated arm only, use the same host/model/tool profile, and submit slot input. Follow host profile for project directory/upload/manual route; no automatic installer or external execution. Record actual activation trace and actual output as separate UTF-8 files under the job evidence/ directory. No trace or unavailable host means NOT_RUN, not guessed PASS.
4. OBSERVATIONS_JSON contains packet_sha256 and trials. Each trial has case_id, repetition, arm, status COMPLETED/ERROR/NOT_RUN, session_id, profile, trigger (SKILL_ACTIVE/SKILL_INACTIVE/MANUAL_LOADED/NO_SKILL/UNKNOWN), output and trace. Output/trace are {path,sha256} objects referencing distinct job evidence files. NOT_RUN has null session/profile/trigger/output/trace. Omitted slots remain NOT_RUN. Use host-trial-report JOB VERSION SPEC_JSON OBSERVATIONS_JSON; exact comparator recomputes results; missing pairs yield no aggregate. Failed/wrong trigger ERROR even if output matches. Manual fallback is not native activation.
5. Store original spec, registration, observations, output and trace bytes, report. Reviewer independently checks true session isolation, same model/settings, actual activation, tool access, costs, semantic quality and output hashes. Report does not update task PASS or confer release authority.

Local test uses 20 actual independently launched fixed Python script calls, 5 approved cases x 2 reps x 2 arms, candidate 10/10 and naive no-skill fixture baseline 4/10, not model inference. Tested pre-registration, duplicate registration rejection, declined consent, missing registration/pairs, changed source/host/scope, same session/profile mismatch, wrong trigger, reused/changed traces and outputs, path traversal, manual route distinction, shared CLI/form and paid entry rejection. No provider CLI/account binding available in local environment; real provider activation and matched model inference NOT_RUN, P09-T005/T009. Existing local host discovery QA is scoped and mock inference is not counted as real inference.

## P07-T005 public baseline

Observed public source: https://github.com/israelsaba/text-counter-skill/tree/791ede2e7b83f33e38f313169dcebafed384c79c (Agent Counter 1.0.0, MIT LICENSE blob 16ef7c4da4168670556a1aae93a3585890257805, SKILL.md blob aaf10ba844f00eca8afce8a29de2031362ec2323, helper blob 65fcf2d5505f06378d55de90021e1a26d7ffcd78). Actual helper read/reviewed and copied to temporary directory; verified exact Git blob before execution, Node v22.16.0, Python 3.13.5. No installer or arbitrary external code automation; fixed known script with stdin, temporary cwd, bounded timeout, clean environment, no third-party source copied into repo. Predeclared metric projection from non_empty_lines to count JSON; four shared cases x two reps, both 8/8. Additional INVALID candidate-specific error test candidate 2/2, excluded from shared metric. Raw stdout, case definitions, timestamp and SHA-256 in [P07-public-baseline.json](P07-public-baseline.json). No real model trial, no claim of better product, sales, general security or independent rights verification.

## P07-T010 independent review and capability boundary

Current engineering-contract review-request contains exact approved mandatory capability dimension, responsible actor, requirement, acceptance, deliverable, declared resolution, and professional_scope. Required signed checks extend original six checks. A reviewer must actually evaluate each objective deliverable, tool/license/cost, human qualification, source and applicable risk; cannot self-certify or use one evidence file for all capabilities. Real ephemeral Ed25519 fixture signed current request, then missing professional_scope, duplicate evidence, NOT_RUN and mutated evidence were rejected/blocked. Existing formal release gates and legacy six-check compatibility pass regression. No real independent reviewer or professional identity validation, no commercial release. Actual external review is P09-T009/T012.

## Changed exact source blobs

- src/snowrealm_factory/paired_capture.py: a41e87eecebf658021a69105e6f7b1e2cbf550f4
- src/snowrealm_factory/quality_workflow.py: 0e09252db0c8e3b1d2fd1593e46d00bc5e43950f
- src/snowrealm_factory/release.py: 79ac9725a148693a964c079f1092396f57ae17cb
- src/snowrealm_factory/core_cli.py: 81afa3ed2f667e36b544719985fc83c8a81a3d51
- src/snowrealm_factory/workbench.py: 7e1fb379758d6303ee3ae0ba28939494af42245a
- src/snowrealm_factory/interaction.py: d39293bd8156322dd6b252cdfaec6c80dd94beaa
- packaging/build_host_kit.py: ddf2509d5853e185e16ff980013669d5e59618d5
- tests/test_quality_workflow.py: 18186a3b5aff985c490a0dfc05276e9e17fdf0a3
- tests/test_public_entitlement_matrix.py: 63078dabe62bddaaf85dcccc8ff69e5b81051754
- tests/locked_install_smoke.py: 04e270d9b2c3d16726891e19ddc07e1342ab7313
- docs/evidence/P07-public-baseline.json: a5d705e8a607b4f8923098113942c7d2e086998a

Scope: P07 four engineering IDs close under Owner P00–P08 engineering/P09 real external acceptance split. All 115 IDs fixed. P07 12/12, P08 4/10, P09 0/12. Formal commercial v1.0 remains blocked by unfinished engineering, actual model/owner/account/device, real product and independent review acceptance.
