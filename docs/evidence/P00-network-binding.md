# P00-T006 — explicit public HTTPS binding

Base: 08af6577dbdeaa2d113c376c6549b142b173499c. Prior main regression [run 48009189539](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48009189539) succeeded. Source recovered from the CI archive for this exact base.

- Implemented a real standard-library HTTPS GET with hostname/certificate verification, fixed public URL and SHA-256, no redirects, no credentials, 5-second socket timeout, 65,536-byte read limit. Default doctor/env stay offline; --network explicitly opts in. Failures are UNKNOWN and redacted, not automatic retries. The public fixture uses the product-owned README at an immutable commit; no GitHub account is needed. A successful fixture read proves that read only.
- Local Python 3.13.5/Linux: `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`: Ran 448 tests in 25.839s, OK. Eight new network-binding unit/integration tests. `python tests/browser_smoke.py`: 13 PASS groups, both exit codes 0.
- Actual local command: `PYTHONPATH=src python -m snowrealm_factory.core_cli --workspace /tmp/srf-p00-network-check doctor --network`: network=UNKNOWN, scope=PINNED_PUBLIC_HTTPS_FIXTURE_ONLY; other host capabilities not promoted, offline route available. This is not a live HTTPS success. CI additionally exercises the explicit network path; inspect its status line, not merely the step exit status.
- Exact tested blobs: host_probes.py 1833c22a15fbf916b9846b7ef43395fb13c9facb; bootstrap.py ee8f30a3fbb2c3eae7867c33bac25ca4f8e5e633; core_cli.py d01b2e2df13f84759795ed87a0dd8549e58285f9; test_public_network_binding.py a4ace54ed7b67335d838ec07db187559986fdb11.
- P00-T006 remains open: actual external host MCP, download and private GitHub operation bindings; account/device-specific acceptance P09-T004/T005. No extra TODO checked (36/115). No commercial or owner acceptance claim.


## Follow-up remote result

GitHub Actions [run 48010191360](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48010191360), exact commit e1925e0b56948cf6eed46faf4cec237456491c72: success; 448 tests in 13.998s, OK; 13 Chromium PASS; actual network_fixture_status=VERIFIED, scope=PINNED_PUBLIC_HTTPS_FIXTURE_ONLY. Local UNKNOWN remains accurate for that environment. This does not certify arbitrary research endpoints or AI host tools.
