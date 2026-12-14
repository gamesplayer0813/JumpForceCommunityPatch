# 開發環境

[English](DEVELOPMENT.md) · [简体中文](DEVELOPMENT.zh-CN.md) · [繁體中文](DEVELOPMENT.zh-TW.md) · [日本語](DEVELOPMENT.ja.md)

[首頁](../README.zh-TW.md) · [測試計劃](ROADMAP.zh-TW.md) · [語言設定](LANGUAGES.zh-TW.md)

> **Steam 3.02 · 組建 `8523149`**。本機已有其他啟動器，透過 Steam 啟動後已驗證暫時離線包能在遊戲內生效。尚未驗證純原版啟動器。請保留主控台直到清理完成，勿手動複製產生的 PAK。

## Windows 11 x64

僅支援 Windows 11 x64 客戶端和已擁有、已安裝的 Steam 版 JUMP FORCE。專案不提供遊戲檔案、DLC 或 DLC 角色解鎖器。使用 DLC 需要對應的 Steam 許可權。

使用 Git 和 x64 CPython 3.11 至 3.14。`requirements-menu.txt` 包含選單編譯相依項目，`requirements-intro.txt` 用於選用的短片頭。UAssetGUI 需要 [.NET 8 桌面執行階段 x64](https://dotnet.microsoft.com/en-us/download/dotnet/8.0)。回饋頁和測試記錄可直接用瀏覽器開啟。

```powershell
git clone https://github.com/gamesplayer0813/JumpForceCommunityPatch.git
Set-Location JumpForceCommunityPatch
python -m pip install -r requirements-menu.txt
python -m pip install -r requirements-intro.txt
python -m jfcp setup
python -m jfcp doctor
python -m jfcp probe
python -m jfcp snapshot
```

自動定位失敗時，用 `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` 指定實際目錄，該目錄應包含 `JUMP_FORCE` 和 `Engine`。倉庫放在遊戲目錄外。路徑只寫入 `.local/config.json`，再次顯式指定即可更換。

安裝指令碼把 [repak 0.2.3](https://github.com/trumank/repak/releases/tag/v0.2.3) 和 [UAssetGUI 1.1.0](https://github.com/atenfyr/UAssetGUI/releases/tag/v1.1.0) 放入 `.local/tools/`，使用 [toolchain.py](../jfcp/toolchain.py) 固定的 SHA-256 驗證下載和可執行檔案。再次執行會複用透過驗證的工具。無需全域性安裝或修改 PATH。升級時先審查上游版本和雜湊，再更新並重跑測試。

## 語言和平臺

`--lang zh-CN`、`--lang zh-TW`、`--lang en`、`--lang ja` 分別選擇工具的簡體中文、繁體中文、英文、日文。[遊戲文字](LANGUAGES.zh-TW.md)單獨設定。操作前檢查 Windows 11 x64 客戶端，拒絕 Windows 10、Windows Server 和其他平臺。持續整合環境只驗證獨立元件和平臺限制。文件和離線記錄表可獨立查閱。

## 命令

指令前加 `python -m jfcp`。請先閱讀[啟動器指南](MENU.zh-TW.md)，`offline play --start offline --guard` 僅供離線測試。

| 命令 | 功能 |
| --- | --- |
| `setup [--game PATH]` | 檢查 Steam 目錄，安裝工具、模擬打包並儲存路徑。 |
| `doctor` | 檢查工具雜湊、組建編號、6 個 V4 包尾和非空簽名檔案，並報告額外資源包和已知的備用啟動器。不會驗證數字簽名。 |
| `tools` | 安裝或修復便攜工具，無需遊戲資料。 |
| `smoke` | 使用模擬資料打包並回讀 V4 資源包。 |
| `survey [--exports]` | 篩查遊戲 Content 或 `.local/exports/` 的獨立檔案，清單寫入 `.local/reports/`。 |
| `probe [--all]` | 在副本上匯出、重建一個或全部獨立媒體資源，核對 SHA-256。 |
| `snapshot [name]` | 將遊戲目錄內所有檔案的相對路徑和 SHA-256 存到 `.local/snapshots/`，預設名為 `initial`，不覆蓋舊快照。 |
| `verify [name]` | 重新計算雜湊，出現新增、缺失、改動或版本變化時返回非零狀態。 |
| `pack NAME` | 驗證並打包 `.local/stage/NAME` 下的自有內容。 |
| `text audit` / `text status` | 檢查已安裝的選單和字幕資源，或讀取語言偏好。 |
| `text preview LANG` / `text set LANG` / `text restore` | 預覽、應用或還原目前使用者的遊戲文字語言。應用或還原前關閉遊戲。 |
| `gbc inspect` | 檢查固定版本的共享戰鬥資料和兩條破防路徑。 |
| `gbc actors` / `gbc charge` | 核對角色獨立流程和相鄰判定時段。 |
| `menu play` / `menu backup` | 開啟本機啟動器或備份最近的存檔。 |
| `offline build` / `offline play` | 產生核對過的離線候選，或啟動暫時工作階段。兩項戰鬥實驗預設關閉。 |
| `offline pair --start gbc-lab` / `offline pair --start asta-lab` | 核對成對的本機套件，建立空白[練習記錄表](MENU.zh-TW.md#practice)，不安裝。實測時用 `offline play` 搭配同一入口，只有 B 組分別加 `--guard` 或 `--tracking`。 |
| `battle check` / `battle report` | 執行六組資源模擬，或重新產生本機報告。 |
| `battle run` / `battle suite` | 嘗試單場或整套離線自動對戰。請先看[鎖定與大廳條件](BATTLE.zh-TW.md)。 |
| `offline status` / `offline restore` | 檢查工作階段或在遊戲退出後還原中斷的工作階段。 |
| `gbc build` / `gbc build --load-check` | 舊版研究包。單獨使用防禦流程會誤擋自由狀態下的滿蓄力。 |
| `gbc remove` / `menu remove` | 僅移除有記錄且核對一致的舊包。 |

建立或對照快照前關閉遊戲並等 Steam 更新完畢。快照包含現有模組，不能替代備份。主動升級後可用 `snapshot after-update` 建立新基準。

## 驗證範圍

本機參考版本的 Steam 應用程式 ID 為 `816020`，組建編號 `8523149`，程式含 UE 4.19 標記。6 個 V4 包的總索引均已加密。包尾資訊不能證明修補程式已載入。專案不分發遊戲檔案、金鑰、修改版程式或第三方工具。

已驗證 Movies 下 191 個獨立的 `.uasset` 檔案。UAssetGUI 1.1.0 將零長度文字表導成 `null`，直接重建會產生差異。僅當直接回讀不一致且 `GatherableTextData` 為 `null` 時，檢查器才嘗試將它改為空陣列 `[]`。191 份副本隨後都與原雜湊一致。可查閱 [UAssetAPI 讀寫實現](https://github.com/atenfyr/UAssetAPI/blob/v1.1.0/UAssetAPI/UAsset.cs)和[本機檢查邏輯](../jfcp/toolchain.py)。

[GBC 候選](GBC.zh-TW.md)核對防禦流程、滿蓄力釋放分支和成對攻擊記錄，無須媒體編輯器。實測結束後，3,474 個檔案與本機快照完全一致。

## 區分影片和戰鬥資料

`survey` 找到 187 個 MP4 引用、3 個媒體播放器標記和 1 個媒體紋理標記。`Movies/SkillAsset` 的 170 個檔案都引用了 MP4。沒有獨立的 `.uexp` 檔案。此命令不會開啟 PAK。

將有權使用的獨立資源副本按原有目錄結構放在 `.local/exports/`，執行 `python -m jfcp survey --exports`。`.local/reports/exports.json` 只記錄相對路徑、是否存在配套的 `.uasset` 和型別提示，不包含檔案內容。

[Olganix 的 jumpforceTool](https://github.com/Olganix/jumpforceTool) 介紹了帶 `BNDFLL` 標記的部分 `.uexp` 檔案。篩查器會標記相關檔案及 `.prm`、`.prmdef`、`.frmd`、`.asb`、`.apb` 等線索。標記可能偶然出現或缺失，需透過實際行為對照確認用途。

## 打包實驗

實驗名稱可用小寫字母、數字、短橫線和下劃線。把自有的已烘焙資源放入獨立目錄，例如

```text
.local/stage/gbc-01/JUMP_FORCE/Content/Example/
    Test.uasset
    Test.uexp
```

執行 `python -m jfcp pack gbc-01`。允許獨立的 `.uasset`，但 `.uexp`、`.ubulk` 必須有同名主檔案。請帶齊配套資源。工具無法推斷所有依賴關係或驗證資源內部功能，會拒絕無關檔案、空檔案和連結。

通用 `pack` 在 `.local/builds/` 下產生掛載點為 `../../../` 的 V4 包和雜湊清單。工作階段僅使用經審查的規則和已核對的本機來源，不接受外部套件路徑。

## 開發者檢查

```powershell
python -m unittest discover -s tests -v
node --check playtest/app.js
node --check menu/app.js
node feedback/render.cjs --check
node --test tests/playtest.test.js tests/feedback.test.js tests/menu.test.js tests/timing.test.js
python -m unittest discover -s tests -p steam_check.py -v
```

先在測試環境執行 `python -m pip install -r requirements-menu.txt`。持續整合僅使用模擬資料。網頁測試需要 Node.js 22 或更新版本。Windows 11 x64 可執行 `python -m jfcp tools` 設定打包工具。最後一行為選用的本機整合測試，會讀取已安裝的 Steam 資源，核對角色目錄和 Lua 路徑，僅在暫存目錄建置、安裝與移除實驗包。不會啟動 Steam 或遊戲。

私有匯出、錄影、Steam 清單、設定備份和本機 PAK 必須留在 Git 外。釋出前檢查 `git diff --cached --stat`。分享經過檢查的觀察結果和時間點，提交合並請求時註明 AI 貢獻。
