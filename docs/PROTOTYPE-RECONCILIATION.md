# P01-T001 prototype reconciliation and public development scope

## Input archives verified

| Archive | SHA-256 | Files | Disposition |
|---|---|---:|---|
| snowrealm-skill-factory-v0.1.0.zip | 81647a8d3d836811bead4901ab78398a5ad8df28a019496b2374e0596619a1dc | 14 | Original internal prototype; inspected and reconciled below |
| snowrealm-skill-factory-main.zip | dcbf1beb804ab68dbd66e77ce40562501addc6f4553a2a72a150b08d459ab2ee | 13 | Exact ancestor 80121e9b7ddf5c8b2f4954bbdf00c5f83a6c22cd; path/blob digest fd363b997849fc6b |
| snowrealm-skill-factory-1bc31c43e72d18732c82959396b351e1aeecadef.zip | dbc19972245a3329722a531921a48211c023dcdf339d44dbcc8554c6170f15f5 | 111 | Exact ancestor; digest bf0c11a2e0294582 |
| SnowRealm-Factory-PENDING-P01-b4bb384.zip | 91aa402d274b72149e0f5acf8df469882dbb9cbb2c967d3a581d91193d86fc1c | 10 overlay files | Already restored and merged; see P01-recovery-ci.md |

Archive member names and bytes read without executing their contents, with path, duplicate and symlink checks. Early main and 111-file source archives match their remote tree digest. Their commits are ancestors of base 3c29495 (236 and 54 commits ahead respectively; zero behind). All 13 early main paths still exist in base (7 unchanged, 6 evolved). Latest CI artifact 16145791819 has all 155 base files; digest 68da2f2674b497e5 matches GitHub. No outdated archive overwrote current source.

## All 14 legacy paths reconciled

| Legacy path | Current implementation or retained requirement |
|---|---|
| .github/workflows/test.yml | core-regression.yml actual Linux tests, syntax and public tree gate; wider platform matrix T002/T014/P09 |
| .gitignore | Expanded ignore policy and committed archive gate |
| CHANGELOG.md | HANDOVER and version-bound evidence; formal version history P08/P09 |
| LICENSE | Legacy notice grants no third-party distribution rights and requires owner approval for commercial/public distribution. No new license granted; final rights/approval P08-T002/P09-T012 |
| README.md | Current README, SKILL, FIRST-RUN, PRODUCT-ENGINEERING |
| ROADMAP.md | Current fixed 115-ID TODO, not obsolete phase numbering |
| SKILL.md | Current SKILL and shared router retain all ten original modes plus REFERENCE_INTAKE |
| TEST-RESULTS.txt | Historical nine synthetic checks; not new evidence. Current tests exercise state, metadata, stale/missing evidence, packaging and security |
| assets/forms/intake.json | Shared route, preferences, opportunity modes, blueprint and browser draft; full forms/i18n P03-T009/T013 |
| examples/first-job.md | Market Intelligence Pro remains proposed first real product, P09-T007 |
| references/operating-guide.md | Current opportunity/product/contract/delivery resources; incomplete domain workflows stay P05/P06/P08 |
| references/quality-policy.md | Current QUALITY-LAB, quality, security_scan, quality_score, release; real trials/independent review P07/P09 |
| scripts/factory.py | Current shared packaged CLI, job store/state, artifacts, quality, delivery, release. Do not restore weaker standalone release flag. Product-specific approved resources replace fixed scaffold paths |
| tests/test_factory.py | Current job_state, product_artifacts, quality, security_scan, release, portable and delivery suites. Restored explicit legacy scaffold marker regression |

Missing legacy explicit TODO_FACTORY marker check restored: unresolved marker fails static/release readiness. Drafts may still be saved. Existing stricter evidence and approval checks retained. No automatic import or inherited release approval for old unversioned jobs; conversion/upgrade execution remains P06-T009.

## Scope

P01-T001 accepted for reconciliation of known available inputs and review of the current public development scope. Owner-authorized engineering commits only; no private archive, credential, production issuer key, paid assets or customer records included. Base CI run 48011986381 passed the 155-file public tree gate with zero findings. This is not exhaustive history/secret scanning, unknown local source reconciliation or legal clearance. Final security/history/rights/commercial approval remain P07-T008/P09-T011/T012. Do not publish legacy ZIPs or claim sale readiness.
