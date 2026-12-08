# SnowRealm Skill Factory | 專案接手手冊

## 2026-12-08 串流中斷接續（最高優先）

已確認本輪中斷前 main 為 b4bb38410a728c3cfbb17ff249cf923ce769bd10，正式 36/115（31.30%）。本次交接只更新文件，不把未提交程式算為完成。遠端上一個完整工程驗證是 433 Python / 13 browser；本地找回的未提交批次紀錄為 440 Python OK（21.340s）/ 13 browser PASS。已讀取原始測試紀錄及核對 128 個未變動檔案的 Git blob 摘要 8d6ead259ba2c72c；本次交接未重跑測試。

另交付使用者 SnowRealm-Factory-PENDING-P01-b4bb384.zip（SHA256 91aa402d274b72149e0f5acf8df469882dbb9cbb2c967d3a581d91193d86fc1c）。這是未提交的增量恢復包，不是完整產品。包含 overlay/ 下十個原始碼／測試／依賴檔、manifest.json 及 evidence/ 三份紀錄。若本地工作區消失，先取得最新版 main，確認無同檔衝突，再核對 manifest，將 overlay/ 疊到乾淨 repo。不要用舊工作區的 TODO/HANDOVER 或其他舊文件覆寫 main。重新跑完整回歸，再按實際驗收結果更新 TODO/HANDOVER/evidence，提交程式。若已有人提交相同變更，核對 blob 後跳過重複工作。不要聲稱這十個檔案已推送。

待恢復的批次：Catalog 每次修改驗證授權、直接入口測試（真實臨時簽章、過期、跨 series、竄改）；CLI 遮蔽操作日誌與錯誤分類、audit-log；日誌失敗不誤報操作回滾；Linux/Python 3.13 八個依賴版本快照及 wheel 離線安裝記錄。版本快照非 hash lock、非跨平台乾淨安裝；完整 P01-T002/T007/T011/T013/T014 仍未正式完成。先完成該批次，然後 P00/P01/P02 收尾。避免超大工具呼叫，可按小批次核對與提交，但不要縮減工程範圍。

新增已討論的商業方向：P08/P09 記錄商城自動發貨及合法授權碼轉接／實測（先評估預簽授權池等離線方案，不新增金流服務）；同大版本免費更新。國際和中國大陸分區營運，實際商城資格、收款、交付及權限以平台驗證為準。SnowRealm Skill 網站仍延後。此處是待實作規格，不是已通過功能。

## 先確認實際狀態

- Repo: `luffysky/snowrealm-skill-factory`, branch `main`.
- 以 GitHub 最新 HEAD、TODO.md 和實際程式為準。本文件不是授權或驗收證據，也可能落後於後續提交。不要假設新對話可以讀到舊工作區或記住完整歷史。
- 本次基準 commit `641fd2416a57255e9a844b022f9b803760658c0b`，本輪完成操作探測契約、共用工作區原子發布與跨程序鎖定，並記錄生成商品的免費帳號相容原則。用 GitHub 取得實際 HEAD，避免試圖在 commit 內容內記載自身 SHA。
- 正式工程：36/115（31.30%）。P00 9/10、P01 7/14、P02 6/11、P03 2/13、P04 1/11、P05 6/11、P06 3/11、P07 2/12、P08 0/10、P09 0/12。僅代表 TODO 中的已驗收工程項目，不等於產品可售。以 TODO 實際計數更新。
- 最新本地驗證：433 Python tests OK、13 browser groups PASS。證據：docs/evidence/P00-P01-operation-locks.md。真實模型、平台、獨立審查與正式發行尚未完成。

## 使用者已確定的方向

完整商用 v1.0，不以 MVP 結案；每輪提交必須同步更新 HANDOVER.md（基準 commit、真實測試、TODO 計數、阻塞及下一批），不可只依賴對話記憶。固定 P00–P09 及 115 個穩定 ID，不為進度新增 Phase 或灌水。主要工作採整批實作、針對性測試、里程碑完整回歸、提交 GitHub、更新 TODO 和證據。先完成工廠，不另外建 SnowRealm Skill 網站、金流或客服中心。商業報告/宣傳不是工程驗收。不得宣稱未驗收商品已上架。

- 本地 CLI、Windows EXE、macOS App、Linux、桌面 GUI；手機和平板只要求既有 AI 宿主 AI Native，HTML 可選，沒有必要另做行動 App 或 PWA。
- 五種版本：Community、Creator、Professional、Studio、Enterprise。每版獨立 ZIP；開發包、買家包、owner issuer 分離。現有版本為開發 series 0.2。正式金鑰僅在可信 owner 機器生成與保管；不得放進 repo、共用 AI 或客戶包。純文字/公開本地程式不能提供防竄改 DRM。
- 生成商品優先支援可達成承諾的免費 AI 帳號；售前揭露最低工具／方案需求、降級限制及實測狀態。購買 Skill 不等於購買 AI 訂閱或 API 額度。
- 不強制付費 API 或 GitHub。預設 ECO、按需載入、先讀摘要、確定性工作交給腳本；無用量遙測標 UNKNOWN，不編造 token 或帳單。額外費用需明確批准。
- 核心完成後全面 i18n。首次先選母語並確認；介面、對話、研究、商品、文件語言和目標市場分開。15 語系 en zh-TW zh-CN ja ko es pt fr de id vi th hi ar ru，阿拉伯文 RTL。現有選單不是完整翻譯。
- 同大版本免費更新，保留歷史及資料，不強制安裝；更新機制尚未完成。未授權商品生產、無真實驗收或 reviewer，不可發行。

- Owner 最新決策：所有需要本人親自測試、提供私人帳號／設備或正式批准的驗收集中 P09；P00–P08 先完成開發及工程測試，不逐輪要求 Owner 操作。詳見 TODO.md 的分流規則及 P09 對照表。可自行完成的實測不能延後，無法實測須保留 NOT_RUN 或 BLOCKED；正式發行標準不變。

## 恢復與測試

1. 取得最新 HEAD 與 tree。可直接 git clone；若 DNS 不通，使用使用者提供的對應 commit ZIP，或可用的 GitHub connector 取得完整檔案。不要將 ZIP 檔名當作內容證明。
2. 解壓至獨立乾淨工作區，拒絕越界/重複/符號連結；核對每個 Git blob SHA-1（`blob <byte_length>\0<bytes>`）及路徑和遠端 tree。工作區可能在新對話消失。
3. 在 repo root 依 pyproject 安裝已批准依賴，執行 `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`（Linux GUI 測試需 Xvfb）。執行 `python tests/browser_smoke.py`。若工具/依賴不可用，記錄 BLOCKED/NOT_RUN，不能假報通過。
4. 先讀 TODO 與本輪相關文件：docs/QUALITY-LAB.md、docs/PRODUCT-ENGINEERING.md、docs/DELIVERY.md、docs/EDITION-DELIVERY.md、docs/SAHP.md、docs/MOBILE-I18N.md。只讀當前工作需要的模組。
5. 提交已驗證變更，包含測試、證據及本輪更新的 HANDOVER.md。Git connector 可建立 tree、commit，使用 expected SHA 避免覆蓋他人變更。核對遠端與已測試內容；若沒有提交權限或本地驗證環境，明確說明。備份只含 repo 應交付的追蹤檔案，不含 secrets、測試私鑰、環境快取或客戶資料。

## 下一批工作（以 TODO 為準）

1. 優先收尾 P00-T006：T007/T010 已完成語言入口及低能力工程驗收；已加入網路雜湊、下載回讀、MCP ping、GitHub 權限區分等探測契約；真實外部綁定操作仍待執行。Owner 實機及帳號驗收留 P09；不可把模擬回呼當作真實宿主驗收。
2. P01/P02：T006 共用工作區與鎖定已驗收，接續授權入口、依賴鎖、CI、交接與敏感資料測試；正式金鑰與 Owner 實際帳號驗收集中 P09。
3. 依序收尾 P03–P08 的介面、宿主、商機、商品生產、品質及交付；先做核心，後做全面 i18n。P07 強制品質閘門已接入，但真實模型與競品測試、獨立評審及安全 REVIEW 清除政策仍待驗證。所有可自行執行的實測不可推給 Owner。
4. P09 集中真實設備、帳號、非工程師操作、首款 Market Intelligence Pro、真實外部測試、獨立評審、金鑰及最終批准。先準備完整驗收包及逐步指南；未完成的必要項目禁止發行。

## 新對話可貼的指令

「接續 luffysky/snowrealm-skill-factory 的 main。先讀取最新 HANDOVER.md、TODO.md，核對 HEAD 與最新 ZIP 或原始碼，依原定順序實作、測試、提交並更新證據。不要增加網站金流，維持完整 v1.0 目標。只有實際驗收的項目才勾選。」
