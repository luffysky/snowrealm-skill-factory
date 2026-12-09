# P09 CLI smoke and beginner/expert route acceptance

Date: 2026-12-09 (Asia/Taipei)

## Actual CLI smoke

The smoke used the repository's real subprocess entry point, `python -m snowrealm_factory.core_cli`, with a fresh temporary workspace and `PYTHONPATH=src`.

| Input | Observed result | Gate |
|---|---|---|
| `native-turn --language zh-TW --message "我想做 Skill，但我不知道做什麼好"` | `DISCOVERY_INTERVIEW`, first question `GOAL`, interview required | Research false; production false; auto-execute false |
| `native-turn --language zh-TW --message "只研究小說創作類 Skill 的全球市場，不要做商品開發；請直接開始市場研究。"` | `REVIEW_MODULE_SCOPE`, module `market-research`, interview not required | Research route available; production false; auto-execute false |
| `doctor` | CLI and workspace capabilities verified; GitHub write/network/host AI remain unknown unless probed | GitHub opt-in false; live research false by default |
| `language-options` | 15 locale choices; Arabic marked RTL | Production authorization false |
| `host-matrix` | 15 documented adapters returned | Host acceptance remains `NOT_RUN` (correctly does not claim real host integration) |
| `discovery-start --language zh-TW` with no profile | Empty answer map and all 8 profile fields listed as unanswered | Live research `BLOCKED_LIVE_RESEARCH`; production false |

The direct expert prompt exposed a real CLI intent-alias gap: the shorter fixture phrase selected `market-research`, but the expanded user wording fell through to `SELECT_MODULE`. Added its normalized phrase to the exact-intent map and added regression coverage through both `native_turn` and the actual CLI subprocess. The beginner route was already correct through `native-turn`; a generic `mode-route --idea` invocation is not the conversational entry point and must not be used as a substitute for this check.

The market-first CLI also exposed a profile-state defect: omitted answers were filled with `SKIPPED`. Changed the research intake to preserve only supplied answers and list absent profile fields under `unanswered_fields`; explicitly supplied `UNKNOWN`, `NONE`, or `SKIPPED` answers still pass the existing validators. The CLI continues to block live research without a verified network capability.

## Verification

- Targeted after both fixes: `PYTHONPATH=src python -m unittest tests.test_discovery tests.test_core_cli tests.test_beginner_discovery_contract -v` — 28 passed.
- Full local suite after both fixes: `PYTHONPATH=src python -m unittest discover -s tests` — 635 passed, 5 skipped.
- CLI subprocess smoke: beginner route and expanded expert market route both exited 0 with the expected module/step and no production authorization or auto-execution.
- Market-first CLI with no profile returned 8 unanswered fields, no inferred profile claims, blocked live-research status and no production authorization.
- `git diff --check` — passed.

This is CLI route acceptance only. A command-line process does not constitute a live model's multi-turn adaptive interview, actual host integration, mobile UI, language human review, live market research, or production authorization. Those remain governed by the applicable P09 tasks and are not marked PASS here.

## P09 task coverage from this pass

| Task | Evidence from this pass | Current boundary |
|---|---|---|
| P09-T001 | Current main Core, locked-runtime and native-development workflows succeeded; prior clean-install evidence covers six OS/Python combinations | Accepted engineering/install scope; no physical-device claim |
| P09-T002 | Locked runtime and native CLI build CI succeeded again on this revision | Accepted defined CLI/clean-runtime scope; physical UX belongs elsewhere |
| P09-T003 | CLI native-turn, doctor, localized language selection, host text fallback, and the full regression suite passed | Functional interface contract only; no subjective novice/usability claim |
| P09-T004 | Local text-only host path reports tools unavailable and all external operations `NOT_RUN`; no-idea enters discovery interview with research disabled | Actual offline model account test NOT_RUN; do not simulate it |
| P09-T005 | No live Codex/Claude/WorkBuddy installation or account operation in this pass | NOT_RUN pending actual provider accounts/clients |
| P09-T006 | Community entitlement observed; negative/fixture license boundaries run in regression | Production issuer, legitimate paid license, rights evidence and five real buyer editions NOT_RUN |
| P09-T007/T008 | `discovery-start` reports `BLOCKED_LIVE_RESEARCH`; no Factory product job or product write created | BLOCKED pending live research capability, eligible license, and separately approved scope |
| P09-T009 | No matched real model trial or independent reviewer used | NOT_RUN |
| P09-T010 | Two live browser memory-mode subcases and this CLI route acceptance pass | Parent remains open for actual device, locale, skip/back, full human handoff and persona coverage |
| P09-T011 | Latest Core regression, locked-runtime and native-build Actions all succeeded; local suite 635 passed / 5 skipped | Engineering/security regression only; no production-key/legal/real-account claim |
| P09-T012 | No final v1.0.0 package assembled or Owner release decision taken | NOT_RUN; must remain an explicit Owner decision |
