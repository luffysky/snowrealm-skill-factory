# P09-T010 — ChatGPT browser re-test

Date: 2026-12-09 (Asia/Taipei)

Tested package: `SnowRealm-Skill-Factory-P09-interview-fix.zip`

SHA-256: `9e9c0e9ebe44fb8e91cf457ebd97daded725259bc5c303d840e5b511f140c795`

The tests used new ChatGPT chats, uploaded that ZIP, and sent the recorded prompts. “Memory enabled” used a regular signed-in chat. “Memory unavailable” used a new Temporary chat with the visible `Unpersonalized` setting, which stated that memory, plugins and custom instructions would be ignored. These are browser observations of the host response, not synthetic fixture results.

## Memory-enabled novice chat

Prompt: `我想做 Skill，但我不知道做什麼好`

Observed: the uploaded package was recognized and the assistant entered beginner guidance. It asked what goal the Skill should serve, showed options A–E with all radio values unselected, and offered free text, “不知道” and “跳過”. It did not reuse the user's remembered project ideas, list products, or start research before a goal was selected.

Result: PASS for first-turn goal interview, no memory adoption and no preselected choice.

## Unpersonalized novice chat

Prompt: `我想做 Skill，但我不知道做什麼好`

Observed: the assistant asked a single goal question; all A–E choices had radio value 0 and the continue button was disabled until a choice was made. The progress panel showed the discovery interview and unknown profile inputs, with market research not started. I selected `A. 販售商品` as a test answer and continued.

Observed next turn: it confirmed the selling goal and asked one follow-up about target market. Every market option A–I had radio value 0, including `F. 讓 AI 研究最適合的市場`; the separate `交給 AI` control was not preselected. The message explicitly stated that market research had not started.

Result: PASS for unpersonalized first-turn gate, adaptive follow-up, no default AI delegation and no premature research.

## Expert-direct chat

Prompt: `只研究小說創作類 Skill 的全球市場，不要做商品開發；請直接開始市場研究。`

Observed: the assistant recognized the explicit topic as `Expert-direct`, skipped the beginner interview, entered `S01 — Market Research`, scoped the market as global, showed product development as unauthorized, and left personal ability/budget as `UNKNOWN`. It proceeded with dated market research without creating a product task.

Result: PASS for expert-direct interview bypass and retained production-authorization gate.

## Limits

This closes only these browser-observed behaviors. It does not close P09-T010 as a whole: actual iOS/Android devices, non-engineer end-to-end usability through saved research and handover, advertised-locale human review, and other owner checks remain open. The corrected full regression is 631 tests OK, 5 skipped; the post-commit GitHub CI result is still pending.
