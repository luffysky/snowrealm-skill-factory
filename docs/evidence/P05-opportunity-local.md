# P04/P05 targeted source verification

Local Linux tests run:
- PYTHONPATH=src python -m unittest discover -s tests -p test_opportunity.py -v: 15 passed.
- PYTHONPATH=src python -m unittest discover -s tests -p test_core_cli.py -v: 6 passed.
- PYTHONPATH=src python -m unittest discover -s tests -p test_host_setup.py -v: 9 passed.

30 targeted tests passed; no full regression or real live market research run in this batch. Research inputs are synthetic fixtures, entitlement mocked in selection success tests. Host capability probes are synthetic. Four source/test files matched local/remote blobs:
opportunity.py 13790fd2bb31bae5672aec95c154e9ad6dde8ba4
host_adapter.py 560de80d53a7a85f2c5af3fa8bc7f4f3783afcae
core_cli.py 7d2ba24b96b3d4343677603c20de3cd5dcb5fa43
test_opportunity.py 2062184677ec811c0a367496f85e98eb7de79398

Commits 56f4277, 7e8c208, 85945e2, f592178.
Initial equal-weight score and candidate selection are advisory. No market truth, revenue prediction, full host installation or production approval claimed. P04 and P05 remain partial.
