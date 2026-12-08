# Core navigation and AI Native entry

Actual local targeted tests:
- PYTHONPATH=src python -m unittest discover -s tests -p test_navigation.py -v: 6 passed.
- xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -p test_gui.py -v: 6 passed.
- PYTHONPATH=src python -m unittest discover -s tests -p test_core_cli.py -v: 6 passed.

18 total targeted checks, including 6 new. No full regression or real mobile AI host acceptance in this batch. Shared inventory replaces desktop duplicate listing. Next-action recommendations do not grant production authority. The new SKILL.md references current CLI commands and mobile text fallback; localization and real host activation remain incomplete. No mobile app or PWA required.

Local/remote matching blobs: navigation.py 0b1ac42ca28edc2dce6a72b513986e89b5a36f31; core_cli.py 6b59ab6387dbf99e58914cbc422b9e1ea17d7af4; gui.py dcb82f4b33a393ef96c44c005c0bcc198926a87b; test_navigation.py 8bbbe71f4c68443644836bd7de5ccc066a6a62eb; SKILL.md a0c32b2b7d3919cba69f7b2089b7cc49c2c98523.
