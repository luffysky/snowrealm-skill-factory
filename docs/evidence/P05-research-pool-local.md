# P05 research history and economics targeted verification

Local Linux tests executed with PYTHONPATH=src python -m unittest discover -s tests -p PATTERN -v:
- test_research_store.py: 12 passed (7 research storage/promotion, 5 economics).
- test_opportunity.py: 15 passed.
- test_navigation.py: 6 passed.
- test_core_cli.py: 6 passed.

39 targeted tests passed. No full regression, no live market acceptance. The new research tests use synthetic candidates and mocked entitlements; economics uses hypothetical integer inputs. Verified exact local/remote blobs: research_store.py e3c071ae6c2818884b15b3ce139304eda4b8ee1c; economics.py 1ab2ec0eafe26db6bf5924cbc85d9ccd1e5b0c26; core_cli.py 71ae1708288f09f0ab541905a61095d5d9d4cd95; test_research_store.py 9edd3faaf66ba770382e658fc21c0f9214f7cad8. Source commits dff2412, e61f69f, f989db8, 3831194.

History is job-local, not a cross-job semantic candidate pool. Selection promotes unverified references without granting authority. Unit economics is a single-scenario calculator, not a market forecast. Global candidate management, detailed cost assumptions and low-cost demand experiments remain pending. P05-T006/T008/T010 and P06-T001 progressed but remain open.
