# SnowRealm Skill Factory 使用手冊（繁體中文）

## 1. 選擇使用方式

AI 對話是新手的預設入口。解壓交付包，將 SKILL.md 和當前步驟需要的文件載入 AI，不必一次貼上所有文件。輸入「啟動 SnowRealm Skill Factory」，依提示選語言和目的。沒有 Skill 構想也可以；個人使用不會自動進入商業研究。

原生 CLI 和 npm 橋接是選用方式：依交付包標示的 OS/CPU 選擇，先核對官方提供的 SHA-256。原生 CLI 不需 Python；npm 方式需要 Node 20 以上，但不需 Python。開發候選 tarball 尚未發布 Registry。不得把候選名稱當成已上架 npm 套件。

## 2. CLI 起步

Windows PowerShell 使用 .\srf.exe --workspace "C:\Users\你的帳號\SRF" doctor；macOS/Linux 使用 ./srf --workspace "$HOME/SRF" doctor。執行檔名稱以交付包為準。不要關閉作業系統安全保護來執行未驗證下載。已安裝到 PATH 可改用 srf。工作區使用絕對路徑；也可由使用者明確設定 SRF_WORKSPACE。不要把私密資料放進公開 repo。

常用指令（WORKSPACE 換成你的絕對路徑）：

```sh
srf --help
srf --workspace WORKSPACE doctor
srf --workspace WORKSPACE env
srf --workspace WORKSPACE entitlements
srf --workspace WORKSPACE init example
srf --workspace WORKSPACE status example
srf --workspace WORKSPACE next example
```

如已安裝 Codex 或 Claude Code CLI，可先用 srf hosts list，再由使用者確認是否執行 hosts add/update/remove。MCP 註冊使用 srf --workspace WORKSPACE mcp-host add codex --yes，或 claude-code；移除需同一工作區。不要任意覆寫同名設定。真實宿主相容性仍需驗收。

## 3. 從構想到交付

選擇個人使用、學習或販售 → 探索問題 → 確認需求 → 評估可行性或市場 → 批准製作範圍 → 建立商品任務 → 測試 → 修復 → 交付。任何市場研究與正式製作都依實際授權進行。每款商品有自己的待辦及驗收證據，不能把模擬測試說成真人實測。

沒有 GitHub 帳號不影響基本使用。沒有檔案工具時，請 AI 逐份提供可複製的內容，使用 tools/community-skill-packager.html 離線產生 ZIP。沒有網路時不要宣稱已完成即時市場研究。

## 4. 版本、更新與安全

Community 無需 Factory 付費授權，進階功能依合法授權與版本政策判斷。更新前備份工作區，使用相同套件管理器更新，不要刪除原工作區或手動混合版本。保留舊包與雜湊以便復原。正式發布需要獨立審查及人工批准。詳見 TROUBLESHOOTING.md。
