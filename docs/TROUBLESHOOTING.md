# 安裝與環境故障排除（繁體中文）

## 先選擇是否需要 Python

AI 對話、離線 HTML、原生執行檔與 npm 原生橋接均不要求另外安裝 Python。只有選用 Python 原始碼／wheel 入口才需要相容 Python。最低 3.10；不是固定 3.12 或 3.13。較新版本是否完整相容取決於依賴、平台及實際測試。

### Windows PowerShell

```powershell
Get-Command python, python3, py -ErrorAction SilentlyContinue
py -0p
py -3 --version
python --version
```

### macOS / Linux

```sh
command -v python3
command -v python
python3 --version
```

只需要其中一個真正可執行的相容入口。Windows 的 Microsoft Store alias 不代表已安裝 Python。若 PATH 找不到，但已知安裝位置，可直接用完整執行檔路徑，例如 PowerShell 的 & "C:\完整路徑\python.exe" --version。不要重新安裝已有的相容版本。

## 診斷結果

使用 srf --workspace WORKSPACE doctor 或 env，查看 runtime.python_diagnostic。原生模式回報 PYTHON_NOT_REQUIRED；Python 模式會檢查當前執行檔、PATH、Windows Launcher 和常見安裝路徑。

| 代碼 | 解決方式 |
| --- | --- |
| PYTHON_READY | 找到版本符合最低需求且可定位依賴的 PATH 入口；仍需實際 smoke |
| PYTHON_PATH_MISSING | 找到可用的非 PATH 入口；使用完整路徑或自行確認加入 PATH |
| PYTHON_NOT_FOUND | 有限搜尋沒有找到；檢查自訂安裝位置，不能斷言完全未安裝 |
| PYTHON_VERSION_UNSUPPORTED | 選擇 3.10 以上相容 Python 3 |
| PYTHON_DEPENDENCY_MISSING | 使用相同 Python 建立隔離 venv，安裝依賴 |
| PYTHON_EXECUTION_FAILED | 檢查執行檔損壞、alias、環境衝突 |
| PYTHON_PERMISSION_DENIED | 檢查檔案權限與系統政策，不要直接停用安全保護 |
| PYTHON_NOT_REQUIRED | 使用原生入口，無須修復 Python |

若連 srf 都無法啟動，先執行上述作業系統指令；doctor 本身不能在完全無執行環境時運行。工具不會自動修改 PATH、安裝 Python、刪除版本或更動全域環境。多個環境的結果會分別列出，請選定同一個 interpreter 執行 pip、venv 與 CLI。

Python 原始碼安裝：在已解壓的可信套件根目錄，用選定的 Python 指令加上 -m venv .venv；再以 .venv/bin/python（Windows 為 .venv\Scripts\python.exe）執行 -m pip install --require-hashes --only-binary=:all: -r packaging/requirements-runtime.lock -r packaging/requirements-build-backend.lock，再執行 -m pip install --no-build-isolation --no-deps . 與 -m pip check。離線且未事先下載 wheels 時，改選原生或 AI 對話路徑。

若依賴沒有對應平台 wheel，保留原環境，選擇已驗證的相容入口。網路、GitHub、AI 宿主、檔案讀寫與 Python 是不同能力，不可混為一談。求助時提供錯誤代碼、OS、版本與經遮蔽的訊息，不要貼帳密或完整私人路徑。
