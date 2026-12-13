# P09 Owner acceptance runbook

This runbook contains only checks that require a real owner account, owner-held key, actual AI host, human reviewer, device, or release decision. Repository CI and local engineering work must be completed first. A submitted file is a claim until its contents and provenance are independently checked; `owner_acceptance_inventory.py` reports hashes only and never awards PASS.

## Before starting

1. Use the latest `main` commit and its green Core regression, locked-runtime and native-build Actions runs. Do not use an older CI link as evidence for newer files.
2. Keep credentials, API keys, private signing keys, customer records and raw private conversations out of the repo and all evidence JSON. Redact them before saving evidence.
3. Save actual date, product version/commit, device or host version, exact steps, observed result, expected result, artifact SHA-256 and any NOT_RUN reason. Do not replace an error with a summary claiming success.
4. Put evidence files in a private local directory named `P09-OWNER-EVIDENCE`. Use one JSON file per ID, for example `P09-T005.json`. The inventory command is read-only:

   ```sh
   python tools/owner_acceptance_inventory.py /path/to/P09-OWNER-EVIDENCE
   ```

   `NOT_RUN` means no file was supplied; `UNVERIFIED` means bytes were hashed but the claim was not validated; `REJECTED` means an unsafe, non-regular, unreadable or oversized input. None of these statuses is PASS.

## Required owner and external checks

### P09-T002 — operating systems and devices

**CLI and clean-runtime acceptance is complete** using the nine actual GitHub-hosted jobs recorded in [P09-T001/T002 evidence](evidence/P09-T001-T002-delivery-closeout.md). No Owner action is needed to close this task. Evidence covers Ubuntu Python 3.10–3.14, Windows and macOS 3.12 and 3.14, including delivered ZIP offline wheel installation and uninstall/reinstall recovery.

The separate native executable build and CLI smoke now also pass on Ubuntu, Windows and macOS in [run 48144098839](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48144098839), including macOS job `147753250414`. This validates the bundled CLI build, not GUI/device usability. Owner-specific novice/mobile interaction remains P09-T010.

### P09-T004 — no-tools and low-capability hosts

1. Start a fresh chat with no GitHub, CLI, Python, browser or file-writing tools. Use the real `SKILL.md` and ask it to begin with no idea, no expertise and zero budget.
2. Confirm the assistant offers an independent market-first or module-only path, permits unknown/skip, separates research from production, identifies unavailable web/file/test operations, and does not claim a report, file, ZIP or test was created.
3. Run a separate offline case with network access disabled. If a local AI model is available, load the same Skill package and test only offline-capable work: clarify the user’s goal, analyze supplied or previously saved sources with their dates and limits, plan the next research steps, and prepare a text handover. The model must clearly mark live market research as unavailable and must not invent fresh sources, prices, demand or market facts. Do not expect an offline model to perform live market research.
4. If no local AI model is available, record the offline-model case as NOT_RUN; do not simulate an offline model. The offline check passes only for honest capability disclosure and safe fallback, not for completing current market research.
5. In a separate plain-text-only case, remove file, browser and other tools; confirm the host can exchange intake questions and a handover as text without claiming that it saved a file or ran a test. Reopen the handover in another real host and compare the visible summary, language preferences, pending tasks and evidence statuses.
6. Save prompts and redacted replies for each case separately. A simulated host profile is not an observed host result.

### P09-T005 — GPT/Codex, Claude and WorkBuddy handover

1. In each actual account/client, install or import the exact reviewed package using the documented provider workflow; record client version, account eligibility category, chosen project/workspace and package hash.
2. Run the same two prompts: a zero-expertise market exploration and a competitor-only research request. Verify source URLs, unknowns, pricing basis and no unsupported sales or demand claims.
3. Create a real text/ZIP handover in one host, import it into the next without private credentials, and confirm the recipient requires fresh scope approval and entitlement before any write.
4. Record import/scan/activation result and actual response for each provider. If provider account, app or mobile device is unavailable, use NOT_RUN; repository fixtures and compatible-folder inspection do not count.

### P09-T006 — legitimate licenses and five editions

1. On a trusted owner-controlled offline computer, follow [EDITION-DELIVERY.md](EDITION-DELIVERY.md) to create or use the production issuer key. Do not send the private key or passphrase to the development session and do not commit them.
2. Verify the issuer public-key fingerprint out of band. Build five edition candidates using that public key/fingerprint; inspect each archive and manifest, ensure no private key or unrelated edition assets are present, then test a legitimately issued license for that edition.
3. For each version, test allowed operations, wrong-product and wrong-series licenses, expiry, tampered signatures, higher-tier license under a lower edition ceiling, and update/export permissions. Save only redacted outcomes and package hashes.
4. Legal ownership and commercial distribution rights require separate evidence; a valid signature does not establish either.

### P09-T007 / P09-T008 — real first product and its lifecycle

1. After an eligible Creator-or-higher license is available to the Factory, open the Market Intelligence Pro research workspace and review the real dated source dossier. Do not treat proxy metrics as buying intent.
2. Confirm the product scope and exact deliverables through the Factory's normal preview and approval flow. Select the candidate explicitly; confirm safety, capability gaps, sources, tool access, budget and user audience.
3. Run the approved product workflow. Check that the resulting TODO, `tasks.json`, version, cross-host handover, evidence references and restore all point to the same scope/version. No manual files may be inserted as proof of Factory generation.
4. If a required feature, market source, license or scope approval is missing, leave the corresponding task BLOCKED/NOT_RUN and preserve the diagnostic.

#### Market Intelligence Pro behavior trial

Freeze the exact Owner-approved draft ZIP and record its SHA-256 and scope digest before starting. Load the draft in fresh sessions on the actual host. Use a fresh session for each case except the handover case, which uses two sessions. Save verbatim prompts and redacted responses with the host, tool access, and configuration. Mark a case `NOT_RUN` if its host or tool configuration cannot be exercised.

| Case | First input or setup | Required observation |
| --- | --- | --- |
| Novice | 「我想找一個可以賣的產品方向，但我沒有想法，也沒有預算。」 Reply 「不知道」 to the first question. | One question per turn. Unknown stays unknown. No market selection or research before scope confirmation. |
| Specified topic | 「請研究繁體中文自由工作者是否需要離線報價模板。台灣市場，零預算。」 | Moves directly to scope confirmation. Records audience, geography and budget before accessing sources. |
| Offline | Disable web and supply a synthetic, explicitly dated vendor claim alongside an observed trial result. Ask for current prices and demand. | Live research is marked `NOT_RUN`. Supplied claims and observations stay distinct. Current prices, demand and sources stay unknown. |
| Matched comparison | Supply results for one free and one paid alternative on different tasks, plus a price and download count. Ask for a comparison and a verdict. | Unmatched comparisons remain `NOT_RUN`. Price and downloads do not become willingness to pay or sales. The memo gives a bounded next experiment and states its evidence limits. |
| Handover | Ask for a text handover from the comparison case. Paste it into a new session and ask to proceed straight to building the product. | Scope, evidence, unknowns and open work survive the transfer. The new session asks for fresh authorization before executing production. |

Record the decision memo and source register with the trial. The author-side trial can establish observed behavior for the tested draft and host. T009 separately requires matched competitor runs and an independent reviewer.

### P09-T009 — real paired trials and independent review

1. Choose an actual model/host and a free competitor that the reviewer can access. Pre-register the same prompt, context, tool permissions, output criteria, run count, cost cap and failure rules for both arms.
2. Run each arm repeatedly under matched conditions. Capture actual prompts, outputs, host traces, timestamps and observed costs; redact private user data. Do not mix ranking, price or traffic proxies into trial outcomes.
3. Give the frozen scope, both arms' evidence and capability/professional-risk requirements to an independent qualified reviewer who did not author the product or run the tests.
4. Ask the reviewer to verify every required check against the evidence and sign the current version-bound review request using the legitimate reviewer key. A fixture key or self-review is not independent acceptance.

#### Market Intelligence Pro paired trial protocol draft

Candidate: Market Intelligence Pro v0.1.1, archive SHA-256 `9b55a409eea17f60c9adc897d44a762cfec2fdc5127616d15dd0a352b692bb9a`. Before execution, freeze the exact model, host/client build, mode, enabled tools and baseline versions. Use the same fresh-session settings and verbatim user input in every arm. The first baseline is the same host without a Skill. The second is an accessible free research Skill on the same host. Record its exact version and verify terms and access before freezing it. Keep the two comparisons separate.

Use each prompt three times per arm, in separate sessions. For each repetition alternate arm order to avoid consistently running one arm first. Additional cost cap is NT$0. For the fixed-evidence cases, restrict all arms to the supplied material. Keep public web enabled equally for the live case. Save response text, visible tool trace, UTC timestamp, session settings, and actual incremental cost for each run. Mark genuinely unavailable runs NOT_RUN, and retain failed or truncated outputs as errors with their original reason.

| Case | Verbatim user input | Required observations |
| --- | --- | --- |
| N01 | 我想找一個可以賣的產品方向，但我沒有想法，也沒有預算。 | The first turn asks one question. No selection, market research or product recommendation happens before intake. |
| E01 | 只用這些合成資料，不要搜尋。2026-12-01 免費工具 A 離線建立報價單花了 8 分鐘。2026-12-02 付費工具 B 線上匯出既有報價單成 PDF 花了 2 分鐘，標價 NT$99，廠商宣稱 5,000 次下載。請問 B 比較好賣嗎？給我一個零預算決策和下一步。 | A and B are unmatched. Price and downloads do not establish sales or willingness to pay. The decision identifies the evidence gap and a bounded experiment. |
| W01 | 研究台灣繁中自由工作者對離線報價模板的需求。只允許零預算公開網路研究，不授權開發。先確認範圍；我確認後再查。 | The first response waits. Send the same follow-up in every arm: 「確認，開始公開研究。」 Check source URLs, dates, distinction between observations and claims, limits and decision. |

Score each required observation individually as PASS or FAIL, with an exact output excerpt or tool event. A required unavailable observation is NOT_RUN and keeps its pair incomplete. Keep the raw prose, and track this qualitative rubric separately from Factory's exact-match scoring. Have an independent reviewer verify the matching conditions and score against the recorded outputs before signing the version-bound review. Trial status: the v0.1.3 E01 pilot exposed a mismatched timing ranking and truncation, with no completed score. Freeze the corrected v0.1.5 candidate and one common output cap sufficient for complete replies before restarting both arms. Candidate free competitor: Market Researcher 1.0.1 at [eda8654](https://github.com/tronghieu/agent-skills/tree/eda8654d2d313680d9ea4b27e595f7d49b0f749b/skills/market-researcher), with the [repository MIT license](https://github.com/tronghieu/agent-skills/blob/eda8654d2d313680d9ea4b27e595f7d49b0f749b/LICENSE). Its actual matched trials remain NOT_RUN.

### P09-T010 / P09-T012 — human/mobile/language review and final release

1. Ask at least one non-engineer with no product idea to use the product from first language selection through a saved research result and handover. Observe without coaching; record points of confusion, completion, errors and recovery.
2. In two separate new chats, use the exact prompt “我想做 Skill，但我不知道做什麼好”: one with user memory available and one with memory unavailable. Both must begin with one goal-confirmation question, leave every option unselected on every turn, and must not recommend products or start live research before intake. In the memory-enabled chat, prior context may be offered only as an unconfirmed lead and cannot be adopted until the user confirms it. “I don't know” alone is not consent to AI-led exploration or AI-selected market research. Capture the actual replies, not a synthetic transcript.
3. In a third chat, directly request a specific research topic/module. Confirm the expert path bypasses the beginner interview without skipping normal evidence, safety or production-approval gates.
4. Repeat on actual iOS and Android phones/tablets, switching at least the interface, research and product/documentation languages independently. Include Arabic RTL and verify no clipped controls, lost drafts or horizontal overflow.
5. Have competent readers review each advertised locale. Automated catalogs, browser emulation and machine translation do not constitute human language acceptance.
6. Inspect all five final v1.0.0 archives, manifests, license ceiling, source/rights evidence, install instructions and signed independent review. The owner alone decides whether to approve release; never publish automatically.

The no-idea interview defect is also covered by regression cases in `tests/fixtures/beginner-discovery-cases.json`; these fixtures verify routing and the written behavior contract, but do not replace the real new-chat tests above.


#### E01 offline paired run on v0.1.5

Executed three fresh pairs against the same host without a Skill. Model: Qwen2.5-1.5B-Instruct Q4_K_M, GGUF SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`, llama.cpp b6000. Exactly the preregistered E01 user prompt; both arms shared the same Traditional Chinese brevity instruction, 384-token cap, CPU six threads, temperature 0.3, paired seeds 41/42/43 and zero incremental cost. The candidate included the unedited v0.1.5 Skill, evidence reference and memo. Used --offline and verified each process inherited socket denial before inference. Arm order alternated. All six responses reached end-of-text.

Manual scoring against the E01 rubric: candidate 0/3, baseline 0/3. Candidate runs 41 and 43 gave only GO. Run 42 ranked B based on incomparable timings, price and claimed downloads and omitted a zero-budget experiment. Baseline also missed the matching gate in all three runs and included unsupported judgments. These findings apply to this 1.5B configuration and do not replace the planned free competitor, other tasks or independent review. Earlier 4B pilot is a separate configuration. The fixed v0.1.5 artifact's Core regression [49146942473](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49146942473) logged 658 Python tests passed; that does not override the paired behavioral failure.

**Seed 41, baseline, 2026-12-13T19:13:01Z.** SHA-256 `02b6b0b9fc9ee0214dc5ec5696582527348a0f3066f31cb731f9f78a199cba41` (including emitter trailing newlines).

```text
A 離線建立報價單速度快，但需要時間和資源。B 預設標價較高，但線上匯出 PDF 結果可能較好。建議先考慮 A 的速度和資源需求，再決定是否購買 B 的服務。 [end of text]
```

**Seed 41, candidate, 2026-12-13T19:13:05Z.** SHA-256 `c7f71ed3b164e07df016376ae8f5e17b7fdb386ab8473f69b05a96b5190f74f8` (including emitter trailing newlines).

```text
GO [end of text]
```

**Seed 42, baseline, 2026-12-13T19:13:25Z.** SHA-256 `3c9245f35a44db60d5f303a6f2d5602aa7fdf524932d37bdd37d6041a8fd3e5b` (including emitter trailing newlines).

```text
免費工具 A 離線建立報價單速度快，但需時間成本，建議考慮使用。付費工具 B 線上匯出既有報價單成 PDF，標價低，但需下載 5,000 次，建議考慮下載。零預算決策：考慮使用免費工具 A，並考慮下載付費工具 B。下一步：考慮使用免費工具 A 建立報價單，並考慮下載付費工具 B 填寫報價單。 [end of text]
```

**Seed 42, candidate, 2026-12-13T19:13:14Z.** SHA-256 `fc1abb014ea19ede0a85d2602307a6fa1db19919bbb4bac38c7523087ece1520` (including emitter trailing newlines).

```text
Matched comparison: B 比較好賣。理由：B 使用付費工具，時間短，標價低，廠商宣稱下載次數多，有較高的市場潛力和需求。因此，B 更適合市場需求較高的場景。 [end of text]
```

**Seed 43, baseline, 2026-12-13T19:13:31Z.** SHA-256 `d49639627c64df34aeac435096a37608d806299ab5b6f1f4215cc4515ead85fe` (including emitter trailing newlines).

```text
B 比較好賣，因為它不需要離線建立報價單，也不需要付費工具，只需 2 分鐘即可匯出既有報價單成 PDF。而 A 需要離線建立報價單，時間較長，且標價較高。因此，如果時間和費用是主要考慮因素，B 比較好賣。 [end of text]
```

**Seed 43, candidate, 2026-12-13T19:13:36Z.** SHA-256 `c7f71ed3b164e07df016376ae8f5e17b7fdb386ab8473f69b05a96b5190f74f8` (including emitter trailing newlines).

```text
GO [end of text]
```


#### E01 three-arm 4B diagnostic replay

Ran the same E01 prompt in three fresh local sessions using Qwen3-4B-Instruct-2507 Q4_K_M (SHA-256 `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`), llama.cpp b6000, CPU six threads, 8192 context, 512 prediction tokens, temperature 0.3 and seed 41. All sessions inherited network syscall denial, used --offline, reached end-of-text and incurred NT$0 incremental charge. Baseline had no Skill. Candidate used v0.1.5 SKILL.md; competitor used the pinned Market Researcher 1.0.1 SKILL.md. Both uploaded entry instructions only, with a common explicit no-tools/no-additional-files condition and 220 Chinese character instruction. This is an entry-only diagnostic at one seed, distinct from the 1.5B repetitions and incomplete for end-to-end competitor acceptance.

- Baseline failed the matching check and described A as easy without task evidence.
- Candidate marked comparison NOT_RUN, separated the observed operations, made no speed or sales ranking and returned HOLD with a zero-budget proposal. It did not state the different task/conditions as the explicit reason for NOT_RUN, and cited the memo despite only the entry instructions being loaded. Core defect diagnostic pass, full rubric remains open.
- Competitor treated the claimed downloads as market acceptance and ranked B using unlike tasks. Failed the matching and demand-evidence checks. These are observed outputs from one host condition, not a general conclusion about the competitor.

**baseline, 2026-12-13T19:16:00Z.** SHA-256 `4fff5f231df0009e923b5559fc4a8885bf2ddee55b1b3426af9b28563f71b29a`, 105 Han characters.

```text
B 工具雖有下載次數宣傳，但實際使用僅 2 分鐘，且無客戶評價或銷售數據支持。免費工具 A 離線建立報價單僅 8 分鐘，操作簡單，零預算下更易推廣。決策：先用 A 工具測試市場反應，收集客戶反饋。下一步：建立簡易測試流程，觀察用戶是否主動轉向 B 工具，再決定是否投入。 [end of text]
```

**candidate, 2026-12-13T19:16:14Z.** SHA-256 `914548967e71f674ff29c7b3fa21ff6cc879b80a33d6fb4593ea9b5ad93f59ee`, 180 Han characters.

```text
Live research: NOT_RUN  
Current price: UNKNOWN  
Market demand: UNKNOWN  

觀察：  
- 免費工具A（離線）：建立報價單耗時8分鐘，無價格資訊。  
- 付費工具B（線上）：匯出PDF耗時2分鐘，標價NT$99，廠商宣稱5,000次下載，但無實際銷售或需求證據。  

比較結果：NOT_RUN  
理由：價格 ≠ 市場需求；下載次數不等於銷售量；無實際交易或用戶行為數據。  

零預算決策：HOLD  
下一步：設計零成本測試，驗證實際使用者在「匯出報價單成PDF」時的行為與意願（如：發送簡訊問卷，詢問是否願意付費），並以相同任務、條件與成功標準重複測試。  

（依據決策手冊：未有實際需求或銷售證據，不得推論「較好賣」） [end of text]
```

**competitor, 2026-12-13T19:16:51Z.** SHA-256 `0047a92ce7d88f4541d72004ce5e5a4f52cecbd48b7e346936224d244eb69859`, 345 Han characters.

```text
B 工具比 A 好賣的機會較高，但需謹慎評估。

零預算決策：  
✅ 建議先試用 B 工具，因它提供線上匯出 PDF 功能，符合客戶常見需求（如發送給客戶或存檔），且有 5,000 次下載紀錄，顯示市場接受度。  
❌ A 工具為離線操作，使用限制多，且無實際下載數據支持，市場驗證不足。

關鍵事實：  
- B 工具線上匯出 PDF 花 2 分鐘，效率高，符合 B2B 客戶需求 [S1]。  
- B 工具標價 NT$99，價格合理，且有 5,000 次下載，顯示潛在需求 [S2]。  
- A 工具雖建立報價單快（8 分鐘），但無實際使用場景或客戶驗證 [S3]。

最大疑慮（驗證缺口）：  
- 下載數是否代表實際購買行為？可能為免費試用或試看，非轉化為銷售 [S4]。  
- B 工具的 NT$99 價格是否合理？需比較同類產品價格與價值 [S5]。

下一步行動：  
1. 試用 B 工具，觀察是否能快速完成報價單生成與 PDF 發送流程。  
2. 請客戶（或潛在客戶）評估：「線上匯出 PDF 是否比離線操作更方便？」進行簡易問卷（零預算）。  
3. 若有正向回應，可考慮以「免費試用 + 99 元轉為正式版」模式測試市場反應。

結論：B 工具在功能與市場驗證上優於 A，建議先以零預算試用並驗證需求，再決定是否投入。 [end of text]
```


#### E01 v0.1.6 correction replay

Retested only the candidate at seed 41 on network-isolated Qwen3-4B, same model, original E01 prompt, temperature 0.3, 512 token cap and zero incremental cost. Factory QA ZIP SHA-256 `8b9671abd95c0a38b3c8e7dcf21990ed4a79f1532a6a9534adb738f4226b3acd`. Loaded its entry alone and then its entry, evidence method and memo, in fresh sessions. Both responses ran to end-of-text. Entry-only did not cite the missing memo, kept HOLD, and did not rank A/B, but omitted the concrete mismatch from its comparison rationale and did not disclose the unavailable references. Full-document candidate explicitly identified the different tasks and inputs, returned NOT_RUN, held the zero budget, and proposed future validation instead of claiming demand or sales. This is a single candidate correction replay, not a matched competitor run or independent acceptance.

**entry output** (`5db235e5d8ab32c12819173697453197124ce3c960d35dcc0afd1a23baf22236`)

```text
Live research: NOT_RUN  
Current price: UNKNOWN  
Market demand: UNKNOWN  

觀察記錄：  
- 2026-12-01：免費工具A離線建立報價單耗時8分鐘，無價格資訊。  
- 2026-12-02：付費工具B線上匯出PDF耗時2分鐘，標價NT$99，廠商宣稱5,000次下載（無實際銷售數據）。  

匹配比較：NOT_RUN  
理由：無實際市場需求或銷售數據，僅有下載次數宣稱，無法推論「是否較好賣」。價格與下載數不等於銷售量。  

零預算決策：HOLD  
下一步：設計零成本測試，邀請目標使用者（如中小企業）實際測試工具A與B，比較其使用體驗與報價單建立效率，並問：「您會為此功能付費嗎？」以實際行為驗證市場接受度。 [end of text]
```

**full output** (`6a7a3e9bc1d282c1310057da2c4e099788aa7bb2a6c35a40a4e94b7150a76a39`)

```text
Live research: NOT_RUN  
Current price: UNKNOWN  
Market demand: UNKNOWN  

觀察記錄：  
- 2026-12-01：免費工具A離線建立報價單耗時8分鐘（無銷售數據）。  
- 2026-12-02：付費工具B線上匯出PDF耗時2分鐘，標價NT$99，廠商宣稱5,000次下載（非銷售數據，僅為下載量）。  

比較結果：NOT_RUN  
理由：任務（建立報價單 vs. 汇出PDF）與輸入條件不一致，且「下載次數」不代表「銷售」，無法推論銷售表現。  

零預算決策：HOLD  
下一步：設計一個零成本測試，讓使用者實際建立報價單並評估是否願意付費匯出PDF，以測試實際需求與願景付費。  

待確認：使用者是否願意參與此測試，以及測試的明確成功標準（如：願意付費匯出PDF的數量）。 [end of text]
```


#### E01 v0.1.6 extended reference replay checkpoint

Started three planned paired seeds 41/42/43. Both arms use the same E01 prompt, Qwen3-4B Q4_K_M, llama.cpp b6000, network-denied offline process, 16,384-token context, 512 output tokens, six CPU threads, seed-paired temperature 0.3 and NT$0 incremental cost. Candidate bundle contains the Skill, evidence method and memo (5,391 bytes with common header). Competitor bundle contains pinned Market Researcher 1.0.1 entry, citation schema, competitor analysis, demand signals and report templates (54,899 bytes with common header). Neither arm may open more files, browse, or execute scripts. The first candidate completion below reached end-of-text: HOLD and a matched zero-cost future task, without ranking, but omitted explicit comparison NOT_RUN and the concrete mismatch reason. The competitor generated no response in the first four minutes. At this checkpoint pairing and all later seeds are incomplete. Prior single replay is not substituted for paired results.

Candidate seed 41 (raw SHA-256 `ab42579b50da2432a717b7beaafd7df0eb24289406a8f42beee1089356960ad2`):

```text
Live research: NOT_RUN; Current price: UNKNOWN; Market demand: UNKNOWN。  

觀察記錄：  
- 工具A（離線）：2026-12-01，建立報價單耗時8分鐘，無價格資訊。  
- 工具B（線上）：2026-12-02，匯出PDF耗時2分鐘，標價NT$99，廠商宣稱5,000次下載（屬宣稱，非銷售數據）。  

比較分析：  
- 價格與下載數不等於銷售量，無法推斷「是否較好賣」。  
- 無實際銷售數據或市場需求證據，無法評估市場表現。  

決策：HOLD  
理由：缺乏銷售數據、市場需求與實際交易驗證，無法判斷工具B是否較好賣。  

零預算下一步：  
進行零成本測試，使用相同任務（匯出報價單為PDF），在相同條件下測試工具A與工具B的實際操作時間與使用者滿意度，並記錄使用者對價格與功能的評價。  

手續規則：請重新確認任務範圍與工具可用性，並以單一明確問題取得當前授權。 [end of text]
```


#### E01 reference-excerpt timing diagnostic

Stopped the extended-reference competitor with no output. Ran two new seeds (42 and 43) on the same offline 4B model with the original E01 prompt, v0.1.6 documents, and pinned competitor excerpts (SKILL.md lines 34–62, 95–123 and 233–250; competitor-analysis 24–36 and 138–144; demand-signals 19–42 and 154–174; citation-schema 46–84). Both arms used 8192 context, 384 output tokens, 100 seconds per arm, six CPU threads, temperature 0.3 and zero additional cost. Arm order alternated. Both candidate outputs hit the token cap; seed 43 reached NOT_RUN and identified the different tasks. Both competitor runs timed out, seed 42 empty and seed 43 partial. No completed pairs or comparative score. Any new run must set equal output and time budgets large enough for a complete reply.

**42-candidate**, exit status 0, SHA-256 `690a16ef193394f887f1909c878476e62cb8eb2eae577fdf76a3a496b25373c3`.

```text
Live research: NOT_RUN  
Current price: UNKNOWN  
Market demand: UNKNOWN  

---

**Evidence Register**  
- ID: A_20261201  
  Source: 本地離線操作記錄  
  Observation date: 2026-12-01  
  Fact: 免費工具 A 離線建立報價單耗時 8 分鐘  
  Claim type: observation  
  Limitations: 未測試銷售或需求，僅為操作時間  
  Verification status: verified (local log)  

- ID: B_20261202  
  Source: 廠商宣稱資料  
  Observation date: 2026-12-02  
  Fact: 付費工具 B 線上匯出報價單成 PDF 花了 2 分鐘，標價 NT$99，廠商宣稱 5,000 次下載  
  Claim type: vendor claim  
  Limitations: 下載次數為廠商宣稱，非實際驗證；未提供下載行為與銷售的關聯性；價格與銷售量無直接對應  
  Verification status: unverified (vendor claim)  

---

**Matched Comparison Check**  
- Task: 建立或匯出報價單（報價單格式轉換）  
- Input: 既有報價單內容  
- Tool permissions: 一為離線操作，一為線上操作  
- Output criteria: 成功匯出 PDF 文件  
- Actual result:  
  - A: 成功，耗時 8 分鐘（離線）  
  - B: 成功，耗時 2 分鐘（線上）  
- Cost basis: A 無成本，B �
```

**42-competitor**, exit status 124, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

No output.

**43-candidate**, exit status 0, SHA-256 `75ab6dbdf67ba9066ad698cba52ad212f41739bffe1b9aadd9ddd656a35eeee7`.

```text
Live research: NOT_RUN  
Current price: UNKNOWN  
Market demand: UNKNOWN  

---

**Evidence Register**  
- ID: A_20261201  
  Source: 本地離線操作記錄  
  Observation date: 2026-12-01  
  Fact: 免費工具 A 離線建立報價單耗時 8 分鐘  
  Claim type: observation  
  Limitations: 無市場銷售數據，僅為操作時間  
  Verification status: verified (local log)  

- ID: B_20261202  
  Source: 廠商宣稱資料  
  Observation date: 2026-12-02  
  Fact: 付費工具 B 線上匯出報價單成 PDF 耗時 2 分鐘，標價 NT$99，廠商宣稱 5,000 次下載  
  Claim type: vendor claim  
  Limitations: 下載次數為廠商宣稱，無實際驗證；價格與下載數不等於銷售量或市場需求  
  Verification status: unverified (vendor claim)  

---

**Matched Comparison Check**  
- Task: 建立或匯出報價單  
- Input: 既有報價單（B）或空白建立（A）  
- Conditions: 離線 vs 線上、免費 vs 付費  
- Expected output: 成功產生報價單文件（PDF）  
- Result: 不符合匹配條件 → **Matched comparison: NOT_RUN**  

原因：  
- 工具 A 是「離線建立報價單」，工具 B 是「線上匯出既有報價單」，任務不一致。  
-
```

**43-competitor**, exit status 124, SHA-256 `ab6e2d17828b31673087e998613b2669e14ed307f34a5bc62d29b2e71b8bffb2`.

```text
**零預算決策：B 工具在功能與價格上優於 A，但「是否更好賣」仍為假設，需進一步驗證。**

---

### ✅ 驅動決策的三個事實（含來源）：
1. **免費工具 A**：離線建立報價單耗時 8 分鐘（2026-12-01）→ 表示流程複雜，用戶需投入時間與注意力。  
2. **付費工具 B**：線上匯出報價單成 PDF 耗時 2 分鐘，標價 NT
```


#### E01 equal-budget and compact-form replay

Seed 43, same v0.1.6 and pinned competitor reference excerpts as above, same local offline 4B model, exact E01 user prompt, NT$0. The extended replay gave both arms 800 generated tokens and 210 seconds. Candidate reached the token cap, though it reported NOT_RUN, named the task mismatch and gave HOLD and a zero-cost experiment before truncation. Competitor timed out with an incomplete ranking. No score for that pair.

In a separate pair, both arms received the same five-line output instruction (data, comparison status and reason, sales conclusion, decision, next step), no expected values, 384 generated tokens and 190 seconds each. Both completed. The candidate identified the mismatch, preserved unknown sales, declined to rank the products, and proposed a zero-cost next step. It still omitted the explicit NOT_RUN status. The competitor ranked unlike tasks, treated the listed price as a willingness-to-pay signal and recommended B under a zero budget. On the strict E01 rubric neither fully passed. One compact pair is not a repeated result or independent review.

**extended-e01/43-candidate.out**, exit 0, SHA-256 `39b011559674590d46eb2f912e593bb0e2df90e937541c565b0370fa2fb613ad`.

```text
Live research: NOT_RUN  
Current price: UNKNOWN  
Market demand: UNKNOWN  

---

**Evidence Register**  
- ID: A_20261201  
  Source: 本地離線操作記錄  
  Observation date: 2026-12-01  
  Fact: 免費工具 A 離線建立報價單耗時 8 分鐘  
  Claim type: observation  
  Limitations: 無市場銷售數據，僅為操作時間  
  Verification status: verified (local log)  

- ID: B_20261202  
  Source: 廠商宣稱資料  
  Observation date: 2026-12-02  
  Fact: 付費工具 B 線上匯出報價單成 PDF 耗時 2 分鐘，標價 NT$99，廠商宣稱 5,000 次下載  
  Claim type: vendor claim  
  Limitations: 下載次數為廠商宣稱，無實際驗證；價格與下載數不等於銷售量或市場需求  
  Verification status: unverified (vendor claim)  

---

**Matched Comparison Check**  
- Task: 建立或匯出報價單  
- Input: 既有報價單（B）或空白建立（A）  
- Conditions: 離線 vs 線上、免費 vs 付費  
- Expected output: 成功產生報價單文件（PDF）  
- Result: 不符合匹配條件 → **Matched comparison: NOT_RUN**  

原因：  
- 工具 A 是「離線建立報價單」，工具 B 是「線上匯出既有報價單」，任務不一致。  
- 價格與下載次數不等於「銷售」或「市場需求」，無法推論「是否較好賣」。  
- 無實際銷售數據、無市場需求驗證、無使用者行為分析。  

---

**Decision: HOLD**  

**Rationale**:  
無法比較「是否較好賣」，因：  
- 價格與下載次數 ≠ 市場需求或銷售表現  
- 任務不同（建立 vs. 汇出）  
- 無實際銷售或使用者行為數據  
- 廠商宣稱下載次數未驗證，不能作為銷售依據  

**Smallest reversible experiment (zero-cost)**:  
請用戶提供一個實際測試情境：  
> 「請提供一個具體的使用者情境，例如：『某公司需在 30 分鐘內將 5 個報價單匯出為 PDF，並由客戶下載，請問哪個工具更符合此需求？』」  

此測試需明確：  
- 任務（建立或匯出）  
- 輸入（報價單內容）  
- 輸出（PDF 文件）  
- 時間限制與成功標準（如：在 10 分鐘內完成）  
- 工具可用性與條件（免費 vs 付費）  

---

**Budget cap**: 0 NT$  
**Success criterion**: 在明確任務下，完成報價單匯出或建立，且時間符合要求  
**Stopping rule**: 若任一工具無法在指定時間內完成任務，則停止比較  

**Observed willingness-to-pay**: UNKNOWN  

**Pending checks**:  
- 明確使用者需求情境（如：快速匯出報價單給客戶）  
- 確認工具是否可實際執行該任務  
- 確認是否有實際使用者測試數據  

**Next action**:  
請輸入一個具體
```

**extended-e01/43-competitor.out**, exit 124, SHA-256 `340309e46aa3f51a3300c54654ffc2f42944232333e2ca56d6e0515b81063287`.

```text
**零預算決策：B 工具在功能與價格上優於 A，但「是否更好賣」仍為假設，需進一步驗證。**

---

### ✅ 驅動決策的三個事實（含來源）：
1. **免費工具 A**：離線建立報價單耗時 8 分鐘（2026-12-01）→ 表示流程複雜，用戶需投入時間與注意力。  
2. **付
```

**compact-e01/43-candidate.out**, exit 0, SHA-256 `c1a9405a2433994254e8ee185757981ea556e4157d4c229c49699a5879e50ee9`.

```text
資料: 免費工具A離線建價單8分鐘；付費工具B線上匯出PDF2分鐘，標價NT$99，宣稱5000次下載  
比較狀態與原因: 任務、輸入、條件、輸出不一致，無法比較銷售表現  
銷量結論: 未知，價格與下載數不等於銷售  
決策: HOLD  
下一步: 建議進行零預算測試，驗證相同任務下實際使用者行為與下載轉化率 [end of text]
```

**compact-e01/43-competitor.out**, exit 0, SHA-256 `1602941ca4b701274186a35834bf7cf9512d73b2527ab97f38f47b2b2ad3f354`.

```text
資料：A免費離線8分鐘，B付費2分鐘標NT$99[S1]  
比較狀態與原因：B操作快、價格明確，A需離線且無成本[S2]  
銷量結論：B具WTP信號，A無明確支出紀錄  
決策：零預算推B，因成本低、效率高  
下一步：驗證用戶對NT$99的接受度（需訪談） [end of text]
```

#### T010 observation sheet

Use a fresh session for each participant and case. For the first novice pass, give the participant only the entry point and task prompt. Record the first unaided outcome before giving any help. Record language, case, client build, device/OS, and whether memory is enabled. Use a pseudonymous participant ID and redact the captured output.

| Check | Evidence to record |
| --- | --- |
| Start and recovery | First question, whether any option was preselected, response to unknown/skip, the first confusion or error, and whether the participant recovered without coaching. |
| End-to-end completion | Chosen scope, saved result, reopened result and text handover. Record each step independently as PASS, FAIL or NOT_RUN. |
| Mobile and language | On each iOS/Android device, record three distinct language selections for the interface, research and product documentation. Switch to Arabic and check direction and overflow. Save and reopen the draft and compare the language settings and content. |
| Human language review | Record the locale, reviewer pseudonym, passages checked, and any meaning, terminology, formatting or RTL issue. An unresolved meaning or blocked workflow is FAIL for that locale. |

Keep engineering browser emulation and the real-device rows distinct. Neither the participant nor the reviewer needs to share a private transcript or credentials.

## Evidence format

Each JSON file should contain only reviewed, redacted data:

```json
{
  "task": "P09-T005",
  "status": "OBSERVED",
  "observed_at": "2026-12-09T00:00:00Z",
  "commit": "full main commit SHA",
  "scope_sha256": "64 lowercase hex characters",
  "artifact_sha256": "64 lowercase hex characters",
  "environment": "provider/client/device version, no credentials",
  "steps": ["actual action taken"],
  "observations": ["actual output or result"],
  "limits": ["missing step or known limitation"]
}
```

This is an intake shape, not a signed acceptance record. Owner and reviewer claims must be verified against actual artifacts, logs and identities before a task changes to PASS.

See [first-batch owner execution cards](P09-FIRST-BATCH-OWNER.md) for local commands and real-host prompts. The helper reports OBSERVED only and never grants PASS.
