# Shared core CLI integration

Local commercial working tree, Linux/Python 3.13.5.
`PYTHONPATH=src python -m unittest discover -s tests -v`: 141 tests, all passed, 9.538 seconds. Five shared core CLI tests and one legacy mutation blocking test added. The latter is local-only because the legacy CLI is not present in the public repository.

Wheel built using locally available setuptools. Both installed command names executed successfully using preexisting dependency site-packages. First isolated installation attempt failed due to missing setuptools; subsequent installed execution without dependency path failed due to missing jsonschema. Thus clean dependency installation remains NOT_RUN, not PASS.

Public source: 6bc06fa, public tests bc3de83. Legacy GUI migration, build/release and complete package sync remain pending. No production license key included. CLI start transitions lifecycle only, not autonomous generation.
