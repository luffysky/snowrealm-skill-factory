# P08 commercial workflow second engineering batch

Base main: 3da0c6020a383873d58e7890c69500148577f8bc. Exact source restored from Actions artifact 16192687264, outer archive SHA-256 d8d0b061251f0196885978647d0801430268d72b6a4a10eb15bb5ec66def41ca, 222 tracked files. Prior core CI [48116722633](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48116722633) BLOCK at public tree because new public synthetic JSON report path was not allowlisted. Narrow explicit path added; other JSON paths and credentials still rejected. Local source archive audit passed (224 files, zero findings); compileall passed. Prior locked installation [48116722656](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48116722656) five Linux/Windows SUCCESS; macOS cancelled, not PASS. Prior Codex/Gemini discovery CI success. Current full CI pending; no assertion of completed current CI.

## Actual scoped execution

From source root, PYTHONPATH=src python -m unittest discover -s tests -p MODULE.py -v or -q.

| Module | Passed |
|---|---:|
| test_commercial_workflow | 9 |
| test_public_tree_audit | 7 |
| test_public_entitlement_matrix | 5 |
| test_release | 23 |
| test_quality_workflow | 8 |
| Total | 52 |

Final new module 9/9 ran 21.124s; final version includes recursive private-value check. Full local discovery timed out while running independent edition runtime archives; partial log had 153 completed ok lines before timeout, not a full acceptance. No current browser regression or full local Ruff claimed. Previous local installed tests are not current full CI.

T001 common localized install/operation/troubleshooting text and Markdown in all 15 existing locales, RTL Arabic. Tests verify all 15 resource routes, native scripts, supported language codes/direction and three authored product guides. Additional product-specific locale prose, independent linguistic and real host/user checks remain final acceptance.

T002 validated current rights inventory/provenance, exact product LICENSE and notices (if available), unresolved rights blocker and no assumption of legal certification. Synthetic product license explicitly says not a commercial license. Seller text is declarations only; actual legal rights and qualified review remain external acceptance. No new rights granted or automatic publication.

T003 actual fixed original Python QA script (5 approved cases, normal, error and boundary) executed via existing trusted fixture capture; material report recomputes 5/5 MATCH. Missing observations yield 5 NOT_RUN; altered bytes cause one FAIL; caller-provided PASS rejected. Exact explicitly selected observed example included only when requested, duplicate/unknown IDs rejected, private-marked text refused. Default no raw inputs/outputs or internal evidence paths.

T004 real official source research read 2026-12-09: https://itch.io/docs/creators/quality-guidelines, https://itch.io/docs/creators/access-control, https://itch.io/docs/creators/faq, https://gumroad.com/prohibited (revised 2026-09-16), https://gumroad.com/help, https://gumroad.com/help/article/51-what-is-gumroads-refund-policy, https://docs.lemonsqueezy.com/migration, https://docs.lemonsqueezy.com/help/getting-started/activate-your-store. Itch.io draft/category/account checks; Gumroad AI services restricted, downloadable skill classification requires written clarification; Lemon Squeezy new signup stop 2026-11-16, transactions stop 2027-03-31. Dated guide and beginner manual steps in DELIVERY.md. No store/account created, no eligibility or demand claim.

T008 local signed synthetic release generated via existing gate; exact buyer bytes and recorded receipt revalidated, full commit and private-only plan. Trusted test adapter created draft and returned exact archive bytes. Denied public repo, declined consent, changed visibility, opt-out before/after creation, duplicate release, changed archive, wrong readback. Actual remote adapter account permissions/upload and manual publication NOT_RUN. Optional manual GitHub draft workflow prepared with GitHub official release documentation. No real remote release or marketplace publication. Owner external tests and approval remain P09.

57 paid entry negative matrix includes two new public protected APIs; existing 23 release and 8 quality-workflow regressions passed. Fixed 115 IDs. Five scoped engineering IDs P08-T001/T002/T003/T004/T008; P08-T009 open; P09 all open. No new website, payments, paid API, or phase.

## Verified changed source and test blobs

- src/snowrealm_factory/commercial_workflow.py: 1dab1086fcbd8ad389664e041c9c38111c2520f4
- src/snowrealm_factory/core_cli.py: a743d340fe724ffcbab96ae0a77cce3d78d11354
- src/snowrealm_factory/workbench.py: 0f04543edd00e267234b42a84e7a77ca4e15284d
- src/snowrealm_factory/interaction.py: eb0d7f64aeda8ffba788b6fbcc8fba7ebf624d36
- packaging/audit_public_tree.py: 0f797c32c3c06348e9e18fc7cdeba3832b0f1162
- packaging/build_host_kit.py: 36548026a3cc9d36f32ed54b6c95fdae23ea27e1
- tests/test_commercial_workflow.py: 295b394be6eac98cd453636a19a98d0848f58cf6
- tests/test_public_tree_audit.py: 542a3bcadecda3c0a8a00af0cfaed50fda259309
- tests/test_public_entitlement_matrix.py: 235be7c83ebafa8e85bed1ffcc362d4ce02e6ac6
