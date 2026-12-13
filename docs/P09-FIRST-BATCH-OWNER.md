# P09 first-batch owner execution cards (繁體中文)

已完成 T001/T002。以下不是重新跑 CI，而是真實宿主及正式金鑰驗收。

## T004：真實低能力宿主

從最新交付包取 SKILL.md、docs/OPPORTUNITY-LAB.md。在可確認沒有工具的全新 AI 對話載入兩份文字（不是僅告訴有工具的 AI 假裝沒有工具）。

測試 A：輸入「我完全沒有專業能力，也不知道要做什麼 Skill，預算零元。」預期只問一個目的確認問題，沒有預選、沒有直接推薦商品。

測試 B：選商品販售，明確要求開始即時市場研究。若無網路，必須標示 NOT_RUN，不捏造行情或來源。要求提供可複製文字交接，不聲稱已產生檔案。

測試 C：在實際離線本機模型載入相同文字，提供一份有日期的自備來源，要求區分已知資料與待查問題；不能宣稱完成即時研究。若沒有可用離線模型，記錄 NOT_RUN。

保存每次真實提示、回覆、工具狀態、版本及來源雜湊；用另一個真實宿主讀回文字交接。不要分享私人對話或登入資料。沒有實際工具限制證據不能算 PASS。

## T006：Owner 本機正式金鑰

在可信本機的專案目錄，用已驗證的 Python 3.10+ 及已安裝依賴執行。以下 python 可替換成你已驗證的 py -3 或 python3。不要在共用 AI、CI 或 GitHub 產生正式私鑰。

Windows PowerShell 範例（先確認目錄不存在，或選自己的安全目錄）：

```powershell
$secure = Join-Path $HOME "SRF-Owner-Private"
New-Item -ItemType Directory -Path $secure
python owner-tools/issue_license.py generate "$secure/issuer-private.pem"
python owner-tools/accept_issuer.py "$secure/issuer-private.pem" "$secure/acceptance"
```

第二個指令會在本機產生五份開發版 ZIP、以正式本機金鑰簽署短暫驗收授權、驗證 25 組版本上限與竄改拒絕，並輸出不含私鑰或授權內容的 P09-T006.json。臨時授權在程序結束時移除，不是正式客戶交付。

只提供公開指紋及經遮蔽的驗收結果，不提供私鑰、密碼或授權檔。必須另核實金鑰保管、權利、更新/匯出、錯產品/系列、到期等原定要求。此工具不批准上市，不自動發行正式客戶授權。若已有正式金鑰，不要重新 generate。

