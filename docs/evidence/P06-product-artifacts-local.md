# P06 product artifact local regression

Executed in the Linux local commercial working tree:
- PYTHONPATH=src python -m unittest discover -s tests -p test_product_artifacts.py -v: 13 tests passed.
- xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v: 283 tests passed in 8.972 seconds.

Actual tests exercise scope/state requirements, preview binding, file paths and requirement coverage, metadata, version non-overwrite, materialization without running scripts, paid gate denial, integrity and extra file detection, CLI, draft archive reproducibility and draft-only label/digest. Successful paid operations use mocked entitlements. No real customer product execution, remote CI or release acceptance claimed.

Verified matching local and remote Git blobs: product_artifacts.py e98c3fe58a159252f3efa0ede41d2c62515c1abd; core_cli.py 8790ba3e587bc02023b62212fda057099adf76b5; test_product_artifacts.py f4a45797be1693dded61ddfb47988430f1ef25df; previous product_blueprint.py 943ec9976f441ddeb365c8224a1f568bcb993063 and test_product_blueprint.py a97d91de25ce65e0c12bc33ae8e5df8acbdb33ea. Source commits b0da2f6, f813cc8, 93288dc.

P06-T001/T002/T003/T006/T007 and P08-T006 progressed; no formal completion change. Product drafts are UTF-8 text only and untested. Full validation and release remain open.