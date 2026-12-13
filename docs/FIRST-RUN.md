# P00 first-run guide

Use the user's language. If the host has no terminal or Python, follow this guide directly in conversation. Do not require installation or GitHub.

1. Confirm the language before probing tools, unless an existing confirmed preference is available. Offer the 15 native language names in SKILL.md; the CLI language-options command exposes the same options. Then identify relevant actual tools without reading unrelated user data. Unknown is not verified. Ask only if necessary.
2. Default to native dialogue. Offer GUI or CLI only if verified. Use text choices when forms are unavailable.
3. If the user specifies a product, go to CREATE. If the user gives a clear research target or selects a research module, follow that request directly. If the user has no clear idea, enter the guided discovery interview in OPPORTUNITY-LAB before research; first clarify whether they want personal use, learning, or to sell. Do not infer a goal or propose candidates from memory. Personal-use requests follow the user's own problem and feasibility needs; do not route them into commercial-market research without a separate request. No prior expertise or idea is required.
4. Prefer local workspace, then verified downloadable archive, then text handover. Only use GitHub when user explicitly opts in and the exact authorized destination is verified. Never ask for tokens in chat.
5. No verified network: ask for source material, mark live research NOT_RUN. No verified execution: mark script tests NOT_RUN. No file generation: present copyable source, not fictional links.
6. Explain limitations in plain language and present the next action. Preserve preferences only where persistence exists. Recheck capabilities on every new host.
7. Both discovery and specified product creation require scope approval before production. All products get their own S00–S09 checklist and acceptance criteria.

### ChatGPT Free and text-only hosts

Community supports the complete single-Skill workflow without an API key, n8n, or paid Factory license. If the host cannot create downloadable files, produce each file as plain text in the conversation, then use `tools/community-skill-packager.html`: open it locally in a browser, paste `SKILL.md` and any optional text resources, and download a ZIP. The packager is offline and does not transmit content. It checks only basic paths/frontmatter and ZIP integrity; it does not run the Skill, certify rights/security, or imply marketplace acceptance. Do not claim real-time market research when the host has no web-search capability; disclose the limitation and offer the user a research-capable route.

For discovery summaries, separate user-stated facts from AI inferences and unknowns. Treat an inferred convenience as a hypothesis until the user confirms it; do not mark a paraphrase that adds meaning as confirmed. See OPPORTUNITY-LAB for the interview contract.

Host adapter contract: verified probes are trusted in-process callbacks, not imported assertions. Check tool availability, permission scope and actual operation evidence independently. No test writes to external systems without explicit authorization. A successful network read does not verify GitHub write access. Probe callbacks in unit tests are simulations, not actual host integrations.

## Engineering launch paths

AI Native uses host_adapter.launch with a confirmed language, or returns the 15-language selector before any probe. CLI users can call language-options and confirm setup; doctor/env are explicit diagnostic commands. Desktop GUI displays the same native-name choices before its workspace UI and saves only after confirmation. The optional offline HTML planner displays a session-only language selector before exposing its controls; its preview UI is still Traditional Chinese and its draft product language is separate (three draft languages currently supported). Full localization is a separate pre-release requirement.

A host probe callback is trusted adapter code, not an imported claim. Invalid batches are rejected before any callback runs. The launch adapter skips GitHub write-capability probes unless GitHub is opted into; opt-in alone is not permission to write. A callback must check the particular authorized operation and destination without unauthorized side effects. No actual third-party adapter integration is certified by the callback tests. A text-only launch exposes the same guided DISCOVER/CREATE paths; a zero-idea DISCOVER must begin with the OPPORTUNITY-LAB interview, not live research. It does not require installation and labels unavailable research and script tests NOT_RUN. Keep native dialogue, copyable text and explicit limitations; never infer actual file persistence or release. Owner-device, account and novice acceptance is consolidated in P09; P00-T006 actual host adapter work remains open.

Operation probes: trusted host adapters may pass an operations mapping to launch. Network fixture reads require a known digest and host-enforced endpoint allowlist/limits; archive transfer checks returned bytes; MCP ping checks request identity; private GitHub permission metadata is REPORTED at most. No automatic remote write is performed, and no generic callback or account name is proof of actual host acceptance. See docs/evidence/P00-P01-operation-locks.md for fixture coverage and limitations.


### 選用網路探測（P00-T006）

本地 `doctor`、`env` 預設不連網。需要驗證實際網路能力時，明確執行 `srf --workspace <本機工作區> doctor --network` 或 `srf --workspace <本機工作區> env --network`。它只讀取固定公開 HTTPS README fixture 並核對 SHA-256，不傳送工作區資料、帳密或使用付費 API；無需 GitHub 帳號。成功僅證明該 fixture 可讀，不能證明所有網站、搜尋或 AI 工具可用。失敗為 UNKNOWN，可繼續離線流程，不自動重試，不要求更換網路。下載、MCP、GitHub 寫入的能力仍獨立驗證。


### 統一宿主操作綁定（開發者介面）

可信宿主整合可將實際 transport callable 傳入 `HostBindings(fetch=..., transfer=..., exchange=..., read_repository=..., repository=...)`，再透過 `host_adapter.launch(host, confirmed_language=..., bindings=...)` 啟動。不要從商品或交接 JSON 反序列化 callable 或權限。所有操作都可省略；提供 read_repository 時必須同時指定 repo；Github metadata 查詢另需 github_opt_in=True。不得同時提供 operations，亦不得與 probes 的同名操作重疊。實際外部 transport 的 timeout、權限與 endpoint 白名單由可信整合負責。下載回讀使用無私人資料的隨機合成 ZIP；MCP 只 ping 既有授權 session；GitHub 只查 metadata，不建立分支或寫入。結果 probe_scope 限定證據範圍，host_acceptance 保持 NOT_RUN 直到真實宿主驗收。無綁定時維持文字降級；本輪沒有宣稱任何第三方宿主已安裝或通過。


### 共用任務模式路由（SRF-MODE-ROUTE/1）

以 `srf --workspace WORKSPACE mode-route --idea "產品構想"` 查詢建議模式。選用 `--references` 表示已有參考文件（非讀取證明）；`--mode DISCOVER` 等明確選擇優先於推斷。支援 DISCOVER、CREATE、REFERENCE_INTAKE、BATCH、CONVERT、UPGRADE、AUDIT、REPAIR、BENCHMARK、RELEASE、MAINTAIN。回應含下一步、第一份資源、先決條件與建議模式；不產生任務或授權。Native launch 接受 has_references / requested_mode；CLI 與 GUI Controller 共享核心。離線 HTML v1 草稿仍限自動 DISCOVER/CREATE/REFERENCE_INTAKE。進階模式實際執行與權限另外核實，所有商品生產、付費工具、發行及遠端寫入仍需各自授權。


### 可用環境實測（P00-T006 工程驗收）

P00 的 HTTPS、實際 Chromium ZIP 回讀、MCP SDK 本地 stdio 初始化／ping、GitHub 公開 metadata 讀取與預期拒絕公開交接皆有 CI 證據。MCP QA 使用獨立環境，不是購買 AI API 或把外部 AI 宿主認證為可用。實際 ChatGPT、Codex、Claude、WorkBuddy 等適配留 P04，私人儲存庫和 Owner 裝置驗收留 P09。參見 docs/evidence/P00-live-closeout.md。


### Python 套件乾淨安裝

在新 venv 與套件根目錄執行：

```sh
python -m pip install --require-hashes --only-binary=:all: -r packaging/requirements-runtime.lock -r packaging/requirements-build-backend.lock
python -m pip install --no-build-isolation --no-deps .
python -m pip check
srf --workspace WORKSPACE entitlements
snowrealm-skill-fac --workspace WORKSPACE init example
srf --workspace WORKSPACE progress example
```

Linux Python 3.10–3.13、Windows/macOS 3.12 已驗收；其他版本或架構未宣稱通過。舊 requirements-runtime-linux-py313.lock 為歷史版本快照，新安裝使用 hash lock。Native builder 額外工具另驗收。job.progress 與 progress 指令輸出 STORED_LEDGER_ONLY，不代表獨立品質驗收。audit-log 為本機歷史，新 protocol request ID 以 SHA-256 保存，舊紀錄不自動改寫。


## Local desktop workbench and short CLI names (P03)

Use `srf --workspace WORKSPACE --license LICENSE gui` for the licensed Tk desktop workbench. The Jobs tab preserves the existing task overview. Operations offers 13 independent module routes and eight categories, with fields derived from the shared CLI parser. Select a module to see its scope, then choose a service; selection alone neither creates a job nor grants production authority. For a standalone pricing scenario choose pricing and supply the economics JSON; for competitor research choose competitor and use the research brief/record flow. Research observations, actual market collection and commercial decisions retain the original evidence rules.

Short CLI names (same handler/gates): discover = research-brief; create = init; handover = handover-text; validate = artifact-verify; test = acceptance-report; audit = quality-check; build = delivery-package; release = release-package; report = quality-summary. Use each command's --help for required arguments. adapt HOST --language LANGUAGE [--module MODULE] provides an entitled advisory adaptation plan, not an installed or verified third-party host. No shell interpolation, no local HTTP listener. File paths are explicitly selected and existing core protections apply. Actual third-party host integration, full independent domain functionality, saved module sessions, full i18n and Owner-device acceptance remain their original later tasks.


## Native forms, module sessions and shared ledger

See [INTERFACES.md](INTERFACES.md). Installed CLI native-turn --language CODE --module MODULE uses a localized menu; without confirmed language only the selector appears. form-schema OPERATION --language CODE shows the exact typed fields and text fallback. form-run FILE requires exact operation confirmation and existing protected handler gates. module-open MODULE --language CODE, module-run SESSION FORM.json --revision REV, module-status and module-action support independent local sessions without product jobs. Batch preview/run accepts JSON or the documented restricted YAML subset with Professional entitlement, hash-bound confirmation and read-only domain operations. ledger JOB returns the shared locked snapshot; save its actual JSON and explicitly load it into the offline browser Ledger viewer. It is historical, not live or independent evidence. Actual AI host installs, full i18n and Owner devices remain later acceptance.


## Host delivery candidates and pure text

See [HOST-DELIVERY.md](HOST-DELIVERY.md). Use host-profile HOST or host-matrix for documented delivery and explicit NOT_RUN capability status. For reviewed development source, packaging/build_host_kit.py supports manual files/text and six native candidates; project installation is explicit, create-only, and does not trigger the host. Check actual platform UI and eligibility. The pure text host-text route uses language selection and independent module menus without asserting tool execution. Optional offline HTML supports 15 main interface and product languages; actual RTL and touch emulation passed; desktop/full localization remains incomplete. No commercial release or automatic installation on your machine.

## 使用者安裝與診斷

See [USER-GUIDE](USER-GUIDE.md) and [TROUBLESHOOTING](TROUBLESHOOTING.md). Python 3.10+ compatible versions are selected by capability, not one fixed minor version. Native and npm native bridge do not require external Python. The bounded doctor diagnostic distinguishes missing PATH, missing dependencies, unsupported versions and execution failures; no automated PATH modification.
