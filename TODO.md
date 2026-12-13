# SnowRealm Skill Product Factory — v1.0.0 工程 TODOLIST

P00–P09 固定。完整商用版，不以 MVP 為交付目標。每項穩定 ID；只有該項定義的成果經確認才勾選。編寫測試與執行測試分開。未同步或未查證的本地成果保持未勾選。每次完成記錄 commit、測試命令、證據路徑與適用版本；修改影響證據時重新開啟任務。不可用 N/A 冒充 PASS。

已勾選證據：5d62c32（產品契約與 Repo 寫入）、4a8598b（路由實作）、d4b09fa（八項測試案例原始碼，非 CI 結果）。

P00 local verification: [bootstrap evidence](docs/evidence/P00-bootstrap-local.md). T005/T008/T009 completed; remote CI and host acceptance remain pending.

P00 host setup: [local evidence](docs/evidence/P00-host-setup-local.md). T007 implemented; T006/T010 remain open for real host integration and acceptance.

手機及全球化正式規格：[MOBILE-I18N](docs/MOBILE-I18N.md)。先完成核心，後完成全面 i18n；首啟語言選擇、手機及各語言驗收為 v1.0 必要條件。不新增 Phase 或變更既有 ID。

Scoped core acceptance: [333 Python + 12 browser checks](docs/evidence/core-acceptance-batch.md). T008/T009 in P00, T003/T005 in P01, T002 in P03, T003/T004/T007 in P05 passed their core implementation criteria. P04/P09 actual host and commercial release gates remain open.

Core acceptance batch 3: [347 Python + 12 browser checks, wheel and manual host kits](docs/evidence/core-acceptance-batch-3.md). T006/T008 in P02, T001 in P03, T001 in P04, T002/T003 in P06 accepted at their scoped engineering level. [Token efficiency](docs/TOKEN-EFFICIENCY.md) is required across interfaces; actual host and commercial acceptance remain open.

## 最新工程進度總覽（每輪依固定 ID 重新計算）

**107/115（93.04%）**。P08 10/10，P09 4/12；2026-12-12 套件工程回歸原 Phase，另重開七項；依本日套件化補充重新開啟 T001/T002/T011，原 107/115 為歷史證據範圍；固定 115 個 Task ID 不變。最新整輪驗收證據：[P09 2026-12-10 closeout](docs/evidence/P09-20261210-round.md)。精確 `main` commit `40963e0` 的 Core regression [48270420963](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48270420963)、locked runtime 六組 [48270421108](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48270421108)、三平台 native CLI [48270421068](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48270421068)、Gemini discovery QA [48270421139](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48270421139)、Codex discovery QA [48270421225](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48270421225) 均成功。本機完整 regression 636 passed / 5 skipped；公開樹掃描、compileall、菜鳥/專業 CLI 路徑及離線研究降級通過。Community/Creator/Professional 三版當前建置均為 `v0.2 DEVELOPMENT`，不得販售或稱為正式包。真實 AI host/私人帳號、正式金鑰、合法商用權利、獨立評審、真實商品、手機與多語真人驗收及最終發行批准仍留 P09。歷史 P08/P09 證據：[P08 lifecycle](docs/evidence/P08-lifecycle-closeout.md)、[P09 engineering acceptance](docs/evidence/P09-engineering-acceptance.md)。

## 2026-12-10 P09 一輪工程驗收

以遠端 `main` 精確 commit `40963e064ce8adabbf73fdc535a19eadc9309ac8` 驗收。完整本機 regression 636 passed / 5 skipped；公開樹 243 檔掃描零 findings；compileall PASS；實際 CLI 子程序確認無構想先進 `DISCOVERY_INTERVIEW/GOAL`、專家指定研究直達 `market-research`、兩者均未授權商品製作或自動執行；離線研究正確回報 `BLOCKED_LIVE_RESEARCH`。同一 commit 的 Core regression、六組 locked install、三平台 native build、Gemini discovery QA、Codex discovery QA 全數 SUCCESS。產出 Community/Creator/Professional 三個目前 `v0.2 DEVELOPMENT` ZIP，manifest 均 `release_authorized=false`。本機瀏覽器 smoke 缺 Chromium binary 而未跑；該 commit 的 CI 已完成 Chromium browser regression。詳見上述 round evidence。沒有新增或關閉 Task ID；正式進度仍 107/115、P09 4/12。

2026-12-09 Owner 新增 P09-T010 實際使用缺陷：ZIP 首輪新手探索直接以既有記憶推薦三個方向，未訪談或確認目標/能力/資源。已修正 Skill gate、P04 first-run 與 P05 opportunity workflow；no-idea `native-turn` 停在 `DISCOVERY_INTERVIEW`，記憶標為未確認、首問 GOAL、研究 gate 關閉；未回答欄位不再偽標 SKIPPED。真實 ChatGPT 重測發現無記憶回覆會預選 AI 自主探索，後續市場題也預選 AI 代查市場；已修正為每輪均不預選，未知不等於委託。新增無記憶菜鳥個人自用分支：明確區分販售/自用/學習；自用只追問個人問題與功能、使用者、資源；未另行要求不啟動市場/競品/定價研究或商品候選，也不授權製作。新實機對話由語言確認、目的確認、回答「不知道」、提供零散生活需求、選「只給自己使用」和零預算，逐題動態訪談通過；AI 記錄個人自用且未啟動市場研究/商品製作。新增 P09-T010 fixture/契約測試。新版完整包實際上傳 Temporary chat：自用需求訪談、未知偏好說明、三種互動方式試用、功能偏好及儲存限制均觀察通過，未開始商品製作。精確 ZIP 雜湊及實測細節見 [P09-T010 browser retest](docs/evidence/P09-T010-browser-retest.md)。固定 115 IDs 不變，P09-T010 尚未整項結案（記憶版自用、手機/平板、多語真人、端到端任務等仍待驗），進度 107/115、P09 4/12 不變。本機完整 regression 633 tests OK、5 skipped；targeted discovery/host package/delivery 25 tests PASS。Ruff 本機未安裝。

2026-12-09 後續兩種記憶模式的精確包實測：`SnowRealm-Skill-Factory-P09-personal-use-inference-fix-DEVELOPMENT.zip`（SHA-256 `3f185164b4103b595ca6f47ebd1de80d513c5ce2d2825ea256098029344223ae`）。普通對話明確禁止使用記憶，完成 6/6 自用需求訪談並停在評估授權；Temporary chat 完成 8 題自用探索、正確保留未知工具、明示未確認提醒/分類/長期保存，提案與模擬明確標記，並在方向確認/授權前停下。兩個瀏覽器子案例 PASS；不代表 P09-T010 整體通過，T010 保持未勾選，手機/平板、完整交付端到端及多語真人審閱仍 NOT_RUN。詳見同一份 browser retest evidence。不得以這兩段單對話驗收替代整體人機、語言與設備驗收。

2026-12-09 Community 免費版實際新手路徑：[P09 Community live trial](docs/evidence/P09-community-live-trial.md)。使用確切 Community DEVELOPMENT ZIP、Temporary chat、無記憶新手提示，逐題完成販售目標/未知跳過/零預算/零專長確認、研究範圍批准與候選市場研究。宿主是 ChatGPT Plus，因此 ChatGPT Free 帳戶的網搜額度和效果仍 NOT_RUN。實際 Community CLI 只授予 route/init/status/doctor/validate；`blueprint-apply`、`delivery-package` 回 `FORBIDDEN`，不能正式 scaffold 或產生 buyer ZIP。未新增或關閉任何固定 Task ID，T007/T008 維持 blocked、P09-T010 維持整體開放，107/115（93.04%）不變。

2026-12-09 接管於 `a10420d` 後發現該 commit 的 Core CI `48140116646` 在 Python 回歸開始前，被公開樹稽核拒絕兩個新增的 `tools/` 檔案；前兩個相鄰 commit 也在同一 gate 失敗。修正提交 `bbfb6f1` 以單一路徑 allowlist 明確審查 owner inventory 工具，補上 symlink/non-regular/root-directory 與 allowlist 負向測試。其 GitHub Core regression [48144098781](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48144098781) 完整成功：625 tests、Chromium browser regression、公開樹審查、compileall、Ruff、固定 HTTPS fixture、MCP stdio 及公開 GitHub metadata probes 均通過。該 run 後又加上跨平台 symlink race 防護；當前工作樹 targeted inventory/audit 測試 13 項通過，完整最終版本 run 待新 commit。修正前本機完整 regression 625 項通過、5 項因無顯示器 skipped。無新固定 ID 勾選，正式進度仍 106/115。當時鎖定安裝矩陣與原生 CLI build 尚 queued；本輪尚未取得最終三平台結果。

Market Intelligence Pro 的首次公開來源掃描保存在 [P09 market scan](docs/evidence/P09-market-intelligence-pro-scan.md)。Factory CLI `discovery-start` 實際回傳 `BLOCKED_LIVE_RESEARCH`，community 也不含 discover/scaffold entitlement；已連接的網路研究工具取得的來源已分開如實記錄，未偽稱 Factory 已驗證或生成商品。`commercial-report`、scope approval、product write 及商品 ZIP 尚未執行；正式 Owner issuer key 不在此環境，依授權文件不得在共用 AI 執行環境生成。P09-T007/T008 保持未勾。獨立指標工具因與 `opportunity.py`/`discovery.py` 現行分類及證據閘門重複且未整合，已移除；不以重複實作充當 Pro 商品功能。Owner 集中驗收操作見 [P09 owner runbook](docs/P09-OWNER-ACCEPTANCE.md)。五版 `v0.2 DEVELOPMENT` ZIP 僅供工程測試，校驗證據見 [P09 development editions](docs/evidence/P09-development-edition-candidates.md)；並非 v1.0.0 RC 或商用包。

| Phase | 工程 | 已完成／總數 | 完成率 |
|---|---|---:|---:|
| P00 | 通用啟動 | 10/10 | 100.00% |
| P01 | 共用核心 | 14/14 | 100.00% |
| P02 | 跨 AI 交接 | 11/11 | 100.00% |
| P03 | 多介面 | 13/13 | 100.00% |
| P04 | 宿主適配 | 11/11 | 100.00% |
| P05 | 商機探索 | 11/11 | 100.00% |
| P06 | 商品生產 | 11/11 | 100.00% |
| P07 | 品質實驗室 | 12/12 | 100.00% |
| P08 | 商業交付 | 10/10 | 100.00% |
| P09 | 正式商用驗收 | 3/12 | 25.00% |

不設定每輪完成項目數。每次接手後持續完成所有可自主執行的相依工作，再依真實外部阻塞停留；保留固定 ID 與原驗收標準，不把未執行工作或 Owner 專屬驗收改標 PASS。每次更新全部 Phase 完成率、受影響 Phase 的逐項 ID、測試證據、HANDOVER。外部阻塞記錄後繼續獨立項；Owner 專屬操作集中 P09。

## Owner 補充規格（固定 115 ID）

2026-12-08：[產品定位、獨立模組及零專長能力補足](docs/PRODUCT-MODULES.md) 為現有工程驗收補充。工程 Phase 不是使用者強制操作順序；各獨立目的可結束、保存、續研究或換模組，不自動生產。P01-T004 新增 13 個共用 advisory 模組路由及回歸，保留既有授權；P00 低能力引導可無構想開始，不重做。P03 完整介面、P05 市場反向探索/候選能力需求矩陣/缺口補足及報告、P06 知識工程與實作學習、P07 能力缺口驗證/專業風險、P08 獨立交付及販售平台研究、P09 真實使用者驗收沿用原 ID。全部八類零專長/能力邊界及五類獨立操作情境見規格驗收矩陣。只記錄行銷定位，不開始行銷素材或網站。新增路由不是完整模組執行；未驗收的服務仍未勾選。

## 工程驗收與 Owner 最終驗收分流

Owner 於 2026-12-08 明確決定：凡需要本人親自測試、使用私人帳號、設備、購買訂閱、提供真實權限或作出最終人工批准的驗收，統一集中至 P09。P00–P08 由開發方先完成程式、文件、安裝包、測試案例、自動化回歸及可用環境的實測，不得因等待 Owner 而停下可自行完成的工程。不提前要求 Owner 測試；必須由 Owner 決策才能繼續的重大安全、費用或授權問題照常列 BLOCKED，不可代替批准。可用宿主的實測與能自行完成的真實研究不可延後；缺少外部宿主、獨立評審或環境時記錄限制、實際未執行項目、可重現步驟與 P09 對應 ID。模擬測試不得宣稱真實環境 PASS。若前置工程驗收完成且原本僅剩已轉列的 Owner 操作，可勾選前置項目並附實測證據及 P09 引用；本次重排不自動勾選任何項目。維持原 115 個 ID、十個 Phase 及完整 v1.0 發行標準，不重複計數或取消任何必要驗收。P09 不得在尚有必要工程或真實驗收未完成時標記完成。

P00 language-first and low-capability engineering acceptance: [420 Python + 13 browser groups](docs/evidence/P00-engineering-closeout.md). T007/T010 accepted at scoped engineering level; T006 remains open for actual host adapter operations. Owner real host/novice/mobile acceptance is retained in P09-T004/T005/T010/T012. Full i18n remains a v1.0 requirement.

P00-T006 public HTTPS CLI binding: [local 448 tests + 13 Chromium groups](docs/evidence/P00-network-binding.md). Explicit network opt-in; fixed fixture and digest; local live result UNKNOWN, remaining host bindings open. No extra checkbox completed.

P00 trusted host bindings: [453 Python + 14 real Chromium groups](docs/evidence/P00-host-bindings.md). Previous main CI verified pinned HTTPS (run 48010191360); current local browser verified synthetic ZIP transfer and readback; private GitHub metadata never promotes write access. MCP external and actual AI host integrations remain open. No checkbox added.

P00-T006 accepted (engineering): [actual live MCP stdio, GitHub metadata and full CI](docs/evidence/P00-live-closeout.md). Pinned HTTPS and Chromium ZIP transfer verified; actual MCP SDK session ping verified; public GitHub metadata read verified and unsafe destination rejected. Third-party host installations remain P04 and private/Owner account-device acceptance P09-T004/T005. P00 complete.

## P00 | Universal Bootstrap

- [x] P00-T001 建立 Repository 並確認讀寫權限
- [x] P00-T002 建立產品契約及禁止虛報規則
- [x] P00-T003 實作四種能力狀態及環境路由函式
- [x] P00-T004 編寫八項環境路由測試案例（執行驗收另列）
- [x] P00-T005 OS、Python、Shell、檔案讀寫探測
- [x] P00-T006 宿主工具、網路、下載、MCP、GitHub 權限探測：工程實作與可用環境實測；須使用 Owner 帳號或設備的驗收集中 P09-T004/T005
- [x] P00-T007 首次啟動及新手引導；首啟先載入母語語言選項；完成工程流程與各介面可執行測試，Owner 體驗驗收集中 P09-T010/T012
- [x] P00-T008 使用者偏好與 Runtime Profile 分離保存；保存已確認語言偏好
- [x] P00-T009 語言、成本、權限設定及重新探測；操作、商品、研究語言及市場分離
- [x] P00-T010 無 GitHub、無 CLI、無 Python、純對話情境工程驗收及手機純對話測試方案；Owner 實機操作集中 P09-T004/T010

P01-T008 core ledger implementation and local unit tests: [evidence](docs/evidence/P01-task-ledger-local.md). Interface integration and independent acceptance remain open in their respective tasks.

Edition and offline issuer engineering acceptance: [edition delivery, update policy and verification](docs/EDITION-DELIVERY.md). T009/T010/T012 accepted for tested shared policy, series-bound signatures and isolated encrypted owner tooling; actual production keys, paid assets, direct-entry coverage, operational custody, buyer updates and commercial acceptance remain open.

Shared job store atomic publication, cross-process locks, isolated staging and portable restore: [433-test evidence](docs/evidence/P00-P01-operation-locks.md). P01-T006 accepted for cooperating local processes; full direct-entry security remains open. P00-T006 has operation-specific adapters and fixtures but actual external bindings remain open. Generated free-account compatibility is required where feasible under PRODUCT-CONTRACT; actual plan-specific validation remains pending.

P01 interrupted-batch recovery: [440 Python + 13 Chromium groups in GitHub CI](docs/evidence/P01-recovery-ci.md). All ten overlay blobs match the recovery manifest; clean Linux Python 3.13 dependency installation and pip check succeeded. T002/T007/T011/T013/T014 remain open for their full criteria; no new IDs checked. P00-T006 remains next. Owner acceptance stays in P09.

P01-T001 initial public scope review: [base tree inventory and limited credential-pattern review](docs/evidence/P00-host-bindings.md). 150 tracked files, no credential-pattern hits or restricted file names in this checked snapshot. Original prototype reconciliation, history and full publication review remain open.

P01-T001/T014 current public snapshot and Python syntax gate: [459 Python + 14 Chromium groups](docs/evidence/P01-public-tree-gate.md). Base 152-file public archive passed scoped gate; CI integration added. Prototype reconciliation, comprehensive security/history/rights review, dependency integrity and remaining static/core acceptance stay open. No extra checkbox checked.

P01-T001/T004 accepted: [prototype reconciliation](docs/PROTOTYPE-RECONCILIATION.md) and [467 Python + 14 Chromium groups](docs/evidence/P01-prototype-routing.md). Shared advisory routing of all original modes plus REFERENCE_INTAKE; restored legacy explicit scaffold marker gate. Full execution/UI, comprehensive history/security and rights remain their existing tasks. Next P01-T002.

P01 closeout: [full regression and six-environment installation matrix](docs/evidence/P01-core-closeout.md). All five remaining P01 tasks accepted at current shared-core scope. 478 Python, 14 Chromium, selected static diagnostics, actual signed entitlement matrix and runtime hash-lock installations passed. Later native, interface, external host and commercial acceptance remain required. Next P02.

## P01 | Shared Runtime Core

- [x] P01-T001 同步既有本地原型並審查公開範圍
- [x] P01-T002 Python 套件、安裝入口及依賴鎖定
- [x] P01-T003 任務、商品、狀態、能力、證據 Schema
- [x] P01-T004 共用服務及任務模式路由（含 REFERENCE_INTAKE）
- [x] P01-T005 狀態機、暫停、恢復、取消、阻塞
- [x] P01-T006 工作區隔離、原子寫入及並行鎖定
- [x] P01-T007 統一日誌、錯誤、進度及 JSON 輸出
- [x] P01-T008 共用待辦引擎：穩定 ID、依賴、證據、驗收及勾選
- [x] P01-T009 版本功能矩陣與授權政策
- [x] P01-T010 離線簽章驗證及版本有效性
- [x] P01-T011 Core 權限閘門及防直接入口繞過
- [x] P01-T012 授權發行工具隔離與私鑰管理
- [x] P01-T013 偽造、過期、跨版本及繞過測試
- [x] P01-T014 CI、靜態分析及核心整合驗收

P02 SAHP/3 artifact implementation: [local evidence](docs/evidence/P02-artifacts-local.md), [protocol](docs/SAHP.md). T001/T003/T007 completed at core level; other acceptance gates remain open.

Checkpoint core: [local evidence](docs/evidence/P02-checkpoints-local.md). T002 complete; T009 partial, recovery forks a new job.

P02 closeout: [cross-workspace transfer, privacy, conflict rollback, permission and six-environment verification](docs/evidence/P02-closeout.md). All five remaining P02 tasks accepted for the currently available engineering environments; independent process offline import, signed entitlement checks, ZIP/text roundtrip, actual local Git isolation, actual public GitHub REST read and six installed runtimes verified. Private GitHub writes, real third-party AI accounts/device handover, and full privacy/security acceptance remain P09-T005/T008/T011; P04 retains real host integration. 490 Python and 14 browser groups. Owner supplemental requirements and 13 module routes are separately documented, not extra completed IDs. Next P03.

## P02 | Cross-Agent Portability

- [x] P02-T001 SAHP 協議及版本遷移
- [x] P02-T002 Checkpoint 與任務快照
- [x] P02-T003 交接包含原始碼、需求、決策、待辦、證據及下一步
- [x] P02-T004 本地、ZIP、文字及選用 GitHub 交接
- [x] P02-T005 敏感資訊及私有資料排除
- [x] P02-T006 安全匯入：路徑穿越、符號連結、ZIP bomb、大小、重複檔名
- [x] P02-T007 manifest 及雜湊檢查
- [x] P02-T008 匯入不自動執行及權限重新協商
- [x] P02-T009 衝突、版本差異及回滾
- [x] P02-T010 GitHub 分支隔離及權限驗證
- [x] P02-T011 跨 AI 中途交接、離線恢復及語言偏好的工程驗收與可重現測試；可用宿主須實測，Owner 帳號及手機實際交接集中 P09-T005/T008

P03 shared list/next and AI Native entry: [targeted evidence](docs/evidence/P03-native-navigation-local.md). Phone/tablet use AI Native; HTML optional, native mobile app/PWA out of required scope. T002/T008/T012 remain partial.

P03 first workbench batch: [CLI aliases, typed local forms and desktop regression](docs/evidence/P03-workbench.md). T003/T004/T005/T006/T007 accepted at shared-interface scope: 9 new tests, 499 Python, 14 Chromium groups, 6 clean install environments. Thirteen independent module selections route to 8 operation groups without creating a production job; adaptation is explicitly PLAN_ONLY, research and tests retain their evidence statuses, release remains gated. Actual domain services P05–P08, host adaptation P04, remaining native/forms/modes/JSON-YAML/ledger/i18n interface tasks and Owner P09 remain required. Tk desktop does not expose an HTTP listener; local request/path protections verified, not a complete security audit. No extra ID counted for existing product-positioning specifications.

P03 second interface batch: [Native forms, independent sessions, bounded JSON/YAML and shared ledger](docs/evidence/P03-interface-sessions.md), [interface contract](docs/INTERFACES.md). T008/T009/T010/T011/T012 accepted for implemented shared interface scope; 512 Python, 15 Chromium groups, six clean installed environments with 9 transfer + 12 headless interface tests each. The installed matrix deliberately skips one Tk test per environment; the actual Tk widget test passed in core CI. Fifteen module menus/optional question labels; natural-language free-form interpretation is host-side, not a general NLP parser. Batch uses documented restricted YAML mapping and JSON, read-only domain operations only; protected writes are individually confirmed through existing core gates. Independent session history is local and not evidence of external AI execution. Optional offline HTML displays an explicitly loaded historical ledger snapshot, not live state. Full UI translation, actual RTL/touch usability, supported third-party hosts, real market/product workflows and Owner acceptance remain T013/P04–P09. No new phase or task IDs. Next T013 then P04.

## P03 | Multi-Interface

- [x] P03-T001 CLI 套件及 srf／snowrealm-skill-fac 入口
- [x] P03-T002 setup、doctor、env、config、init、list、status、next
- [x] P03-T003 discover、create、pause、resume、checkpoint、handover、export、import
- [x] P03-T004 validate、test、audit、adapt、build、release、report
- [x] P03-T005 本地 GUI 工作台、環境設定、任務總覽；選用 HTML 的手機 responsive 工程測試；Owner 設備操作集中 P09-T003/T010
- [x] P03-T006 GUI 商機、企劃、開發、測試、交接、發行
- [x] P03-T007 本地 GUI 安全：loopback、請求驗證及路徑權限
- [x] P03-T008 AI Native 主 Skill 及自然語言操作；母語 AI Native；可直接選擇獨立模組，不重複新手教學
- [x] P03-T009 共用表單 Schema、原生選項及文字降級（含選擇及匯入參考文件）；語言資源及文字選項；能力、興趣、素材可不知道／沒有／跳過
- [x] P03-T010 新手、專業、自主及設定檔模式；獨立模組結束、保存、繼續或換模組，不自動生產
- [x] P03-T011 JSON/YAML 批次設定及驗證
- [x] P03-T012 所有介面呈現同一待辦、證據及進度
- [x] P03-T013 介面一致性、各語言、RTL、手機易用性工程測試及新手驗收案例；真人新手與 Owner 使用體驗集中 P09-T003/T010/T012

P03-T013 closeout: [P03/P04 engineering closeout](docs/evidence/P03-P04-closeout.md). All fifteen localized primary GUI/Native/browser labels, native limitations, shared form labels, localized CLI stderr/report/guide, explicit numeric/date/currency presentation, actual Tk locale operations and language-switch preservation, browser RTL and emulated touch controls pass. Stable CLI/protocol IDs, OS dialogs, detailed technical docs and user content remain as authored; localized commercial manuals P08-T001, real linguistic/Owner/mobile acceptance P09. This supersedes prior partial browser progress and is engineering acceptance, not a claim of full commercial translation or device review.

P04 first delivery batch: T002/T003/T008/T010 accepted for engineering adaptation and package generation, not actual provider activation. Documented Codex/Claude Code local project skill directories and Claude named-folder upload structure; actual safe local placement tested; 15 hosts share files/text and capability contracts; six native layout candidates tested. ChatGPT and WorkBuddy upload layouts remain unverified candidates and T004/T005 open. Remaining platform-specific adaptation/evaluation, complete installation restrictions and actual host installation/trigger/output matrix T004–T007/T009/T011 open. Owner account/device acceptance remains P09. See [HOST-DELIVERY](docs/HOST-DELIVERY.md) and [evidence](docs/evidence/P04-host-delivery-batch.md). Next complete P03-T013 and P04 remaining items in dependency order.

## P04 | Platform Adaptation

P04 second host batch: [engineering and real Codex discovery evidence](docs/evidence/P04-host-second-batch.md), [host acceptance](docs/HOST-ACCEPTANCE.md). T006/T007/T009 accepted at documented engineering/evaluation scope. Ten project/workspace placement targets plus three upload candidates, two file/text fallback-only targets, all fifteen profile restrictions. Cursor legacy ID uses the currently documented successor path; actual legacy product compatibility not verified. Actual Codex 0.174.0 app-server discovered the skill after installation in a network-isolated QA workspace; model trigger/script/output NOT_RUN. Actual ChatGPT conversation sandbox file-kit readback and deterministic local operation succeeded; native upload still NOT_RUN. WorkBuddy and ChatGPT candidate archive/staging layouts remain unverified by provider; T004/T005/T011 remain open, actual Owner operations in P09. P03-T013 remains open; no complete localization claim. 523 Python, 16 Chromium groups, six clean runtime environments, 186-file public tree scan. No extra task IDs.

P04 third and final engineering batch supersedes the prior first/second batch open items: [P03-P04-closeout](docs/evidence/P03-P04-closeout.md), [HOST-ACCEPTANCE](docs/HOST-ACCEPTANCE.md). T004/T005 accepted for documented standard package/editor/file adaptation, not provider upload success. WorkBuddy official OpenClaw compatibility route and standard named-folder package, ChatGPT official editor plus actual file-kit run. T011 actual available-host engineering: Codex 0.174.0 explicit skill injection, synthetic loopback response transport, actual read-only command and result, denied write; Gemini 0.71.0 actual discovery, ChatGPT actual file-mode script. All 15 per-host reproduction paths and limitations recorded; other native provider accounts not accessible/tested. Real authenticated model inference, provider scanning/upload/enable, actual device tests are NOT_RUN in P09-T004/T005/T010. No full provider compatibility claim. 544 Python, 16 Chromium, six installed environments for preceding program candidate, 197-file gate zero findings. No new Phase or ID.

- [x] P04-T001 共用 Skill 規格及能力需求
- [x] P04-T002 Codex 適配
- [x] P04-T003 Claude Code／Claude 適配
- [x] P04-T004 WorkBuddy 適配
- [x] P04-T005 ChatGPT 原生及檔案模式
- [x] P04-T006 Cursor、Gemini CLI、OpenCode、CodeBuddy 適配
- [x] P04-T007 OpenClaw、Antigravity、Copilot、Cline 適配評估
- [x] P04-T008 DeepSeek 等純對話及本地模型 Agent 降級
- [x] P04-T009 平台限制、依賴及安裝文件
- [x] P04-T010 同源生成平台包及能力降級
- [x] P04-T011 可用宿主的實際安裝、觸發、腳本、輸出測試及相容性矩陣；缺少宿主的可重現測試方案與限制；Owner 帳號、iOS/Android 實機驗收集中 P09-T002/T004/T005/T010

P04/P05 research validation and host adapter: [workflow](docs/OPPORTUNITY-LAB.md), [targeted evidence](docs/evidence/P05-opportunity-local.md). T001–T007 and T010 partially implemented; real host wiring, history, economics and live research acceptance remain open.

Local research history, confirmed candidate intake and hypothetical unit economics: [evidence](docs/evidence/P05-research-pool-local.md). T006/T008/T010 and P06-T001 progressed; cross-job management and live demand validation remain open.

Cross-job normalized candidate grouping, twelve mode briefs and multi-volume economics: [batch evidence](docs/evidence/P05-portfolio-acceptance.md). T002/T006/T008 accepted at core level; actual research and demand validation remain open.

## P05 | Opportunity Lab

P05 standalone commercial research acceptance: [engineering and seven-source observed research evidence](docs/evidence/P05-commercial-dossier.md), [schema and decision contract](docs/COMMERCIAL-DOSSIER.md). T001/T005/T009/T010/T011 accepted at engineering scope. Actual public web research was performed using available conversation-host tools, then exact tested runtime processed a seven-source research-only report in the local tool environment, saved/reopened it and refused candidate selection (BLOCKED, no jobs, experiment NOT_RUN). Core does not independently fetch or verify source truth. All actual demand experiments, account/tool verification for production and first real approved product remain P09. Fifteen new Python test methods, 538 full Python tests, 16 Chromium groups, five new installed runtime jobs SUCCESS; sixth macOS job queued at acceptance. No independent professional certification, buyer demand or sales claimed. Existing raw selection route is explicitly UNASSESSED manual planning, not a commercial GO. Next P06 engineering and remaining independent P03/P04 work.

- [x] P05-T001 無構想新手探索；隱性能力可跳過、零專長市場反向探索及獨立研究報告
- [x] P05-T002 十二種探索模式：市場、痛點、競品、趨勢、能力、資產、行業、職業、組合、成本、創新、客群
- [x] P05-T003 市場來源、日期及證據管理；目標市場及研究語言
- [x] P05-T004 區分銷量、排名、評論、使用量及推估
- [x] P05-T005 免費及付費競品與需求缺口；功能差異、飽和度、付費意願與既有商品商業評估
- [x] P05-T006 候選去重、商機池及歷史
- [x] P05-T007 商機評分及未知資料處理
- [x] P05-T008 開發成本、維護、定價與可行性
- [x] P05-T009 Top 候選深度研究及低成本需求驗證；候選能力需求矩陣、能力缺口、免費 AI／零成本可行性及補足方案
- [x] P05-T010 自主選品批准及 GO/NO-GO；高風險資格、安全硬性限制及縮範圍／替代／NO-GO
- [x] P05-T011 無網路降級及可用工具的真實研究驗收；需 Owner 提供帳號、權限或親自操作的案例集中 P09-T004/T007

P06 blueprint, PRD/TODO export, versioned product artifacts and draft ZIP: [workflow](docs/PRODUCT-ENGINEERING.md), [local regression evidence](docs/evidence/P06-product-artifacts-local.md). T001/T002/T003/T006/T007 and P08-T006 progressed; no production release or independent product acceptance yet.

Approved examples and pre-artifact evidence flow: [384-test engineering evidence](docs/evidence/P06-P07-acceptance.md). P06-T008 accepted for synthetic normal/error/boundary fixtures; P07 functional output evaluation progressed, actual host execution and independent acceptance remain open.

## P06 | Product Engineering

P06 first extended product engineering acceptance: [engineering contract](docs/ENGINEERING-CONTRACT.md), [evidence](docs/evidence/P06-engineering-contract.md). T001/T004/T005/T006/T007 accepted for scope-bound PRD/amendment, architecture and nine-dimensional capability gates, source/hash/rights and readiness observations, deterministic SKILL/workflow generation, authored script/template/resource/schema inventory and independent synthetic script execution. Local actual public-document reference notes and six-case draft/SAHP QA passed; eight new engineering test methods passed in five clean installed environments. Latest Python regression and static gate completed successfully; remote Chromium install still running and macOS queued at record time. Actual local Chromium 16 groups passed on same product code 850b259; subsequent changes were test-only. Declared rights, actual tool and independent professional/semantic checks are NOT_RUN, not certified by generator. P06-T009/T010/T011 remain open for product modes, three-language/standalone operation and full end-to-end originality/transfer acceptance; no automatic commercial product/release. Legacy plans explicitly LEGACY_UNASSESSED. Next these three P06 tasks, then independently applicable P07 tasks.

P06 closeout supersedes prior open T009/T010/T011: [PRODUCT-MODES](docs/PRODUCT-MODES.md), [actual QA evidence](docs/evidence/P06-P07-structural-closeout.md). All five mode planning routes, batch fail-stop, external source inventory and same-job version baseline/delta gates, explicit three-language product prose, 27-file synthetic product, six actual standalone script cases, source-linked actual defect/retest and SAHP recovery, per-file provenance/hash comparison. Independent originality/rights/model/Owner acceptance not verified. Prior affected v1 drafts had unquoted YAML colon; immutable historical bytes retained, rebuild new version required for new static gate. Core 563 tests, 16 Chromium groups, 208-file gate. Matrix 5/6 SUCCESS; install (macos-latest, 3.12) (queued/unconfirmed); previous modes-only 13f90b eight targeted tests in six clean runtime environments SUCCESS. P06 11/11 engineering accepted.

- [x] P06-T001 商品 PRD、定位、功能及驗收規格（含既有 MD 匯入、需求追溯、衝突及變更管理）
- [x] P06-T002 按需求生成商品專屬 Phase 與完整待辦
- [x] P06-T003 先定義測試案例與預期輸出
- [x] P06-T004 Skill 架構、能力邊界及依賴設計；人類、AI、工具及法定能力邊界與缺口責任
- [x] P06-T005 專業知識查核及來源管理；可靠合法知識庫、權利、必要學習與缺口驗證
- [x] P06-T006 核心 SKILL.md 與工作流程
- [x] P06-T007 必要腳本、模板、資源及資料 Schema
- [x] P06-T008 示範資料及正常異常案例
- [x] P06-T009 Create、Batch、Convert、Upgrade、Repair 模式
- [x] P06-T010 商品獨立運行及三語資源；商品語言獨立
- [x] P06-T011 任務交接、原創性及可用環境的實際商品開發工程驗收；Owner 端完整商品操作驗收集中 P09-T007/T008

Static inspection, scope v2 and manual version-bound evidence: [workflow](docs/QUALITY-LAB.md), [local regression](docs/evidence/P07-quality-local.md). T001/T002/T009/T010 partially implemented; dynamic tests and independent acceptance open.

Paired benchmark report and read-only evidence reconciliation: [quality lab](docs/QUALITY-LAB.md). T004/T005/T010/T011 partial; live paired trials and independent acceptance remain open.

Heuristic security scanner and read-only repair diagnosis: [395-test evidence](docs/evidence/P07-security-acceptance.md). T007 accepted at scoped engineering level; complete manual/runtime security review, dependency verification, functional repair and independent acceptance remain open.

Approved-case paired benchmark and conservative readiness scoring: [406-test evidence](docs/evidence/P07-quality-score.md). T004/T005/T009/T011 progressed; real trials, independent verification and enforcement at the formal release API remain open. No additional items accepted in this batch.

Mandatory approved-case readiness at local release: [415-test evidence](docs/evidence/P07-release-gate.md). T011 accepted for tested fail-closed scoring and formal release integration; real host trials, independent acceptance and full direct-entry security remain open. HANDOVER.md must be refreshed in each development batch.

## P07 | Quality Laboratory

P07-T003/T004/T005/T010 scoped engineering acceptance: [workflow and observed evidence](docs/evidence/P07-quality-workflow-closeout.md). Three shared host-trial CLI/form operations bind approved cases, exact payloads, host route, repeated schedule, separately hashed traces and outputs; actual local fixed-script trial 20 executions and fail-closed tests. Public MIT Agent Counter pinned helper actual shared metric 8/8 for both arms, two additional candidate-only error cases; no superiority or same-model inference claim. Mandatory capability/professional-scope checks enter the signed review request and final release gate. Real ephemeral Ed25519 review and missing/reused/stale evidence rejection tested; no actual independent reviewer identity. Available environment has no provider CLI/account binding or independent reviewer; native provider activation, real repeated model experiments and reviewer acceptance remain NOT_RUN in P09-T005/T009/T012 per Owner separation. Previous main 588 Python, 16 browser groups and six locked installs SUCCESS. Current 43 targeted Python methods passed (including seven paired methods across split runs), 16 browser groups, compileall passed; local full discovery timed out, local Ruff unavailable, current remote full regression and six-install matrix pending. P07 12/12 engineering; P08 4/10; total 97/115 (84.35%). No formal product release.

P07-T006 engineering acceptance: [main installation matrix](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48098449722), tested commit 55ba10ae211d9965d053d01c83c7ddd6a338c194. Six clean installations SUCCESS (Ubuntu Python 3.10–3.13, Windows and macOS 3.12). macOS job 147590884843: 69 passed, 2 desktop display tests skipped; quality capture 10/10, LOCKED_INSTALL_PASS darwin 3.12.10. Core regression run 48098449712 SUCCESS. Scope is installed runtime and targeted regression, not native GUI or Owner device/host acceptance; those remain P09-T002/T005/T011. T003/T004/T005/T010 remain open. No new code or model trial in this documentation closeout.

P07-T001 engineering acceptance: [structural verification](docs/evidence/P06-P07-structural-closeout.md). Supported safe subset of Agent Skills frontmatter, stable identity, bounded manifest and duplicate-key rejection, actual local reference checks, Python AST + bytecode compilation without execution, direct import declarations, strict JSON and local Draft 2020-12 schema. No complete YAML/runtime/import-graph/semantic/rights certification; subsequent P07 testing and independent review remain open. Core and targeted tests passed. P07 3/12.

P07 second engineering batch: [capture, rights, repair and release boundary evidence](docs/evidence/P07-quality-capture.md). T002/T008/T009/T012 accepted at engineering scope: real original fixed QA unit/integration/normal/error/boundary output capture and byte comparison, provenance/release rights crosscheck, historical scope-bound defect/retest and changed expectation rejection, signed entitlement/confirmation/version-bound create-only release publication. Actual output 5/5 MATCH; defective fixture 4/5 before and 5/5 after. No arbitrary source execution, independent legal/semantic/identity review, real model or commercial product claim. Core 573 tests, 16 Chromium groups, 212-file scan; current clean install 5/6 SUCCESS; install (macos-latest, 3.12) (queued/unconfirmed). T006 remains open pending current macOS plus platform acceptance review. P07 7/12; T003/T004/T005/T006/T010 remain. Fixed 115 IDs.

- [x] P07-T001 結構、metadata、引用、依賴及程式碼驗證
- [x] P07-T002 單元、整合、異常及邊界測試
- [x] P07-T003 觸發與真實任務測試（可用宿主先執行；Owner 宿主操作集中 P09-T005/T009）
- [x] P07-T004 同模型同工具 A/B 與重複試驗（可用模型先實測；需 Owner 帳號的實測集中 P09-T009）
- [x] P07-T005 免費競品基準對照（可用工具先實測；需 Owner 帳號的對照集中 P09-T009）
- [x] P07-T006 平台相容性與回歸測試（工程可測環境先執行；Owner 實機驗收集中 P09-T002/T005/T011）
- [x] P07-T007 敏感資訊、提示注入、危險腳本及權限掃描
- [x] P07-T008 第三方授權、來源及原創性審查
- [x] P07-T009 失敗診斷、修復與重測
- [x] P07-T010 獨立評審機制、證據綁定版本及防虛報工程驗收；高風險專業人士審查及客觀能力缺口驗證；實際獨立評審與 Owner 提供評審／批准集中 P09-T009/T012
- [x] P07-T011 硬性品質閘門與評分
- [x] P07-T012 版本權限及直接入口防繞過驗收

Separated buyer draft and development ZIP, version-bound release blockers: [delivery workflow and local tests](docs/DELIVERY.md). T005/T006/T010 partially implemented; independent reviewer and formal release remain blocked.

Rights inventory, pinned reviewer signature and conditional local release: [delivery workflow and 332-test regression](docs/DELIVERY.md). T002/T005/T006/T010 partial; actual independent review, full rights audit, release catalog and commercial acceptance remain open.

Local release receipt, version catalog and feedback/repair brief: [lifecycle and standalone tests](docs/PRODUCT-LIFECYCLE.md). T009 partial; integration test now passed in restored pinned GitHub snapshot: [323 Python + 12 browser checks](docs/evidence/P08-restored-regression.md). Real maintenance acceptance remains open.

## P08 | Commercial Studio

P08 lifecycle closeout: [P08-T009 evidence](docs/evidence/P08-lifecycle-closeout.md). Verified buyer ZIPs are retained in a local owner-only archive store, existing receipts can recover missing exact-hash archives, owner export and backup-first update export are explicit/entitlement-checked/no-overwrite/no-install, and feedback transitions have append-only version-bound history. Customer entitlement and customer account update delivery are explicitly NOT_IMPLEMENTED and remain P09-T006/T008. P08-T009 completed; P08 10/10.

P09 engineering acceptance (f663 capture): [historical evidence](docs/evidence/P09-engineering-acceptance.md). That run had macOS queued and did not close T002. Newer current cross-platform evidence [P09-T002](docs/evidence/P09-cross-platform-acceptance.md) records all six installed CLI OS jobs passing on c04d2b9 and supersedes that limitation for the task's cross-platform CLI scope. P09-T003 remains accepted for functional CLI/GUI/AI Native/profile consistency; human novice/mobile usability remains P09-T010. P09-T011 prior integrated checks remain valid at their pinned code commit and current core regression reran successfully. Actual AI accounts, legal rights, production keys, independent review, real customer distribution and final publication approval remain open.

歷史快照（f663ad lifecycle closeout 前，已由上方最新證據取代）：P07 partial and P08 scoped engineering acceptance: [observed local test evidence](docs/evidence/P07-P08-commercial-boundary.md). T005/T006/T007/T010 accepted for separated seller/buyer draft, validated deterministic ZIP and staged publication, five independently extracted DEVELOPMENT runtimes with actual ephemeral signed entitlement/ceiling verification, and formal local release integrity/owner-consent/reviewer/quality gate. No paid private asset, production key, actual independent reviewer, market release, model inference or customer entitlement claimed. 當時 P08-T009 僅完成 ZIP receipt validation 與 same-major/major-upgrade preview，更新取得及維護尚未完成；後續已由 P08 lifecycle closeout 完成。P07-T003/T004/T005 paired capture 當時仍為 partial，後續已由 P07 quality workflow closeout 結案。該歷史快照的 81 targeted methods、full local regression timeout 及 93/115（80.87%）不代表目前進度。

- [x] P08-T001 三語安裝、操作及排錯文件；擴充至正式支援語系
- [x] P08-T002 商業授權與第三方聲明
- [x] P08-T003 商品示範及實測報告
- [x] P08-T004 商城要求、上架資料及新手操作教學；獨立販售平台研究，不自動上架
- [x] P08-T005 客戶交付包與商城資料分離
- [x] P08-T006 ZIP、雜湊、版本及可重現打包
- [x] P08-T007 各付費版本資源與授權發行隔離工程驗收；正式 Owner 金鑰及實際商業授權操作集中 P09-T006
- [x] P08-T008 本地及選用 GitHub 發行
- [x] P08-T009 商品目錄、更新、回饋及生命週期管理
- [x] P08-T010 正式發行閘門及人工批准機制工程驗收；真實 Owner 發行批准集中 P09-T012（宣傳與定價後置）

## 2026-12-09 P09-T010 paired memory-path browser evidence

Exact DEVELOPMENT ZIP SHA-256 `7538d1a2facb72e42f649b5f2f1cdf9da8a44a8ddc512e58988e0edd59f530eb` tested in a new regular signed-in chat and a new Temporary chat. Both entered personal-use discovery without memory adoption, one-question turns, or premature market research/production. Temporary-chat interactive task trial disclosed persistence and notification limits. Memory-enabled summary made one unconfirmed convenience inference; marked partial and recorded for correction. P09-T010 remains open for mobile/tablet, locale review and full handoff. No task IDs changed; 107/115, P09 4/12. Details: [browser evidence](docs/evidence/P09-T010-browser-retest.md). Exact package CI: [48230501763 SUCCESS](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48230501763).

## 2026-12-09 P09-T010 inference-wording follow-up

CLI acceptance follow-up: the `native-turn` CLI's exact expert prompt alias did not recognize the expanded global-fiction-Skill research request and fell to module selection. Fixed the alias and added actual subprocess regression for both beginner zero-idea and expert direct research. A second check found `discovery-start` mislabeled omitted profile fields `SKIPPED`; it now preserves unanswered values and the offline live-research gate. Targeted 28 tests PASS; full local suite 635 PASS / 5 skipped. Evidence: [P09 CLI smoke](docs/evidence/P09-cli-smoke.md). This confirms deterministic routing and authorization boundaries only; does not close interactive host/mobile/multilingual acceptance in P09-T010.

P09 wider CLI coverage was also rerun: text-only host reports tools unavailable and external operations NOT_RUN; `discovery-start` honestly blocks live research offline; community entitlement does not authorize paid report/product flows. P09-T004 has only deterministic fallback evidence, not a real offline model test. P09-T005/T009/T012 remain NOT_RUN; T006 remains open for real issuer/license/rights; T007/T008 blocked without research capability, eligible license and explicit product approval. Per-task boundaries and existing green CI evidence: [P09 CLI smoke](docs/evidence/P09-cli-smoke.md). No task IDs or checked statuses changed.

Added a rule that AI-inferred conveniences stay hypotheses until confirmed, plus contract regression assertion. Main `be8a172`; CI [48232586936 SUCCESS](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48232586936). Revised DEVELOPMENT ZIP SHA-256 `eb417e57aefe259ad6b07c4b3bc13310b58cc12c02b66b7694990e18e36e334f`; exact archive readback passed. Live ChatGPT upload/retest of this revised package NOT_RUN (remote browser did not expose file chooser). P09-T010 remains open; fixed task count and progress unchanged.

## P09 | Production Acceptance

- [x] P09-T001 完整程式同步及乾淨環境安裝
- [x] P09-T002 Windows、macOS、Linux 驗收；九組 locked CLI 與交付 ZIP 離線安裝及復原全通過，GitHub Actions 驗證 macOS（Owner 無 Mac）；實體/GUI/新手體驗不在本項 PASS 聲明範圍，native executable build/CLI smoke 三平台均通過
- [x] P09-T003 GUI、CLI、AI Native、設定檔一致性
- [ ] P09-T004 無 GitHub 及低能力宿主完整可行路徑
  - [x] 工程回歸 38/38：無 GitHub／工具降級、純文字交付、獨立程序 ZIP 離線續接、權限拒絕與回滾。
  - [ ] 真實無工具 AI、實際斷網模型及不同真實宿主的純文字續接。
- [ ] P09-T005 真實 GPT/Codex、Claude、WorkBuddy 交接
  - [x] Codex 隔離專案實際安裝與 app-server 發現，核對安裝前後及 SKILL.md 完整性。
  - [ ] 三宿主真實帳戶下的啟用、固定提示輸出及跨宿主移轉。
- [ ] P09-T006 各版本合法授權、拒絕偽造及功能隔離
  - [x] 五版授權工程複驗：18 項回歸；驗收助手以臨時測試簽發者驗五份 ZIP、25 組版級上限及五次竄改拒絕。
  - [ ] Owner 持有的正式簽發者、正式授權及商用權利驗收。
- [x] P09-T007 Factory 生成 Market Intelligence Pro（v0.1.3 實際宿主、ZIP 續接與斷網預設行為驗收通過）
- [ ] P09-T008 生成商品專屬待辦、證據及接續驗收
- [ ] P09-T009 首款商品真實 A/B、競品對照及獨立審查
  - [x] 基準評分與成對證據擷取工程回歸 17/17；已寫 v0.1.1 測試協定草稿。
  - [x] E01 首對發現跨任務耗時排序缺陷；v0.1.5 草稿包含明確 NOT_RUN 閘門，22 項工程測試通過。
  - [x] v0.1.6 完整文件 E01 修正重測：明列任務不一致、NOT_RUN、HOLD、零預算；22 項本機工程回歸通過。
  - [x] E01 v0.1.6 與免費競品五行格式的單次成對實測已完整保存，兩組皆未滿足完整判準。
  - [ ] v0.1.5 E01：1.5B 三對均未通過；4B 三組單次診斷已實跑，候選未跨任務排序。仍待完整判準、重複競品實測及獨立審查。
- [ ] P09-T010 非工程師從無構想到交付的易用性測試；各語言非工程師及手機驗收；零專長八類情境、五類使用者及獨立模組驗收
  - [x] 新手入口、瀏覽器規劃、導覽與模組等 35 項工程回歸；CI 實際 Chromium 驗窄觸控視窗、15 語系、RTL 與切換保留草稿。
  - [ ] 真人無提示使用、記憶對照、真實 iOS/Android 與各語系人工驗讀。
- [ ] P09-T011 安全、授權、安裝及發行完整回歸
  - [x] 99890e4 整合預驗：65 項本機分項測試通過；Core regression 49111726853 日誌核對 658 項與 Chromium 通過。
  - [ ] 在凍結的最終候選版本重跑 locked-runtime、native 與正式候選套件、授權及發行閘門，綁定同一來源和產出物。
- [ ] P09-T012 完整 v1.0.0 發行包及人工批准；完成手機及 i18n 發行驗收

### P09 集中 Owner／外部環境驗收清單（附屬於原有 12 個 ID，不另計項目數）

| P09 ID | 集中驗收內容 | 前置來源 |
|---|---|---|
| P09-T001 | 取得乾淨交付包、首次安裝與恢復；需要 Owner 設備時一併驗收 | P01-T002、P03-T001、P08-T006 |
| P09-T002 | 六組實際 GitHub-hosted Windows/macOS/Linux CLI clean-install smoke；Owner 無 Mac，採 macOS Actions。Owner-specific GUI/novice/mobile device UX 不由此項 CI 宣稱 | P03-T005、P04-T011、P07-T006 |
| P09-T003 | GUI/CLI/AI Native/設定檔一致性及使用體驗 | P03-T005/T012/T013 |
| P09-T004 | 無 GitHub、CLI、Python、網路及純文字環境；Owner 帳號的工具、下載、MCP 權限及降級 | P00-T006/T010、P04-T008/T011、P05-T011 |
| P09-T005 | Owner 實際 AI 帳號／手機交接、宿主安裝、觸發、腳本、輸出、語言偏好與 GitHub 權限（選用） | P00-T006、P02-T004/T010/T011、P04-T002–T011、P07-T003/T006 |
| P09-T006 | Owner 在可信本機保管正式金鑰、合法授權發行、五版本權限、買家包隔離及更新授權 | P01-T009–T013、P08-T007/T009 |
| P09-T007 | 使用 Factory 真實生產首款 Market Intelligence Pro；需 Owner 的研究工具與選品批准 | P05-T001/T009–T011、P06-T011 |
| P09-T008 | 真實商品的工作區、跨 AI 交接、待辦、證據、版本更新與恢復 | P02-T011、P06-T011、P08-T009 |
| P09-T009 | 缺少外部模型的真實任務、重複 A/B、競品對照、獨立評審及證據核對；Owner 不代替獨立評審 | P07-T003–T006/T010 |
| P09-T010 | 首次語言選擇、新手從零到交付、15 語系及 RTL、iOS/Android 手機與平板 AI Native 實機體驗 | P00-T007/T010、P03-T005/T008/T009/T013、P04-T011 |
| P09-T011 | 安全、安裝、回歸、權限拒絕及資料更新／回滾的最終整合驗收 | P01-T011/T013/T014、P02-T005/T009、P07-T006/T012、P08-T009 |
| P09-T012 | 確認五版正式 v1.0.0 ZIP、完整 i18n、授權、獨立驗收與 Owner 最終發行批准；不得自動發布 | P08-T001/T005–T010、P00-T007、P03-T013 |

每個 P09 項目應預先準備測試包、操作步驟、預期輸出、結果回填表及阻塞說明。Owner 不必在前面階段逐輪測試；工程方先完成可做的全部實作與驗證。P09 的真實外部測試不等於全部由 Owner 獨自執行，工程方仍需協助、收集和驗證證據。禁止以文件、合成資料或預設同意替代未執行的最終驗收。

## Factory 生成商品的強制流程

每個商品建立獨立 TODO.md 與機器可讀 tasks.json，使用以下 S00–S09 階段，按商品需求細化，不複製 Factory 的專屬工程任務。每個子任務包含 ID、依賴、交付物、驗收條件、狀態、證據及版本。適用性需明示；不適用項目標記 N/A 並說明原因，不計入完成率。GUI、CLI、Native、ZIP 交接共用進度。缺乏執行權限則 BLOCKED 或 NOT_RUN，不可勾選。需求已明確可直接進入企劃，自主選品需先批准。

- S00 環境偵測與需求確認
- S01 市場研究與商機評估
- S02 商品企劃與驗收設計
- S03 知識工程及架構設計
- S04 完整 Skill 開發與資源製作
- S05 靜態、動態、異常及 A/B 測試
- S06 修復、安全、授權與相容性
- S07 文件、示範及商品包裝
- S08 獨立驗收、發布批准與交付
- S09 回饋、維護與版本更新（發布後持續，不能阻止初次發布）

每次開發必須更新待辦及證據，發布前不得存在未完成的必要任務。維護期任務獨立計算。

## 2026-12-09 Community free-core follow-up

Community 的單一 Skill 核心授權已放開，所有 DEVELOPMENT edition build 均帶離線貼上文字→ZIP 封裝器。Creator 的批量功能、Professional 的 benchmark/adaptation 是目前已整合的下一層差異。Studio/Enterprise policy hooks 尚無已交付產品功能，不可宣稱已完成或以此定價販售。驗證記錄：[P09 Community free-core evidence](docs/evidence/P09-community-free-core.md)。全套 636 tests PASS（5 skips），離線封裝 smoke PASS。Community DEVELOPMENT 測試包 SHA-256 `956b76cf7747e2e723894dab67cdf81b432500b1f50a7c7fceb106638aa28c05`，release_authorized=false。

新包在真實 ChatGPT Free 帳號上的新手操作、Free 網搜額度、語言/行動裝置使用仍 NOT_RUN；這次工程回歸不關閉任何既有 P09 Task ID。定價假設在 [PRICING-RESEARCH.md](docs/PRICING-RESEARCH.md)：Community $0、Creator US$19/NT$590 一次性、Professional US$49/NT$1,490 一次性；Studio/Enterprise 暫不上市，提案價需待功能交付和買家付費測試。價格未經 Owner 核准。


## 2026-12-10 Owner 補充：依賴套件化、AI CLI 整合與 Registry 發行

本節為 P09 原 ID 的新增驗收子項，不新增固定 Task ID。以下均為待辦，不代表已實作、已上架或已取得命名空間。保留 Python 共用核心、現有 MCP 與 ZIP/GUI/AI Native 路徑；不重寫核心、不新增網站或金流。Community 必須可免費完成單一 Skill 製作與 ZIP 交付，不強制 GitHub、Python 手動配置、n8n 或額外付費 API。宿主本身的費用與能力限制須如實揭露。

| 子項（非獨立 Task ID） | 對應原 ID | 優先級 | 待辦及驗收 |
|---|---|---|---|
| PKG-01 | P09-T001/T002/T011 | P0 | 審查現有 wheel/native build/MCP；補 Python 3.14 鎖定依賴與 Windows/macOS/Linux CI；保留既有支援版本；乾淨環境安裝、pip check、回歸。 |
| PKG-02 | P09-T004/T005/T011 | P0 | npm wrapper 與跨平台原生執行檔橋接；候選名稱 @snowrealm/skill-factory（待查可用性）；驗收 npx 直接啟動、npm 全域/專案安裝、srf bin、無 Python/GitHub 的乾淨環境、離線與不支援平台明確降級；不得靜默下載未驗證程式。 |
| PKG-03 | P09-T005/T010 | P0 | srf setup/doctor、宿主偵測、經使用者同意註冊 Codex/Claude Skill 與 MCP；任意資料夾自然語言觸發；保留原設定、備份、冪等、解除註冊；真實宿主驗收，不以讀 repo 文件替代。 |
| PKG-04 | P09-T005/T008 | P0 | 複用 MCP stdio、明確工具 schema、權限閘門、共用工作區及 SAHP；Codex→Claude→Codex 續作、並行鎖、版本遷移、隱私隔離；禁止未授權研究/製作/發布。 |
| PKG-05 | P09-T006/T011 | P0 | 共用公開安裝入口與 Community 預設；Creator/Professional 正式簽章授權、功能隔離、升級不丟資料、更新/回滾/解除安裝；不得公開私鑰或受限付費資產；評估公開本機程式可被修改的風險；Studio/Enterprise 暫不上架。 |
| PKG-06 | P09-T011/T012 | P0 | npm pack/wheel/native artifact 檔案 allowlist、第三方權利、SBOM、雜湊/簽章、依賴鎖定、來源與下載驗證、惡意包/路徑/權限負向測試；CI 矩陣及乾淨安裝實測。 |
| PKG-07 | P09-T012 | P0 | npm Registry、PyPI、GitHub Releases 發行準備；確認名稱、帳號/組織、2FA、可信發布/OIDC 可行性、版本/tag、README、安裝與更新文件；先本地或測試環境驗收；正式發布須 Owner 明確批准及原有全部發行閘門通過。 |
| PKG-08 | P09-T005 | P1 | Gemini CLI、WorkBuddy 及其他宿主能力矩陣、適配、真實安裝/交接與降級；既有必要宿主驗收不得因優先級降低而取消。 |
| PKG-09 | P09-T012 | P1 | MCP Registry 登錄規格、命名空間所有權、metadata、安裝示例及可發現性；正式登錄須批准。 |
| PKG-10 | P09-T008/T012 | P2 | 後續商品多格式交付：依商品技術需求生成 npm/PyPI/MCP/ZIP manifest、發布資料、安裝測試及安全/權利檢查；不自動上架；評估 Professional 進階功能定位，未核准前不改現行授權；非首發必要擴充，不阻塞原有商品 ZIP 驗收。 |

工程順序 PKG-01→02→03→04→05→06→07；可並行的宿主適配先做，PKG-08 原有必驗範圍仍須在正式發布前通過，PKG-09/10 可後續迭代。每輪更新 HANDOVER、實際 commit、測試命令、證據及阻塞。Owner 只負責必要帳號、名稱所有權、正式金鑰與最終發布批准；不要求 Owner 手動完成可自動化工程。既有 PASS 僅適用原證據範圍；P09-T001/T002/T011 因新增套件安裝、安全及平台驗收重新開啟，待新範圍證據通過再勾選；P09-T003 原介面一致性 PASS 保留。原有 P09 其餘未完成項與發行閘門不變。重新開啟後目前固定 ID 進度 104/115（90.43%），P09 1/12（8.33%），P00–P08 不變。


## 2026-12-12 Owner 核准：P00–P08 套件化工程歸位

本節更新 PKG 計畫工程責任，不取消原 P09 驗收。固定 115 IDs；下列為附屬範圍，非新增計數。原 PASS 證據保留。P0 首發必需、P1 宿主擴充（既有必要宿主仍須驗收）、P2 後續商品格式非首發阻塞。工程先完成可自行執行項，P09 集中真實外部/Owner 及最終整合驗收。

| Phase | 原 Task ID | 補充工程與對應 PKG |
|---|---|---|
| P00 | T005/T006 | PKG-01/02/03：Node/npm/npx/PATH/CPU/Python 3.14、宿主版本與 Skill/MCP 能力探測；無工具降級。 |
| P01 | T002/T006/T009/T011/T014 | PKG-01/02/04/05/06：wheel、npm bridge、原生執行檔、鎖定依賴；工作區隔離、Community 預設及簽章授權、所有入口共用權限閘門、CI。公開包不可帶私鑰或受限付費資產。 |
| P02 | T001/T009/T011 | PKG-04/05：SAHP 版本相容、遷移、備份回滾、跨宿主共用工作區與鎖；不得轉移未確認權限。 |
| P03 | T001/T002/T008/T012 | PKG-02/03/04/05：npm/npx/pipx/CLI 入口、setup/doctor/hosts list/add/remove/update/uninstall、自然語言觸發及 CLI/MCP/GUI 共用狀態；指令名稱為待定介面，更新遵循套件管理器且不得靜默覆蓋。 |
| P04 | T002/T003/T004/T006/T007/T009/T010/T011 | PKG-03/04/08：Codex/Claude 優先全域註冊、MCP/Skill 依實際宿主支援選用；WorkBuddy/Gemini 等能力矩陣、適配及降級；同源生成、設定備份、同意、冪等、移除、實際安裝/觸發/交接。 |
| P05 | 無 | 市場研究與 ProfitGuard 不因分發方式改寫；保留原驗收。 |
| P06 | T004/T010 | PKG-10（P2）：商品格式/依賴選擇、獨立安裝及跨宿主；npm/PyPI/MCP 等為後續擴充，原 ZIP 首發驗收不變。 |
| P07 | T001/T002/T006/T007/T012 | PKG-06：manifest、SBOM、依賴與來源、安裝/更新/移除、OS/CPU/Node/Python 矩陣、供應鏈安全與權限繞過負向測試。 |
| P08 | T001/T002/T004/T006/T007/T008/T009 | PKG-05/06/07/09：安裝文件、權利、npm/PyPI/GitHub Releases 發布準備、可重現打包與完整性、付費隔離、可信發布、更新/回滾；MCP Registry 可後續登錄。正式公開發布須 Owner 批准。 |

本輪有限原始碼審查：pyproject.toml 已有 Python >=3.10、setuptools、srf/snowrealm-skill-fac 入口；現有 Python 發行名稱為 snowrealm-skill-fac-cli，不假定候選 PyPI/npm 名稱已取得。core_cli.py 現有全域 --workspace 必填，須設計安全預設/明確選擇及保留相容；host_setup.py 已有 negotiate/first_run，不等於全域宿主安裝器。EDITION-DELIVERY、SAHP、DELIVERY 既有規格應複用。未完整逐檔稽核。

基於明確新增交付範圍，重開 P01-T002、P03-T001/T002、P04-T002/T003、P08-T006/T008 七項；其餘受影響項保留原範圍 PASS、補充工程待驗，後續原始碼審查如證實需改動則重開並更新進度。P09-T001/T002/T011 維持重開，T003 原範圍 PASS；原有 P09-T004–T010/T012 不取消。當前 97/115（84.35%），P09 1/12。36 個受影響項的規格映射不等於 36 個失效任務。正式首發 Community/Creator/Professional；Studio/Enterprise 延後，原五版隔離政策測試仍保留，不得將未交付功能宣稱可售。不得新增網站、金流或強制 n8n/API。

下一輪：先盤點 wheel/native/MCP/host kit/CI/公開樹及授權政策，再完成 PKG-01→02→03→04→05→06→07；可並行原 P09 研究、商品、真人驗收準備。每輪更新 TODO/HANDOVER/證據；本次無程式修改、無新測試結果、無 Registry 發布。


### 2026-12-12 PKG-01/02 工程進度與驗收

- [x] PKG-01 子項：Python 3.14 Linux/Windows/macOS 與原六組 hash-locked 安裝矩陣 9/9 SUCCESS；精確 commit 5e09d0926105344da218e2161338c57b7b0b3722，[locked runtime 48965247842](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48965247842)、[Core 48965247864](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48965247864) SUCCESS。未更改鎖檔。
- [ ] PKG-01 子項：改為明確建 wheel、離線安裝 wheel、既有 smoke；commit f8d8eecf190be15900196e7d0a0de3c31432a74d，[CI 48988964765](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48988964765) 待結果。
- [ ] PKG-02 子項：private development npm bridge 已實作並提交 f9b41a6054469fcd550c0a771114b959aaf3e0f6；每 OS/CPU 單獨候選 tarball，Node >=20，無下載/安裝腳本、SHA-256 核對、shell=false、原 CLI args/exit code；[native/npm CI 48989042219](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/48989042219) 待結果。測試專案 npm exec、全域安裝後 launcher、篡改拒絕；尚未驗收直接全域 PATH/npx Registry、自動工作區、完整多架構、正式簽章及 Registry 發布。雜湊不等於來源簽章。
- [ ] PKG-01/02 剩餘：確認上述 CI，修復失敗，完善平台分發與安裝入口；正式 Task 尚未關閉，97/115（84.35%），沒有新增完成 Phase。所有原 P09 驗收不變。



### 2026-12-12 PKG-01/02 驗收與 P03 工作區

- [x] Wheel 明確建置與離線安裝：f8d8eecf190be15900196e7d0a0de3c31432a74d，locked runtime 48988964765 九組 SUCCESS，Core 48988964776 SUCCESS。
- [x] 私人單平台 npm bridge 工程 smoke：f9b41a6054469fcd550c0a771114b959aaf3e0f6，native/npm 48989042219 三組 SUCCESS，Core 48989042117 SUCCESS。涵蓋專案 npm exec、全域安裝後 launcher、篡改拒絕；非正式 Registry 或直接 PATH/npx 驗收。
- [x] 核心套件子項（P01-T002）：原核心套件、安裝入口、runtime/backend hash lock、wheel 與 native bridge 基礎工程驗收完成。P01 14/14，總 98/115（85.22%）。正式多平台 npm 分發、原生 build-only 依賴鎖、來源簽章、全域 PATH/npx、更新與發布仍是 P03/P07/P08/P09 對應補充範圍，不能視為已驗收；PKG-01/02 整體未結案。
- [ ] P03-T002/P02-T011/PKG-04：b5b6ecd16aa4f6ab3d0488aa1b79675ee302195b 新增明確 SRF_WORKSPACE 絕對路徑 fallback；--workspace 優先，未設定或相對環境值拒絕，不從任意 cwd 自動建立工作區。新增跨目錄 init/status、override 與負向測試，CI 待結果。未完成宿主註冊、MCP 或真實跨 AI 交接。

## 2026-12-13 Owner：維持原完整交付，集中收尾

不採用將原約定功能延至 v1.1/v1.2 的提案；保留固定 115 IDs、原 P09 全部驗收及已核准 PKG 範圍與既有優先級。凍結額外需求。98/115（85.22%），P01 scoped 14/14，剩 17。workspace commit b5b6ecd 的 Core 48989408457 因 F823 local os shadowing 失敗，public tree PASS、native 48989408421 SUCCESS；修正 4d4863cd27e8b5bba2ce41035f95c9af6b4c46b4 待重測。bc61610bca614eed5c5284c5136a465a9714c60e 增加離線本地 tarball npx 與全域 PATH 測試，待 CI；非 Registry 驗收。下一步 P03/P04/P08/P09，優先完成可自行執行工程，集中列出真人、帳號、權利、金鑰、獨立審查與發布批准阻塞。無新增 Task PASS，無正式發布。

### 2026-12-13 P03 CLI 入口驗收

P03-T001 scoped PASS：4d4863c Core 49017518796、Native 49017518798；bc61610 Core 49017542665、Native 49017542640 全 SUCCESS。離線本地 tarball npx、全域 PATH、共用工作區回歸通過。P03 12/13，99/115（86.09%）。Registry 名稱、正式分發與簽章仍待 P08/P09；P03-T002 安裝管理及 P04 真實宿主仍未結案。

## 2026-12-13 P03/P04 接續

99/115（86.09%），P03 12/13，P04 9/11；P03-T001 scoped PASS（49017518796/49017518798/49017542665/49017542640）。d5286a9 新增 source host kit install-user candidate：Codex ~/.agents/skills、Claude Code ~/.claude/skills，明確 home、互動同意、create-only、拒絕覆寫；5ac864a 新增隔離測試。待 CI、現行宿主文件與實際 discovery 驗證；不是 npm 內建安裝器，未完成 remove/update/MCP。P03-T002/P04-T002/T003 保持開啟。原 P09 不變，無正式發布。

## 2026-12-13 P03/P04 installed CLI evidence

cf4b58e: installed hosts list/add/update/remove and MCP advisory transport, all five workflows SUCCESS (49063255689, 49063255415, 49063255295, 49063255290, 49063255373). Added native executable lifecycle smoke in isolated home, npm PATH hosts list, native MCP stdio smoke and tarball artifact retention. New exact commit CI pending. Older payload update deliberately refuses modification until trusted migration implemented. No actual host discovery or account claim; original P09 retained. Progress 99/115 until remaining acceptance.

## Installed adapter migration round

ade056c native 49063523153 and core 49063523225 SUCCESS. Added exact-known previous adapter migration, local backup on update/remove, failed-update restoration, cooperating lock, unknown hash-matched entry refusal and migration tests. Pending exact commit CI. Original 115 IDs and P09 unchanged; 99/115 until scoped acceptance. No registry release.

## MCP shared workspace integration

Previous migration CI 49064431205/49064431192 SUCCESS. Added read-only MCP job_status bound to explicit workspace and cross-workspace isolation tests, native smoke updated. New CI pending; no provider registration claim. 99/115 until remaining acceptance.

## Provider MCP registration integration

Shared workspace CI 49065730347 and 49065730371 SUCCESS. Added installed CLI mcp-host add/remove/list with explicit approval, fixed server name, absolute workspace and provider CLI delegation, no direct configuration rewrite; candidate syntax and mock subprocess tests. Real provider discovery and config conflict handling remain P09; new CI pending. 99/115 until scoped acceptance.

## MCP registration conflict review

3c63dcd all five CI workflows SUCCESS (49066637444/49066637449/49066637502/49066637518/49066637460). Found previous add/remove delegated without inventory ownership check. Added Codex JSON pre/post inventory, exact command/workspace matching, idempotence, conflict refusal, scoped removal; Claude unverified text format fails closed. Added mock conflict tests. Exact new CI pending; Claude automated ownership verification and real provider acceptance not claimed. P03/P04 remain open; 99/115.

## Claude MCP user-scope ownership

6cdfe3d core 49068300922 and native 49068300869 SUCCESS. Implemented Claude user-scope JSON inventory, strict exact ownership, idempotent add/remove, conflict refusal, malformed/duplicate key rejection, unrelated/project scope preservation tests. Official configuration location reviewed. New CI pending; actual provider invocation and external concurrency not yet certified. Fixed IDs remain 99/115 pending acceptance.

## P08 multi-platform candidate

E5faf57 core 49068917737 and native 49068917740 SUCCESS. Added same-run three-OS npm candidate aggregation with strict archive allowlist, platform/metadata/hash validation, no extraction, offline aggregate install smoke and private artifact. Pending exact new CI. Binary rebuild reproducibility, SBOM and approved release flow not yet certified. No registry publication.

## P08 deterministic asset inventory

493156c native 49070026665 and core 49070026689 SUCCESS. Added deterministic outer development ZIP with exact commit/version, asset SHA-256 and byte counts, strict filenames, no overwrite, readback verification, regression tests and same-input CI byte comparison. This verifies packaging of fixed inputs, not reproducibility of independently rebuilt native executables. SBOM and optional approved GitHub release integration remain open. No public release. New CI pending; fixed checklist count remains 99/115.

## 2026-12-13 P03/P04 engineering closeout

P03-T002/P04-T002/P04-T003 scoped PASS; P03 13/13, P04 11/11, 102/115（88.70%）. Evidence: [closeout](docs/evidence/P03-P04-engineering-closeout.md). Real host/account acceptance and original P09 gates retained. P08-T006/T008 remain open. No public release.

## P08 build-environment SBOM

Confirmed d119659 core 49085426510 and native 49085426455 SUCCESS: same-input deterministic ZIP and aggregate inventory. Added CycloneDX 1.5 installed build-environment inventory for each native OS, sorted components and version identity, regression tests and inclusion in hashed aggregate archive. Scope is build environment, not complete embedded binary contents or CVE certification. New CI pending. P03/P04 stay closed (102/115); P08/P09 gates unchanged.

## P08 optional GitHub draft preparation

Added offline verified GitHub draft/prerelease plan, explicit repository and exact commit binding, archive SHA-256, regression tests and owner instructions. No remote mutation, tag or public release. Actual remote draft upload/readback not yet exercised; build-environment SBOM is not full binary SBOM. P08-T006/T008 remain open pending scoped acceptance. P09 unchanged.

## P08 independent native rebuild gate

Added fresh second PyInstaller invocation on each OS, fixed hash seed and default SOURCE_DATE_EPOCH, SHA-256 comparison with retained evidence and fail-closed equality gate. Same runner/dependencies only; not independent-machine reproducibility. New CI pending; no PASS claimed. 102/115 unchanged.

## User documentation and Python diagnosis

Added README entry, detailed Traditional Chinese user guide and troubleshooting, bundled in host kits, plus bounded read-only PATH/current/known-location Python diagnostics in doctor/env and regression tests. No fixed end-user minor version; minimum Python 3.10, no automatic PATH edits; discovery is not full runtime certification. Native reports PYTHON_NOT_REQUIRED. New CI pending; P09-T001/T002/T004/T011 scope recorded without new task IDs. 102/115 unchanged.

## P08 embedded native inventory

Confirmed latest 1f351b4 all five workflows SUCCESS (49086589454/49086589475/49086589455/49086589448/49086589515), including enforced same-run native rebuild equality. Added actual PyInstaller CArchive entry names/types/sizes/SHA-256 and embedded PYZ module inventory, bound to executable digest and included in aggregate assets. Not an OS-level dependency or vulnerability certification. New CI pending. 102/115 retained until evidence. GitHub draft upload/readback still open.

## P08-T006 scoped engineering PASS

f2d5055 native 49087093649 and core 49087093731 SUCCESS; checked each native job's rebuild equality and embedded inventory step and aggregate job. Evidence: [P08-T006 closeout](docs/evidence/P08-T006-closeout.md). 103/115（89.57%）, P08 9/10. Added isolated draft-only GitHub Actions upload/download/hash/delete acceptance workflow triggered by successful main native build; no public release or tag publication authorized. T008 remains open until actual remote roundtrip evidence. P09 unchanged.

## P08 full engineering closeout

P08-T008 PASS: exact 2c846ef native 49088524156, core 49088524188, actual GitHub draft roundtrip 49088771705 all SUCCESS. Checked job steps and evidence artifact 16664454949; release list empty. [Closeout](docs/evidence/P08-T008-closeout.md). P08 10/10, total 104/115（90.43%）; P09 1/12, remaining 11 tasks. No public release. Continue P09 only; do not reopen completed scope without concrete regression evidence.

## P09 batch 1 started

Recorded six-batch acceptance plan. Added delivered files/text kit deterministic roundtrip, manifest and user-document coverage, unpacked CLI smoke, five edition archive / 25 signed entitlement ceiling combinations and tamper rejection (ephemeral QA key only); locked installation now exercises interpreter diagnostics. Native upload candidates include README. No production key or real host claim; T001/T002/T004/T006 remain open pending evidence. 104/115 unchanged.

## P09 batch 1 cross-platform installation evidence

Exact source 31cb2b80: locked installation 49090406085 all nine jobs SUCCESS (Linux 3.10–3.14, Windows/macOS 3.12 and 3.14). Codex 49090406067 and Gemini 49090406053 SUCCESS. Added separate delivered-archive clean wheel installation smoke, offline wheelhouse and workspace recovery, on all nine OS/Python jobs. Prior clean-checkout evidence is not substituted for delivered ZIP acceptance. T001/T002/T004/T006 remain open pending new exact evidence and applicable real-user gates. 104/115 unchanged.

## P09 delivered installation workflow recovery

Exact 4e092c2 core 49090599789 SUCCESS; prior 31cb2b80 core 49090406047 SUCCESS. Locked-runtime 49090598701 FAILED before any jobs were created; the service did not expose a specific validation annotation through the available read endpoints. Restored previously passing locked-runtime workflow verbatim and separated delivered ZIP acceptance into its own nine-job matrix. This isolates the new test without removing any previous test scope. New CI pending. T001/T002 remain open; 104/115 unchanged.

## P09 matrix execution recovery

2ca9e1f core 49090948999 and all nine locked install jobs 49090948976 SUCCESS. Separate delivery workflow 49090946855 again failed before job creation, no test result; exact service validation cause unavailable. Removed only the nonstarting duplicate workflow and invoked the complete delivered-install smoke from the existing known-good locked-install Python entry, inside its isolated installed interpreter. Existing workflow definition unchanged, no tests removed. New CI required. Synthetic five-edition tests are not production license issuance; real low-capability host acceptance remains open. 104/115 unchanged.

## P09 batch 1 installation closeout

T001/T002 PASS: exact cc1a65b core 49092159515 and locked runtime 49092159554 all nine jobs SUCCESS including mandatory delivered ZIP offline wheel recovery. [Closeout](docs/evidence/P09-T001-T002-delivery-closeout.md). 106/115（92.17%）, P09 3/12. T004/T006 retain real host and owner-controlled production issuer gates; no simulated PASS substitution. P00–P08 unchanged.

## P09 T004/T006 owner execution preparation

Added concise Traditional Chinese real-host test cards and owner-local issuer acceptance helper for five packaged ceilings, 25 actual signed combinations, tamper rejection and redacted evidence. The helper must run on a trusted owner machine with the real issuer; it does not replace remaining negative/update/rights checks or certify custody. No production secret created in CI/chat, no paid model call, no fabricated host transcript. T004/T006 NOT_RUN for actual external gates; 106/115 unchanged. New regression pending.

## P09 batch 2 initiated; external gates deferred, not waived

Owner directed skipping T004/T006 real external acceptance for now and continuing T007/T008. Reviewed current production gate and artifact code: Community can run approved single-Skill production (advance/scaffold/package), so historic market scan's blanket paid-production claim is stale; paid commercial report and handover must retain actual entitlement checks. Prior core 49092935824 failed public tree audit after new owner helper, now added exact path to reviewed allowlist, no broad exception. Preparing Community single-product route using dated partial source dossier; no commercial report, paid entitlement bypass or publication. 106/115 unchanged.

## P09 batch 2 product scope preview

6e5ed48 core 49093493543 and locked runtime 49093493551 SUCCESS. Added proposed Market Intelligence Pro scope and actual Community Factory intake/review/checklist preview entry with isolated regression. No scope approval or production is asserted. Historical market scan remains partial; T007/T008 remain open pending owner-approved scope and generated artifacts. T004/T006 deferred. 106/115 unchanged.

## P09 Market Intelligence Pro draft generator

Preview regression 49093877420 SUCCESS on 020437c. Added original agent-authored five-file proposal and actual Community Factory approve/start/preview/write/verify/export pipeline, with explicit interactive exact-scope confirmation for real use. CI exercises an isolated draft and rejection of declined scope, not real owner approval. No paid handover bypass or release. Product behavioral tests and owner-approved persistent draft remain open. 106/115 unchanged.

## P09 product ledger and evidence continuation

0b78f12 Core regression 49094132800 SUCCESS: actual Community draft production and scope refusal tests. Added persistent product tasks.json/TODO.md views of Factory planning, scope/version/manifest/archive/task hashes, read-only continuation verification, pending task recovery and tampered archive refusal. Paid handover explicitly remains BLOCKED_PAID_ENTITLEMENT without legitimate license. No behavioral or independent review PASS inferred. New CI pending; 106/115 unchanged.

### P09-T007/T008 scoped acceptance checklist (not additional global Task IDs)

- [x] T007 engineering: Factory intake/review and exact scope preview.
- [x] T007 engineering: Community approved test draft, five files, manifest and ZIP export.
- [x] T007 Owner-approved scope and persistent development draft v0.1.0 produced through Factory. [Generation and resume evidence](docs/evidence/P09-T007-T008-engineering.md#owner-approved-development-draft).
- [x] T007 novice intake smoke on v0.1.1 pasted instructions: plain-text examples, no default selection, unknown buyer preserved.
- [x] T007 v0.1.1 CI replay and retained ZIP integrity verified (657 executed tests, Core regression 49106614514; artifact 16673505691).
- [x] T007 specified-topic hosted intake and approved web research smoke: scope confirmation before search, dated evidence and unrun matched comparisons.
- [x] T007 v0.1.1 ZIP imported in ChatGPT Plus Temporary Chat; manifest scope and referenced files recovered from attachment.
- [x] T007 unmatched comparison: synthetic fixtures kept distinct, comparisons NOT_RUN, price/downloads not treated as sales, and memo returned HOLD.
- [x] T007 v0.1.2 handover now carries plain-text fresh approval instructions and disallows preselected execution; Factory ZIP and five focused engineering tests verified.
- [x] T007 v0.1.2 recipient-only live retest: handover scope and HOLD preserved; fresh approval requested in plain text without selected actions.
- [x] T007 v0.1.2 end-to-end hosted ZIP-to-text handover: exact recipient rule copied from the template, evidence and HOLD retained, and no permission inherited.
- [x] T007 genuinely offline inference with a compact response: v0.1.3 returned NOT_RUN, current price and demand UNKNOWN, distinct supplied records and HOLD.
- [x] T007 v0.1.3 exact ZIP-to-text hosted replay passed; receiver asked for new plain-text authorization without default selections.
- [x] T007 offline default-format retest on v0.1.3 passed on network-isolated Qwen3-4B-Instruct-2507.
- [x] T007 real research/behavioral acceptance. See the [hosted behavior cases](docs/P09-OWNER-ACCEPTANCE.md#market-intelligence-pro-behavior-trial).
- [x] T008 engineering: product-specific TODO and tasks.json, version-bound evidence and local resume.
- [x] T008 engineering: altered archive and unauthorized paid handover rejected.
- [x] T007/T008 engineering: retained actual QA draft and evidence, CI 49097438065 artifact 16668859538.
- [x] T008 engineering: signed Creator fixture snapshot export/import retained the artifact manifest and task IDs, with fresh scope approval required after restore. [Core regression 49097686698](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49097686698) on `ea91753`.
- [x] T007/T008 engineering: downloaded and independently checked all six files in [QA artifact 16668933027](https://github.com/luffysky/snowrealm-skill-factory/actions/runs/49097686698/artifacts/16668933027), including the draft archive, manifest, tasks and resume state.
- [x] T008 product-specific revision smoke: v0.1.1 materialized and exported beside v0.1.0 in a copy of the Owner-approved workspace; old version still reopened and duplicate versions were rejected.
- [x] T008 v0.1.1 activation and v0.1.0 rollback passed in a copy of the Owner-approved workspace; six pending tasks retained and mismatched archive rejected.
- [x] T008 v0.1.3 Owner workspace checkpoint activated and restored locally; six pending tasks retained and rollback to v0.1.0 verified.
- [ ] T008 formally entitled cross-host handover and restore.

Evidence: [P09-T007/T008 scoped results](docs/evidence/P09-T007-T008-engineering.md), including the v0.1.3 closeout. Global completion is 107/115; T004/T006 remain deferred.

## P09 retained QA draft evidence and entitled restore exercise

1c68d81 core 49097438065 SUCCESS; actual retained QA draft artifact 16668859538 confirmed present. Added actual product snapshot export/import regression using isolated ephemeral Creator signing key and real signature verification (no production key or paid feature bypass), restored artifact manifest, revoked approval and pending task checks. No real commercial license/host handover asserted. T007/T008 full gates retained. 106/115 unchanged.
