# P02 artifact snapshot local verification

Command: PYTHONPATH=src xvfb-run -a python -m unittest discover -s tests -v
Local commercial working tree, Linux; 173 tests, 0 failures/errors, 7.831 seconds.
18 additional artifact tests compared with previous 155. They cover source, binary assets, decisions, next action, Unicode names, legacy format, prior task evidence, no automatic execution, private filename rejection, secret patterns, symlinks, tampering, reserved names, case and file-directory collisions, duplicate entries, oversized expansion, regenerated handover.

Local-tested file blobs match GitHub:
portable.py 17f8593f9371c5bdcc31cd4b1993a63e771dfc40 (41ead6c)
test_portable_artifacts.py c2b31bb8c4de037cd6940d64e6020e1a66a1a520 (27752dd)
core_cli.py af67380d78a0555600d993bb6686365e897282db (ee14fe1)
gui.py a7c27534bbefcebf0cb67e174e5aa8cba23c16d5 (ef85774)
test_gui.py 4f001ac6ef987b0dd8fea69cf57c1d13dcdaf53c (ab953ca).

The 173 tests are a local working-tree run, not a GitHub CI run. Entitlement checks in artifact tests are mocked. Some old local prototype files are not on GitHub. Actual cross-agent acceptance, full privacy/security review, crash recovery, checkpoint history and other platforms remain pending. The fixture image is synthetic binary data for byte preservation, not an image rendering test.

Completed scoped engineering tasks: P02-T001 versioned protocol and legacy import; P02-T003 supported artifact fields, decision/next-action notes and historical evidence; P02-T007 payload manifest and hash verification. Other P02 tasks remain open.
