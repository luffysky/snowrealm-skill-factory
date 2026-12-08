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


## Optional real Codex discovery QA
The pinned Codex 0.174.0 package is a QA-only dependency, installed separately from the product. Run tests/codex_discovery_smoke.py with the selected binary. CI creates a new isolated project and CODEX_HOME, explicitly installs the reviewed local skill folder, and queries actual app-server skills/list before and after installation. The Linux workflow uses a separate network namespace and no account credentials or model turns. It checks exact skill path and bytes. This is discovery, not AI trigger/output or Owner acceptance; check actual job result before marking VERIFIED. Protocol reference: https://github.com/openai/codex/blob/main/codex-rs/app-server/tests/suite/v2/skills_list.rs; pinned release: https://github.com/openai/codex/releases/tag/rust-v0.174.0.

### Observed engineering runs, 2026-12-08
Actual Codex 0.174.0 local discovery [run 48071422757](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48071422757): PASS; absent before, verified after, exact installed skill path and bytes in isolated network namespace, no user auth or model turns. Model trigger/script/output and all account acceptance remain NOT_RUN. Actual ChatGPT conversation sandbox manual file-kit readback and local economics operation passed (67 payload files, no product job). Native provider upload not tested. See [P04-host-second-batch.md](evidence/P04-host-second-batch.md) for evidence. No full external host matrix PASS claim.


## Per-host engineering reproduction and account boundary (2026-12-08)
The table below distinguishes available local discovery and tool integration from provider model quality. Project placement and package CRC alone never assert native activation. All real authenticated inference, provider upload/scanning, private account and device acceptance stay with P09-T004/T005/T010, with each concrete step below; no unknown account eligibility is treated as verified.

| Target | Local engineering verification route | Account/device step (NOT_RUN until observed) |
|---|---|---|
| Codex | Actual pinned 0.174.0 app-server discovery; isolated explicit skill injection to synthetic Responses fixture; script/output QA records separately | Authenticated explicit prompt, real model response and actual available tools under selected permissions |
| Gemini CLI | Actual pinned 0.71.0 gemini skills list before/after local placement in isolated network namespace | Trusted workspace, authenticated /skills list and real prompt activation, actual output |
| ChatGPT | Actual file-kit extraction, hashes and runtime in conversation tool sandbox; standard upload candidate and documented editor path | Eligible workspace Skills tab, upload or editor, scan/enable, explicit skill prompt; mobile actual controls |
| WorkBuddy | Standard named-folder candidate with OpenClaw-compatible SKILL.md; official local import and security docs; no account used | Eligible actual client, upload/import and scan, enable, invoke in conversation; verify supported files and output |
| Claude Code | Exact local .claude/skills placement and hashes; package QA | Installed client/version, trusted project, explicit skill invocation, model and script result |
| Claude | Named-folder ZIP checked; package QA | Eligible Skills upload, enable, provider scan and actual output |
| CodeBuddy | Exact .codebuddy/skills placement and hashes | Installed IDE/CLI, workspace permissions, invoke and read result |
| Cursor legacy | Exact .cursor/skills candidate based on successor docs | Check actual installed legacy/next product and route, discover and invoke; no legacy compatibility assumption |
| OpenCode | Exact .opencode/skills placement and hashes | Installed version, actual skill registry, @skill-id or tool activation and output; check permissions |
| OpenClaw | Exact workspace skills placement, shortened description and common body | Configured local agent workspace, skills list/info, actual prompt and output, no gateway policy changes |
| Antigravity | Exact .agents/skills placement and hashes | Actual local or repository/remote surface, discovery and invocation; no cloud sync assumption |
| Copilot | Exact .github/skills placement and hashes | Actual VS Code agent harness, policy and explicit prompt, observed results |
| Cline | Exact .cline/skills placement and hashes | Installed client, check enabled skill and precedence, actual invocation |
| DeepSeek | No-tool text path tested locally | Actual chat/model, verify available attachments and text handover; no assumed execution |
| Other | No-tool text path tested locally | Actual identified local model/agent, capability checks and fallback |

For each available authenticated host perform the same competitor-only and zero-expertise prompts, a local synthetic pricing fixture (net_minor 160 if supported), denial of unauthorized production, and handover/readback; where tools unavailable mark NOT_RUN. Use actual source URLs and plan settings, not account guesses. The optional Codex transport fixture never makes a real model call: the actual host injects the full reviewed Skill into a local synthetic Responses endpoint and returns the fixed response. An independent fixed command exercises the actual host sandbox and checks write denial. The loopback-only namespace keeps external network disabled; no production settings are changed. See actual CI results before assigning PASS. Full model behavior, independent quality and Owner acceptance remain separate.

### Actual scoped host verification results (2026-12-08)
[Full evidence](evidence/P03-P04-closeout.md). Codex 0.174.0 run 48084609876 SUCCESS on Ubuntu 22.04: actual discovery, explicit turn/start skill instruction injection, synthetic loopback response, actual read-only command/exec and economics net_minor=160, forbidden write rejected, zero product jobs. Real model NOT_RUN. Gemini CLI 0.71.0 run 48082227705 SUCCESS on d9cf2f9: actual discovery before/after, no model turn. ChatGPT manual file-mode exact package readback and actual local script/15 locales pass on 9f6514b; no provider upload. WorkBuddy standard portable layout follows documented OpenClaw compatibility, provider import/scanning NOT_RUN. Actual provider/account access remains P09; T011 engineering covers the real available scoped host operations and the concrete reproduction/limitations table above, not all providers' real model outputs. Earlier runner sandbox failures recorded and resolved without changing product security policy.
