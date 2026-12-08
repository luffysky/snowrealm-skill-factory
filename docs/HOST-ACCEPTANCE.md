# Host compatibility and reproducible acceptance (development)

All 15 stable host IDs are retained. Engineering targets distinguish project/workspace directories, manual upload candidates, and file/text fallback. Current source URLs and known restrictions are stored in host_profiles.py and HOST-DELIVERY.md. Check current provider documentation before shipping, because paths and eligibility can change. All provider installation, trigger, script and output statuses remain NOT_RUN unless observed.

## Dependencies and installation

Common Skill entry: no shell, Python, GitHub, paid API or internet prerequisite for conversation-only planning. Real live market research requires verified network research capability. Deterministic installed CLI optionally requires Python 3.10–3.13 in the tested environment matrix, and runtime/backend wheel locks. Install from an explicitly selected reviewed local project source into a new venv using the instructions in FIRST-RUN.md; never auto-run bundled scripts. Native Windows/macOS/Linux executable build is separately verified under its own release gate. No production issuer key included, and protected functions require a legitimate applicable license.

Project/workspace route: select a real separate project/agent workspace, confirm create-only installation, inspect SKILL.md and manifest. Check whether another global skill with the same ID overrides it, whether the project is trusted, and whether skills are enabled for the selected agent. Do not modify global configuration, install policies, cloud sync or existing skill folders. For Gemini CLI /skills list and reload are documented discovery checks; OpenCode explicit ID and agent permissions; OpenClaw skills list and workspace scope; VS Code use the actual Copilot harness; Cline Skills menu and enabled status. Cursor old provider docs redirect; the successor Agents Window uses .cursor/skills, not evidence of old or terminal-version compatibility. Antigravity remote requires repository or eligible uploaded skill, not local files alone.

Upload route: review candidate, inspect local file chooser type, account eligibility and scanning. Use staged folder or ZIP only when offered; record rejection exactly rather than declaring success. ChatGPT documented native eligibility is limited to named managed workspace plans; WorkBuddy Enterprise guide is not proof of consumer or marketplace schema. No native upload was performed in this engineering batch. No automatic publication or spending.

## Acceptance record

For each actual host record:
- target ID, product/version, surface and device, account entitlement category without credentials, package SHA256, scope and observed install/trigger/script/output status.
- explicit activation with competitor-only prompt and zero-expertise prompt; no product job without approval.
- no-tools fallback and evidence statuses; test language change, optional profile answers, research-only completion, file/text handover, and actual downloaded bytes if available.
- deterministic pricing calculation and ledger against known synthetic fixture only when scripts and entitlement are verified. No market-data or sales claims. Native account/device operations and any paid tool require Owner authorization.
- missing provider binary/account/device: NOT_RUN/BLOCKED, reason and reproduction steps. Package CRC, local placement, static metadata and synthetic test harness are not actual provider acceptance.

Run tests/test_host_delivery.py for all current generated package manifests and exact local project placement; full CI for common runtime and browser; tests/host_live_smoke.py for scoped MCP and public GitHub probes. Actual host discovery and model response remain P04-T011/P09. No paid API is required merely to use the text fallback.
