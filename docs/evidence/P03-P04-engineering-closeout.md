# P03 / P04 engineering closeout — 2026-12-13

Scope: installed CLI and host adapter engineering, not real-account commercial acceptance.

| Task | Result | Evidence |
| --- | --- | --- |
| P03-T002 | PASS (engineering) | explicit workspace, installed CLI lifecycle, MCP shared job status, registration conflict handling; core and native regression |
| P04-T002 | PASS (engineering) | Codex adapter lifecycle, exact registration matching, duplicate prevention, safe removal; mocked provider lifecycle and native CLI smoke |
| P04-T003 | PASS (engineering) | Claude Code user-scope JSON inventory, exact command/args checks, conflict refusal, duplicate prevention, safe removal, unrelated configuration preservation; mocked provider lifecycle |

Evidence: [e5faf57 core](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49068917737) and [native](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49068917740) both SUCCESS. Earlier [3c63dcd Codex discovery](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49066637444), [6cdfe3d core](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49068300922) and [native](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49068300869) SUCCESS.

Limits: provider lifecycle fixtures are simulations, not real account acceptance. Actual provider configuration compatibility, external concurrent modification, effective host discovery, cross-host handoff and mobile/novice acceptance remain subject to P09-T005/T010/T011; no release authorization granted. No original P09 gate waived. P08-T006/T008 remain open.

Fixed checklist: 102/115 (88.70%); P03 13/13; P04 11/11; P08 8/10; P09 1/12.
