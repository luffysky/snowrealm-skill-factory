# SnowRealm Skill Factory | 專案接手手冊

## 先確認實際狀態

- Repo: `luffysky/snowrealm-skill-factory`, branch `main`.
- 以 GitHub 最新 HEAD、TODO.md 和實際程式為準。本文件不是授權或驗收證據，也可能落後於後續提交。不要假設新對話可以讀到舊工作區或記住完整歷史。
- 本次基準 commit `a2a124bd5a110971974979778fe51adc6a11de40`，其後接入強制發行品質閘門與 review request v2。用 GitHub 取得實際 HEAD，避免試圖在 commit 內容內記載自身 SHA。
- 正式工程：33/115（28.70%）。P00 7/10、P01 6/14、P02 6/11、P03 2/13、P04 1/11、P05 6/11、P06 3/11、P07 2/12、P08 0/10、P09 0/12。僅代表 TODO 中的已驗收工程項目，不等於產品可售。以 TODO 實際計數更新。
- 最新本地驗證：415 Python tests OK、12 browser groups PASS。證據：docs/evidence/P07-release-gate.md。真實模型、平台、獨立審查與正式發行尚未完成。

## 使用者已確定的方向

完整商用 v1.0，不以 MVP 結案；每輪提交必須同步更新 HANDOVER.md（基準 commit、真實測試、TODO 計數、阻塞及下一批），不可只依賴對話記憶。固定 P00–P09 及 115 個穩定 ID，不為進度新增 Phase 或灌水。主要工作採整批實作、針對性測試、里程碑完整回歸、提交 GitHub、更新 TODO 和證據。先完成工廠，不另外建 SnowRealm Skill 網站、金流或客服中心。商業報告/宣傳不是工程驗收。不得宣稱未驗收商品已上架。

- 本地 CLI、Windows EXE、macOS App、Linux、桌面 GUI；手機和平板只要求既有 AI 宿主 AI Native，HTML 可選，沒有必要另做行動 App 或 PWA。
- 五種版本：Community、Creator、Professional、Studio、Enterprise。每版獨立 ZIP；開發包、買家包、owner issuer 分離。現有版本為開發 series 0.2。正式金鑰僅在可信 owner 機器生成與保管；不得放進 repo、共用 AI 或客戶包。純文字/公開本地程式不能提供防竄改 DRM。
- 不強制付費 API 或 GitHub。預設 ECO、按需載入、先讀摘要、確定性工作交給腳本；無用量遙測標 UNKNOWN，不編造 token 或帳單。額外費用需明確批准。
- 核心完成後全面 i18n。首次先選母語並確認；介面、對話、研究、商品、文件語言和目標市場分開。15 語系 en zh-TW zh-CN ja ko es pt fr de id vi th hi ar ru，阿拉伯文 RTL。現有選單不是完整翻譯。
- 同大版本免費更新，保留歷史及資料，不強制安裝；更新機制尚未完成。未授權商品生產、無真實驗收或 reviewer，不可發行。

## 恢復與測試

1. 取得最新 HEAD 與 tree。可直接 git clone；若 DNS 不通，使用使用者提供的對應 commit ZIP，或可用的 GitHub connector 取得完整檔案。不要將 ZIP 檔名當作內容證明。
2. 解壓至獨立乾淨工作區，拒絕越界/重複/符號連結；核對每個 Git blob SHA-1（`blob <byte_length>\0<bytes>`）及路徑和遠端 tree。工作區可能在新對話消失。
3. 在 repo root 依 pyproject 安裝已批准依賴，執行 `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v`（Linux GUI 測試需 Xvfb）。執行 `python tests/browser_smoke.py`。若工具/依賴不可用，記錄 BLOCKED/NOT_RUN，不能假報通過。
4. 先讀 TODO 與本輪相關文件：docs/QUALITY-LAB.md、docs/PRODUCT-ENGINEERING.md、docs/DELIVERY.md、docs/EDITION-DELIVERY.md、docs/SAHP.md、docs/MOBILE-I18N.md。只讀當前工作需要的模組。
5. 提交已驗證變更，包含測試、證據及本輪更新的 HANDOVER.md。Git connector 可建立 tree、commit，使用 expected SHA 避免覆蓋他人變更。核對遠端與已測試內容；若沒有提交權限或本地驗證環境，明確說明。備份只含 repo 應交付的追蹤檔案，不含 secrets、測試私鑰、環境快取或客戶資料。

## 下一批工作（以 TODO 為準）

1. P07：強制品質評分已接入正式發行入口，review request v2 綁定原始觀察與重算報告；T011 已勾選。仍需真實同模型同工具 A/B、免費競品對照、獨立 reviewer、平台觸發及相容性、人工安全 REVIEW 清除政策、實際修復重測。下一批優先 P01/P02 可在本地實測的授權入口、工作區隔離與 CI，再處理真實宿主及商用品質。
2. P01/P02：完整直接入口授權防繞過、工作區鎖、依賴鎖定、CI、敏感資料與真實交接。正式 key custody 仍需 owner 配合。
3. P05/P06/P08：實際市場研究/批准、原創商品生產、權利及買家交付/更新，避免擴張範圍。P09 首款 Market Intelligence Pro 需完整實際生產驗收。
4. P03/P04：完整 GUI、各宿主實際安裝/操作、能力降級和 native builds；後做全面 i18n、手機宿主、新手和完整正式商用驗收。缺少宿主或真實使用者時列為阻塞，不偽造 PASS。

## 新對話可貼的指令

「接續 luffysky/snowrealm-skill-factory 的 main。先讀取最新 HANDOVER.md、TODO.md，核對 HEAD 與最新 ZIP 或原始碼，依原定順序實作、測試、提交並更新證據。不要增加網站金流，維持完整 v1.0 目標。只有實際驗收的項目才勾選。」
