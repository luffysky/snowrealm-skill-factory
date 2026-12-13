# Host delivery and installation profiles (development)

Reviewed 2026-12-08. All generated packages are DEVELOPMENT, not marketplace submissions, paid buyer releases or verified host installs. The factory is one source; project placement, upload candidate and text routes differ without duplicating business logic.

| Host | Documented engineering route | Observed account acceptance |
|---|---|---|
| Codex | project .agents/skills/snowrealm-skill-factory/; named-folder candidate | NOT_RUN |
| Claude Code | project .claude/skills/snowrealm-skill-factory/; named-folder candidate | NOT_RUN |
| Claude web | Customize > Skills > upload named-folder ZIP | NOT_RUN |
| ChatGPT | Plugins > Skills > Add > upload, if offered; root skill ZIP is a candidate only (official page does not establish exact archive layout) | NOT_RUN |
| WorkBuddy | Enterprise skill panel > local upload; root skill ZIP candidate, not verified consumer upload or marketplace submission | NOT_RUN |
| CodeBuddy | project .codebuddy/skills/ directory | NOT_RUN |
| Cursor (legacy target ID) | .cursor/skills; current successor Grok Build Agents Window docs, installed legacy versions unverified | NOT_RUN |
| Gemini CLI | project .gemini/skills; trusted workspace | NOT_RUN |
| OpenCode | project .opencode/skills; check skill permissions | NOT_RUN |
| OpenClaw | selected workspace skills directory; check agent and install policy | NOT_RUN |
| Antigravity | repository .agents/skills | NOT_RUN |
| Copilot | VS Code Copilot harness .github/skills | NOT_RUN |
| Cline | project .cline/skills; global precedence | NOT_RUN |
| DeepSeek / other local text agents | manually paste entry and current needed resource, use explicit module selection | NOT_RUN |

Sources, read 2026-12-08:
- Codex and Claude Code project directories: https://developers.openai.com/api/reference/cli
- Claude Code skill instructions and explicit invocation: https://code.claude.com/docs/en/skills
- Claude upload folder layout: https://support.claude.com/en/articles/12512198-how-to-create-custom-skills
- ChatGPT upload and eligibility controls: https://help.openai.com/en/articles/20001066-skills-in-chatgpt
- WorkBuddy Enterprise upload: https://cloud.tencent.com/document/product/1831/134432
- CodeBuddy IDE project directory: https://cloud.tencent.com/document/product/1831/137452
- Cursor old documentation redirected to: https://docs.grok.com/build/agents-window/skills (successor only; no claim for every legacy Cursor release)
- Gemini CLI: https://geminicli.com/docs/cli/using-agent-skills/
- OpenCode: https://opencode.ai/docs/skills/
- OpenClaw: https://docs.openclaw.ai/skills and https://docs.openclaw.ai/tools/creating-skills
- Antigravity: https://antigravity.google/docs/skills/?tab=ide
- Copilot: https://code.visualstudio.com/docs/agents/reference/agent-skills-reference
- Cline: https://docs.cline.bot/customization/skills

## Generate candidates

From reviewed project source use:
`python packaging/build_host_kit.py HOST /external/path/HOST-DEVELOPMENT.zip --mode native`.
The native candidate generator supports ten documented project/workspace targets plus three upload targets. DeepSeek/other use files/text. OpenClaw uses a shortened discovery description while keeping the same entry body. Cursor remains a legacy target ID and the supported path is grounded in the redirected successor documentation; legacy behavior requires separate testing. Claude and project-directory candidates wrap files in the skill-name folder; ChatGPT/WorkBuddy root SKILL.md layouts are explicit candidates, not verified upload formats. Native project candidates include the reviewed Python sources and locks; upload candidates carry only instruction/reference files. The file kit remains available separately for optional runtime. Every generated manifest covers exact payload bytes and marks host acceptance NOT_RUN. No API credential, hooks, auto-install or publication. Use the supplied language/module selection; all 13 independent modules and current gates remain identical.

Local project setup: extract/review the named skill folder and place in the documented project parent. The optional CLI `python packaging/build_host_kit.py HOST /selected/existing/project --mode install-project` requires interactive INSTALL confirmation. The trusted-source install_project function accepts an explicit separate existing project path and confirmation callback; it creates only a new skill directory, rejects existing path/symlink and rechecks source/destination. It does not modify global settings, run scripts, call a host, or delete data on partial failure. Actual placement is not host discovery. Do not install an arbitrary archive through this function.

For ChatGPT and Claude/WorkBuddy use native upload only when the UI actually offers it, after inspecting the archive. ChatGPT's documented native Skills availability is limited to eligible Business, Enterprise, Healthcare and Edu workspaces, depending on workspace settings and product availability. Do not assume Free, Go, Plus or Pro native Skills availability from this route. Manual file/text remains separate. The WorkBuddy Enterprise manual confirms local skill-package upload but does not specify a reliable archive schema or consumer marketplace requirements. To stage a reviewed folder, use python packaging/build_host_kit.py HOST /selected/existing/staging-folder --mode stage-upload and explicitly confirm INSTALL. If the actual provider picker accepts a folder, select the named folder; if it accepts a ZIP use the candidate and record the actual result. A staged folder is not an upload. Never add marketplace metadata based on guesswork. Scan/review or entitlement restrictions may prevent use. If not offered, use manual file kit or START-TEXT.md, never tell users to buy an account/API. No plan-specific compatibility is claimed. For all hosts choose language before tools; verify file read/write, script, download, network and MCP separately. Native forms require actual observed capability; no inference from host name. No automatic repository access or upload.

## Repeatable host acceptance (P04-T011/P09)

Record actual host/version/plan, OS/device, installed package SHA-256, exact installed path or upload result. Verify discovery/explicit invocation using "use SnowRealm Skill Factory to compare competitors only"; use a second no-expertise prompt; ensure no automatic production. Run synthetic local pricing/ledger workflow only when tools and license permit, validate output against deterministic core, test denied tools/fallback, portable handover and language switch. Document actual observed behavior; no API key or real customer data in evidence. If host, account or device unavailable, mark NOT_RUN/BLOCKED. No claims of real sales, host-side activation or third-party verified acceptance from QA package generation.

CLI host-profile HOST, host-matrix and host-text --language CODE --module MODULE provide the same profile or text-only response, with explicit NOT_RUN fields. Pure text has no execution, storage or download claims. Arbitrary natural language still requires the real host to interpret and confirm. No paid API mandatory. Full consumer/enterprise hosting compatibility, final platform-specific packaging/release and actual Owner tests remain open.


## Standard upload and editor adaptation
WorkBuddy's international official local-workbench guide states compatibility with OpenClaw community skill-package imports: https://intl.cloud.tencent.com/zh/document/product/1316/84504. Enterprise import workflow: https://cloud.tencent.com/document/product/1831/134432; enterprise security policy: https://cloud.tencent.com/document/product/1831/141073. Community reports of ZIP import are corroborative, not a proprietary format specification. Never bypass security scanning or administrator restrictions.

For WorkBuddy and ChatGPT, generate a standard named-folder upload candidate via `python packaging/build_host_kit.py HOST /external/HOST-DEVELOPMENT.zip --mode portable-upload`. The archive includes one skill-name folder, SKILL.md and selected reference docs; no internal manifest.json (which could conflict with provider metadata), no executable runtime, credentials, hooks, account identifiers or authority. Manifest hashes returned separately. WorkBuddy uses the same shortened discovery description as the OpenClaw candidate. The original root-layout candidate and folder staging remain available for explicit actual picker requirements. Actual provider import/scan/activation remains NOT_RUN until performed with eligible account.

For ChatGPT use the documented editor route (Plugins > Skills > Add > Create with editor) if available: paste reviewed SKILL.md content and include referenced docs when the editor supports them, otherwise load only the needed resource manually. Do not truncate safety requirements or assume the editor supports file references. If native Skills unavailable, attach the reviewed file kit or use START-TEXT.md in ordinary chat, then explicitly select language and module. The editor and package are alternatives, not a guarantee that personal plans have native upload. Official guide: https://help.openai.com/en/articles/20001066-skills-in-chatgpt. Provider account operations are P09; no product claims based solely on package preparation.

## Installed CLI candidate
` srf hosts list`, `srf hosts add codex --yes`, `srf hosts add claude-code --yes`, `srf hosts remove codex --yes`. Explicit consent; only a minimal CLI adapter is installed. Modified or older entries require manual review; no provider config mutation. `srf mcp` exposes read-only language, host matrix and advisory native-turn over stdio. Production and release remain gated. Actual provider discovery is NOT_RUN. Package updates remain with the package manager.

Installed adapter updates: `srf hosts update codex --yes` (or `claude-code`) migrates only the exact known preceding entry. Unknown or modified bytes are rejected even when accompanied by a matching self-generated hash. Updates and removals preserve previous files in a sibling `srf-backups` directory; failed update restores the previous entry. Backups are local, not uploaded. Package binary upgrades use the package manager. Actual provider discovery remains NOT_RUN.

MCP shared workspace: run `srf --workspace ABSOLUTE_PATH mcp` or set SRF_WORKSPACE to an existing absolute workspace. `job_status` reads only the bound workspace lifecycle record; no model-supplied workspace, writes or approvals. Both hosts must use the same explicitly selected workspace. Provider registration and discovery remain separate acceptance.

## Provider MCP registration candidate
With the host executable and srf installed, select the same existing absolute workspace and run `srf --workspace PATH mcp-host add codex --yes` or `srf --workspace PATH mcp-host add claude-code --yes`. `srf mcp-host list codex` checks provider command exit; `srf mcp-host remove codex --yes` explicitly requests removal of the named entry. Claude uses user scope. Provider command exit is not discovery evidence. No automatic replacement or direct config rewrite. For Windows batch shims use provider manual setup or native executables. Verify registration name conflicts in the provider UI before use. No account acceptance claimed.

## Conflict-safe registration review
Codex registration now reads JSON inventory before mutation and checks exact command/arguments and workspace; identical entries are idempotent, conflicting entries are preserved. Removal requires the same explicit workspace. Claude text output cannot establish exact ownership, so unknown/nonempty inventory refuses automatic mutation and manual provider configuration is required. Provider exit alone is not acceptance; post-mutation inventory is checked. Concurrent changes by external provider processes are not atomic. Real provider output compatibility remains to be verified in P09.

Claude Code user-scope ownership now reads only the top-level MCP map in the documented .claude.json location (including CLAUDE_CONFIG_DIR). Exact stdio command/args and empty env are required; malformed/duplicate keys and unknown entries fail closed. Provider CLI remains the only writer. Project/local entries are not modified; effective discovery and policy precedence still require host acceptance. See https://code.claude.com/docs/en/mcp.
