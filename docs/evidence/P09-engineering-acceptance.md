# P09 engineering acceptance evidence batch

Main code commit: `f663adbd1546e5d738bdf83844e52f929fba7925`.

## P09-T001 — complete code sync and clean installation/restore

- Core regression source artifact was extracted and compared with the exact recursive Git tree at the pinned commit: 226/226 files; sorted path/Git-blob inventory FNV-1a-64 `f6e548dce234a2ee` matched exactly.
- Locked runtime clean venv install [run 48134014567](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48134014567): Ubuntu 24.04 / Python 3.10, 3.11, 3.12, 3.13 and Windows / Python 3.12 all SUCCESS. Installed `srf` and `snowrealm-skill-fac` entry points, `pip check`, handover/restore suites and catalog archive tests passed.
- The clean runtime job added `test_catalog.py`: 18/18 passed on each of those five completed environments. The existing P02 ZIP/text transfer tests also ran in the clean environment and passed.
- macOS / Python 3.12 job was QUEUED at evidence capture. This is not a macOS pass and does not close P09-T002. The P09-T001 clean package/source synchronization and clean installation/restore criteria are accepted for the five completed runtimes; native physical device testing is separately P09-T002.

## P09-T003 — GUI, CLI, AI Native and profile consistency

- `test_catalog_interfaces.py`: 7/7, including exact same catalog result across CLI, GUI Workbench controller and AI Native form execution; native maintenance routing; saved language profile persistence; confirmation and permission recheck.
- Existing `test_interface_acceptance.py`: 13/13; `test_workbench.py`: 9/9 under Xvfb; browser smoke: 16/16 including 15 locales, RTL, touch viewport and draft preservation.
- The GitHub Core regression includes all interface tests and passed 619/619 Python tests. This verifies functional interface/state consistency. Subjective novice usability, actual iOS/Android devices and human language review remain P09-T010/P09-T012, not claimed here.

## P09-T011 — integrated security, installation, regression and release checks

- GitHub Core regression [run 48134014585](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48134014585): SUCCESS, 619/619 Python tests, Chromium browser smoke 16/16, public development tree audit and Ruff static gate passed.
- Protected-entry matrix: 60 operations across absent, community, expired, wrong-series, wrong-product, tampered and distribution-ceiling license states; new catalog recovery/export/update-export methods included.
- Release, ZIP, entitlement, quality, update backup/recovery, overwrite race, stale digest, append-only feedback history and handover/restore regressions included in the passing core suite.
- Clean runtime installation passed on five completed environments above. macOS queued; physical OS/device acceptance remains P09-T002. Actual production signing key, legal rights, marketplace publication, customer account delivery, independent reviewer and Owner final publication approval remain P09-T006/T008/T009/T012.

## Explicit non-claims

No macOS job success is claimed while queued. No physical Owner device, private provider account, Claude/WorkBuddy authenticated model run, customer entitlement, legal ownership opinion, real buyer delivery, independent reviewer identity, novice usability study, mobile release or Owner publication approval is inferred from CI or fixtures.
