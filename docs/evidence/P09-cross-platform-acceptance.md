# P09-T002 — cross-platform CLI acceptance

Tested commit: `c04d2b9a30186ff99daee714a8a647f776baaa7a`.

- **Core regression** [48145331211](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48145331211): SUCCESS. All steps passed, including the current public-tree gate, Python regression (625 tests), Ruff, compileall, pinned HTTPS fixture, MCP stdio/public GitHub permission smoke, Chromium installation and browser regression.
- **Locked runtime** [48145331101](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48145331101): all six clean-install jobs SUCCESS: Ubuntu 24.04 / Python 3.10, 3.11, 3.12, 3.13; Windows / Python 3.12; macOS / Python 3.12. Every job created a fresh venv, installed the hash-locked runtime, installed and invoked both CLI entry points, ran `pip check`, and executed transfer, interface, discovery, presentation, engineering, production-mode, static-contract, quality-capture and catalog tests.
- **Native executable build** [48144098839](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48144098839) on source commit `bbfb6f13f20eff50752eef48a76c082a98b9c838`: Ubuntu, Windows and macOS build/smoke jobs all completed SUCCESS. The macOS job is `147753250414`; it built the bundled CLI, ran its smoke test and uploaded the artifact.

P09-T002 is accepted for the defined Windows/macOS/Linux CLI and clean-runtime compatibility check. This uses actual GitHub-hosted operating-system runners because the Owner has no Mac, as directed. The separate native executable build and CLI smoke now also pass on all three operating systems. CI does not establish physical-device GUI usability or novice/mobile acceptance; those remain P09-T010.
