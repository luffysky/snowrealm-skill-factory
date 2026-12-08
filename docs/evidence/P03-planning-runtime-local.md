# P03 cross-runtime planning validation

Local Linux, Python 3.13.5, Node 22.16.0. Commands:
- `PYTHONPATH=src python -m unittest discover -s tests -p test_planning_runtime.py -v`: two tests passed, including 21 shared contract fixtures.
- `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`: 221 tests passed in 8.104 seconds.
- `python tests/browser_smoke.py`: 12 browser checks passed.

The standalone HTML embeds the exact JavaScript module. Both runtimes reject the tested duplicate JSON keys (including escaped keys), unpaired surrogates, filename collisions, invalid modes, imported authority and oversized payloads. The shared conservative filename comparison is upper-then-lower case, not a claim of complete Unicode/filesystem equivalence. The 21 fixtures are finite, not exhaustive. JS is limited to planning exchange validation, draft creation and routing; no execution or licensing authority. No Node installation is required to open the HTML. Mobile browsers and actual host acceptance remain open.

Verified matching local/remote Git blob IDs:
- planning-runtime.js e01c2e1cd391c76a83b2c2f07a518eda411ba28b
- SnowRealm-Factory.html 18ca1645a162c882488f1a1696d2869817a28114
- browser_intake.py 82ea6cff36a3b46db7f6577ca7f6dd4af7c5a471
- test_planning_runtime.py 515676f8f1784dd3d2214738ac98697258a61364

Commits ad615fc, 1d2894b, 1f25d91, 8e67873, 45890b4. No remote CI or new formal checklist completion claimed.
