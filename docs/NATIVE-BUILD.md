# Native development CLI build

Build on the target operating system. This is an unsigned development build, not a release package.

Prerequisites for builders only: Python 3.12, dependencies from pyproject.toml, PyInstaller pinned in packaging/requirements-build.txt. Run:
```sh
python -m pip install . -r packaging/requirements-build.txt
python packaging/build_native.py --output native-output
```
The output directory must not exist. The builder expects dist/srf.exe on Windows and dist/srf on macOS/Linux, and runs --help after building. Native binary production must be tested separately on each target. The manual GitHub Actions workflow "Native development build" can build and smoke-test each OS and retain unsigned development artifacts for seven days. It is not automatically triggered by pushes. Do not dispatch until build budget and permissions are confirmed. A public repository's artifacts must contain no private data.

Current scope is a CLI only. No issuer key, private license material, desktop app bundle, notarization, code signing, architecture matrix, full dependency lock, or release is provided. GUI packaging and signed edition testing remain open. A frozen process is not an external Python interpreter; host Python/script execution remains UNKNOWN unless independently verified.

Local validation: four new tests passed; full source regression 225 passed in 8.270 seconds using xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v. PyInstaller was absent and pip could not resolve the requested distribution. No native binaries were built, no native workflow run was dispatched, and no OS-native smoke result is claimed. Tests validate command construction, unavailable dependency behavior and frozen capability handling, not binary execution.
