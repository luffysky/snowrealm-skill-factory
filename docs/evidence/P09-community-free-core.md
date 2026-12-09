# P09 Community free-core implementation check

Date: 2026-12-09  
Scope: engineering behavior and offline ZIP generation. This does not constitute a real ChatGPT Free account acceptance.

## Changes

- Community now authorizes discovery, single-product scaffold, lifecycle start, quality records, GUI, draft package and release-package workflows without a Factory license.
- Creator adds the existing batch workflow; Professional adds the existing benchmark and host-adaptation workflows.
- Studio custom policies and Enterprise policies remain explicitly marked as not delivered; do not sell those capabilities yet.
- Every edition development ZIP includes `tools/community-skill-packager.html`. It creates a ZIP locally from pasted text, requires no network, account, API, n8n, package manager or install.
- `docs/FIRST-RUN.md` explains the text-only path and states that packager output is not a rights, runtime, security or marketplace acceptance.

## Evidence

- Targeted cross-functional regression: 176 tests, 0 failures, 2 display-dependent skips.
- Full Python regression: 636 tests, 0 failures, 5 skips.
- Packager smoke: executed its embedded JavaScript in Node with browser DOM stubs; generated the ZIP; Python's `zipfile` validated CRC and read back the expected `SKILL.md`.
- Edition package regression verifies the offline packager is present, emits ZIP, contains no remote URLs, and the generated archive passes CRC and file-manifest hash checks.

## Still open

- ChatGPT Free account-level model/message/web-search limits: NOT_RUN. No Free account session was available. The ZIP generation fallback is local and passed the smoke test; actual novice usability in that host is still P09 acceptance work.
- Live market research requires a host with working web-search. The Factory does not bundle model access, API credits or research connectivity.
- Generated candidate status remains untested draft until actual product-specific functional, rights, security and marketplace checks complete. ZIP creation must never be presented as marketplace approval.

## Generated test package

`SnowRealm-Community-v0.2-DEVELOPMENT.zip` — 86 manifest files, ZIP CRC PASS, all manifest SHA-256 values PASS, `release_authorized=false`. Archive SHA-256: `956b76cf7747e2e723894dab67cdf81b432500b1f50a7c7fceb106638aa28c05`. The archive is a development test kit, not a marketplace-ready Factory release.
