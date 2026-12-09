# P09 Community edition: live novice to packaging-boundary trial

Date: 2026-12-09 (Asia/Taipei)

## Setup

- Exact package: `SnowRealm-Community-current-DEVELOPMENT.zip`
- SHA-256: `f52facfa658bf19380cf6ed1fb1fb8c4b955c4a586bb8355a261687485f26209`
- Chat: fresh Temporary chat; memory disabled by the host UI.
- Host account: ChatGPT Plus. The uploaded Factory edition was Community. This does not test ChatGPT Free account limits or prove identical model/tool availability on Free.
- Persona: deliberately inexperienced novice, no programming/domain expertise.
- Initial prompt: `我想做 Skill，但我不知道做什麼好`.

## Observed live flow

| Step | Actual observation | Result |
|---|---|---|
| Initial routing | Entered novice Opportunity Lab at stage 1/5; asked one purpose question with no preselected response. Progress explicitly showed goal/use/resources/budget unconfirmed, no research or production, and offered unknown/skip/back. | PASS for this path |
| Interview | Tester chose commercial sale; answered unknown/skip for audience and market; stated zero budget, no special skills and no programming ability. The host preserved unknown answers and next asked for skill/ability information. | PASS for observed path |
| Research authorization | Host summarized a proposed global research scope and asked for explicit confirmation before research. No remembered personal or project facts were introduced. | PASS for observed path |
| Initial market scan | After explicit scope approval, ChatGPT host web search produced a global candidate scan. It labeled scores and some price/sales assumptions as heuristic/unverified and listed real user validation, sales validation, saved dossier and production approval as incomplete. | Partial: useful exploration; not a Factory-verified dossier |
| Candidate deep research | Tester chose C003, SOP workflow creator. The host generated a long research answer with source links, competitor observations, a feature concept, mock workflow, free-tool assumptions and an experiment plan. It explicitly marked buyer validation NOT_RUN and the commercial decision BLOCKED. | Partial: live host output, but truth of each finding was not independently audited in this acceptance |
| Formal product creation / package | No formal Factory CLI ran in the ChatGPT session. In terminal against the exact extracted Community package, `blueprint-apply` and `delivery-package` both returned `FORBIDDEN`; entitlements expose only `route/init/status/doctor/validate`. No buyer ZIP was produced. | BLOCKED by Community entitlement |

## What “free” means here

The Community Factory edition successfully drove a novice interview and produced extensive host-generated research because the actual host session was ChatGPT Plus with web search. That output is not evidence that a ChatGPT Free account has the same search access, quotas, or quality. It is also not evidence that Community can complete the formal product lifecycle: its actual CLI denies product scaffold and packaging, and the chat does not run the CLI or persist a signed Factory dossier. Thus the package is useful for free discovery and host-assisted research, but this exact Community build cannot independently yield the official saleable ZIP through its gated workflow.

There is a product boundary issue to track: host-native instructions can produce substantial research prose even though Community CLI `discovery-start` reports `BLOCKED_LIVE_RESEARCH`. This is not a CLI entitlement bypass (the CLI was not invoked in chat), but the UX must communicate that host search is an external host capability and must not present its answer as a saved/verified Factory research record. The observed UI did mark validation and persistence incomplete; verify this boundary in T007/T008 integration acceptance.

## P09 coverage update

- P09-T010: adds one no-memory novice Community interview/research subcase. It is not a full pass and does not close T010.
- P09-T007/T008: confirms the actual Community CLI package denies product scaffold/package; positive production lifecycle remains BLOCKED pending eligible entitlement and approved scope.
- ChatGPT Free model/account behavior: NOT_RUN.
- No task IDs or task counts changed. Do not mark P09-T007/T008 or the complete P09 as PASS.

