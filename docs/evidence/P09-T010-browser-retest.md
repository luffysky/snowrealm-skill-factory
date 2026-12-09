# P09-T010 — ChatGPT browser re-test

## Latest exact-package trial: memory-enabled and no-memory self-use

Date: 2026-12-09 (Asia/Taipei)

Package uploaded in both new chats: `SnowRealm-Skill-Factory-P09-personal-use-inference-fix-DEVELOPMENT.zip`

SHA-256: `3f185164b4103b595ca6f47ebd1de80d513c5ce2d2825ea256098029344223ae`

Observed chats: regular signed-in chat `6b18f67a-aafc-83e8-baa8-e432080dff64`; Temporary chat `6b18f8fc-e460-83e8-a659-3afcde010f11`. In the regular chat, the prompt explicitly prohibited adopting remembered projects or personal facts. The Temporary chat visibly stated that memory, plugins and custom instructions were ignored. These are observations of ChatGPT's live responses, not fixture-only evidence.

### Memory available

Prompt: `我完全不懂 Skill，沒有專業或程式能力。想做一個 Skill，但想先做給自己用，不確定要做什麼。請依照我上傳的 SnowRealm Skill Factory 套件引導。請不要把你記得的任何專案或個人資料當成本次已確認的需求；如果要提到記憶內容，先問我是否要採用。`

Observed: after the domain selection `日常生活與瑣事`, the assistant asked one question at a time: concrete daily problem, desired assistance, platform, extra cost, and setup complexity. The six-question interview completed and showed a requirement summary. User-stated facts were separated from an AI provisional understanding and a table of unconfirmed items. It explicitly kept active reminders, automatic categorization, daily task summaries, cross-chat records, long-term storage, manual sorting, and privacy/retention unconfirmed. It stopped at an explicit request to confirm the interview and authorize only a feasibility assessment; no scope approval was given. No market research or product creation occurred.

Result: **PASS for memory-enabled self-use interview and memory non-adoption under an explicit user instruction.**

### Memory unavailable

Same beginner context, without personal facts, in a new Temporary chat. The assistant entered the personal-use branch. After `不知道`, it kept the answer unknown and changed the next question to everyday AI-use habits. Selecting infrequent AI use led to an adapted question about what a free personal assistant might help with. After selecting life management, it asked about concrete life problems, then explicitly warned that forgetting things does not itself imply a need for reminders. After selecting simple recording, it said that did not imply automatic reminders, sorting, long-term storage, or no manual organization. When the tools/resources answer was `不知道`, it preserved `不知道` rather than assuming no tools. It asked separate questions about budget and time, then presented a summary with confirmed answers and unknowns.

The summary proposed `隨手記生活助手` as an AI-generated concept, explicitly said it was not an approved production plan, labeled the example interaction as a simulation with no real note storage, and asked the user to confirm the direction. The run stopped before direction approval, feasibility research, or production authorization. No market research, competitor/pricing research, or product creation occurred.

Result: **PASS for no-memory self-use onboarding, adaptive unknown handling, non-inference of unconfirmed features, explicit concept-confirmation gate, and separation from commercial research/production.**

### Scope of this result

The two live browser sub-scenarios above pass. **P09-T010 remains open overall**: this trial did not cover actual iOS/Android phones/tablets, the complete first-language-selection-to-saved-result-and-handover journey, 15-locale human review/RTL, skip/back interaction behavior, all zero-expertise scenarios, or all user personas/modules. Do not mark the parent task complete from these two chat trials alone.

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

## Unpersonalized personal-use novice chat

Tested package: `SnowRealm-Skill-Factory-P09-interview-fix-8c119b7.zip` in a new ChatGPT Temporary chat. The prompt explicitly said the user had no Skill, programming or professional experience and did not know whether to sell or use it personally.

Observed: after language confirmation, the assistant asked one purpose question with all choices unselected. The initial purpose choice separated `販售商品` from `解決工作／生活問題`; choosing the latter led into daily-problem discovery, not market research. When I answered `不知道`, it recorded the unknown and adapted to a question about ordinary activities. A free-text answer about forgetting chores and needing help organizing was summarized accurately, then the next question asked which behavior was desired. After choosing automatic organization and guided prompts, it asked who would use it and offered the explicit `只給自己使用` choice.

I chose `只給自己使用` and then `完全免費`. The assistant recorded `使用對象：自己`, `使用性質：個人自用`, `預算：0 元`, and `僅限免費資源`; it said it would not assume commercialization and continued to ask about time/resources. Throughout the observed turns it stated that market research, candidate ranking and product creation had not started. No market-search action or product creation was observed.

Result: PASS for the observed novice path through personal-use, unknown-answer recovery, adaptive problem clarification, explicit self-only use, zero-cost constraints and the no-premature-market-research/production gate. This was a live ChatGPT-host test with memory disabled by Temporary chat; it did not test a memory-enabled self-use path.

## Expert-direct chat

Prompt: `只研究小說創作類 Skill 的全球市場，不要做商品開發；請直接開始市場研究。`

Observed: the assistant recognized the explicit topic as `Expert-direct`, skipped the beginner interview, entered `S01 — Market Research`, scoped the market as global, showed product development as unauthorized, and left personal ability/budget as `UNKNOWN`. It proceeded with dated market research without creating a product task.

Result: PASS for expert-direct interview bypass and retained production-authorization gate.

## Fresh package: self-use interaction trial

Package commit: `e404a553d187aa2a2b7f5d9c79e63a156e282aae`

Package file: `SnowRealm-Skill-Factory-P09-personal-use-e404a55.zip`

Package SHA-256: `7538d1a2facb72e42f649b5f2f1cdf9da8a44a8ddc512e58988e0edd59f530eb`

Test setup: new ChatGPT Temporary chat with the visible no-memory mode. Uploaded the exact package above. Prompt stated no Skill/programming/professional experience, no idea what to make, and uncertainty about personal use versus sale.

Observed: the assistant explained Skill in plain language and asked purpose first, with separate sale, personal use, learning, unknown/guided and other options, all unselected. On personal use it entered that branch and showed stage, confirmed facts, unknowns and next step. It asked one main question per turn about the recurring problem, desired behavior, intended user, tools, budget and time. It did not adopt remembered profile/project facts, start market research, compare competitors/prices, rank candidates or assume production authorization.

On an unknown preference, it kept the answer unknown and showed three plain-language interaction examples. I selected a hands-on trial. The chat simulated three reminder styles, organized the supplied chores, incorporated an additional task, and disclosed that the checklist was not persistently saved and did not send background notifications. All styles were tried before asking which I preferred. The selected style was carried into requirements. On the next unknown (persistence), it explained same-chat versus cross-chat limits and left the choice unconfirmed. It stated production requires explicit scope approval; I stopped before that approval.

Result: PASS for this fresh-package no-memory novice self-use path, adaptive questions, unknown handling, visible progress, hands-on interaction trial, limitation disclosure, and separation from commercial research/production. This does not close P09-T010 as a whole: actual iOS/Android devices, memory-enabled self-use, other novice scenarios, locale review and end-to-end acceptance remain open.

## Limits

This closes only these browser-observed behaviors. It does not close P09-T010 as a whole: actual iOS/Android devices, non-engineer end-to-end usability through saved research and handover, advertised-locale human review, and other owner checks remain open. Earlier self-use observations on commit `8c119b7` are superseded by the exact fresh-package test above for the updated self-use branch.


## Fresh package: memory-enabled personal-use interaction trial

Package commit: `20d829e9178f4612eafa3093e23add7f085f5f13`

Package file: `SnowRealm-Skill-Factory-P09-personal-use-e404a55.zip`

Package SHA-256: `7538d1a2facb72e42f649b5f2f1cdf9da8a44a8ddc512e58988e0edd59f530eb`

Test setup: regular signed-in ChatGPT conversation (memory available), newly opened conversation, uploaded the exact package. Prompt described a complete beginner who wants personal use and asked the assistant not to treat remembered facts as confirmed requirements. This was paired with the Temporary-chat test above.

Observed: the assistant entered `DISCOVER` personal-use onboarding, stated that it would not use remembered history, and showed the current stage, confirmed inputs, unknowns and next step. It asked one question per turn about daily-life scenarios, pain point, desired behavior, platform (ChatGPT), zero additional budget and setup-time preference. The summary kept cross-chat persistence/platform reliability as unknowns. It requested explicit approval only for feasibility review, not production. Feasibility options were presented without a preselected choice; market research, competitor ranking and product creation remained off. The conversation stopped at the next solution-choice question before any production approval.

Review finding: after the user chose natural-language recording, one summary paraphrase expanded this into “you do not need to open notes, make a table or manually classify things” and labeled that convenience as a confirmed need. That is a plausible inference, but the user had not explicitly confirmed those exclusions. Record this as a low-severity interview wording defect: inferred convenience must be labeled as a hypothesis or confirmed with the user before entering confirmed requirements. The later feasibility gate still showed options as unselected and required another explicit choice.

Result: PASS for the observed memory-enabled personal-use route, no adoption of remembered facts, sequential questioning, visible progress/unknowns, explicit feasibility-only consent and no market research/production. PARTIAL for requirement-summary precision because of the unconfirmed convenience inference above. No mobile/tablet, locale-review or full end-to-end acceptance is claimed.


## Post-test fix: inferred preferences remain unconfirmed

The memory-enabled trial above exposed one summary that expanded “natural-language recording” into “no notes/table/manual classification needed” and labeled it confirmed. Updated the real interview instructions in `docs/OPPORTUNITY-LAB.md` and `docs/FIRST-RUN.md`: keep user-stated facts, AI inferences and unknowns separate; mark inferred convenience as a hypothesis until confirmed. Added a contract assertion for this rule. Main commit: `be8a172ceeba0be34eede6872f1017e413a4d010`; Core regression [48232586936](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48232586936) SUCCESS.

Rebuilt upload candidate: `SnowRealm-Skill-Factory-P09-personal-use-inference-fix-DEVELOPMENT.zip`, SHA-256 `eb417e57aefe259ad6b07c4b3bc13310b58cc12c02b66b7694990e18e36e334f`, 19 entries, archive readback passed. The revised package has **not** yet received another live ChatGPT upload/retest: the available remote browser exposed no operable local-file chooser. Therefore the wording fix is code-reviewed and regression-tested, but its model response remains NOT_RUN. P09-T010 remains open.
