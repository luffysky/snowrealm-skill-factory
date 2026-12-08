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
| Cursor, Gemini CLI, OpenCode, OpenClaw, Antigravity, Copilot, Cline | manual file/text route pending specific documentation and host evaluation | NOT_RUN |
| DeepSeek / other local text agents | manually paste entry and current needed resource, use explicit module selection | NOT_RUN |

Sources, read 2026-12-08:
- Codex and Claude Code project directories: https://developers.openai.com/api/reference/cli
- Claude Code skill instructions and explicit invocation: https://code.claude.com/docs/en/skills
- Claude upload folder layout: https://support.claude.com/en/articles/12512198-how-to-create-custom-skills
- ChatGPT upload and eligibility controls: https://help.openai.com/en/articles/20001066-skills-in-chatgpt
- WorkBuddy Enterprise upload: https://cloud.tencent.com/document/product/1831/134432
- CodeBuddy IDE project directory: https://cloud.tencent.com/document/product/1831/137452

## Generate candidates

From reviewed project source use:
`python packaging/build_host_kit.py HOST /external/path/HOST-DEVELOPMENT.zip --mode native`.
The native mode is supported only for the six documented targets above; other hosts use files/text. Claude and project-directory candidates wrap files in the skill-name folder; ChatGPT/WorkBuddy root SKILL.md layouts are explicit candidates, not verified upload formats. Native project candidates include the reviewed Python sources and locks; upload candidates carry only instruction/reference files. The file kit remains available separately for optional runtime. Every generated manifest covers exact payload bytes and marks host acceptance NOT_RUN. No API credential, hooks, auto-install or publication. Use the supplied language/module selection; all 13 independent modules and current gates remain identical.

Local project setup: extract/review the named skill folder and place in the documented project parent. The optional CLI `python packaging/build_host_kit.py HOST /selected/existing/project --mode install-project` requires interactive INSTALL confirmation. The trusted-source install_project function accepts an explicit separate existing project path and confirmation callback; it creates only a new skill directory, rejects existing path/symlink and rechecks source/destination. It does not modify global settings, run scripts, call a host, or delete data on partial failure. Actual placement is not host discovery. Do not install an arbitrary archive through this function.

For ChatGPT and Claude/WorkBuddy use native upload only when the UI actually offers it, after inspecting the archive. Scan/review or entitlement restrictions may prevent use. If not offered, use manual file kit or START-TEXT.md, never tell users to buy an account/API. No plan-specific compatibility is claimed. For all hosts choose language before tools; verify file read/write, script, download, network and MCP separately. Native forms require actual observed capability; no inference from host name. No automatic repository access or upload.

## Repeatable host acceptance (P04-T011/P09)

Record actual host/version/plan, OS/device, installed package SHA-256, exact installed path or upload result. Verify discovery/explicit invocation using "use SnowRealm Skill Factory to compare competitors only"; use a second no-expertise prompt; ensure no automatic production. Run synthetic local pricing/ledger workflow only when tools and license permit, validate output against deterministic core, test denied tools/fallback, portable handover and language switch. Document actual observed behavior; no API key or real customer data in evidence. If host, account or device unavailable, mark NOT_RUN/BLOCKED. No claims of real sales, host-side activation or third-party verified acceptance from QA package generation.

CLI host-profile HOST, host-matrix and host-text --language CODE --module MODULE provide the same profile or text-only response, with explicit NOT_RUN fields. Pure text has no execution, storage or download claims. Arbitrary natural language still requires the real host to interpret and confirm. No paid API mandatory. Full consumer/enterprise hosting compatibility, final platform-specific packaging/release and actual Owner tests remain open.
