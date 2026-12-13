# Jump Force 社群修補程式

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[快捷選單](docs/MENU.zh-TW.md) · [玩家回饋清單](feedback/README.zh-TW.md) · [路線圖](docs/ROADMAP.zh-TW.md) · [開發環境](docs/DEVELOPMENT.zh-TW.md) · [語言設定](docs/LANGUAGES.zh-TW.md) · [回報問題](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat-zh-TW.yml)

> **僅支援 Windows 11 x64 的 Steam 版，必須已擁有並安裝遊戲。**
>
> 本專案不提供遊戲本體、任何遊戲檔案、DLC 或 DLC 角色解鎖器。使用 DLC 角色需要你的 Steam 帳號已擁有對應內容。

這是《JUMP FORCE》的非官方社群專案。優先處理強制破防（GBC），現有戰鬥問題修完並透過迴歸測試後，再考慮新角色。

[gamesplayer0813](https://github.com/gamesplayer0813) 負責專案方向、優先順序和玩法取捨。**目前由 OpenAI Codex 承擔開發工作**，包括工具、測試和文件，未來也可能有其他 AI 參與。

> **Steam 3.02 實測結果**。未簽章的選單 PAK 導致用戶端在執行 Lua 前退出。獨立檔案測試仍顯示原版選角畫面和 3D 大廳。工具已阻止安裝未簽章套件，包括 GBC 和站姿檢查。請勿手動複製產生的 PAK 到遊戲目錄。舊版使用者請退出遊戲後依安裝項目執行 `python -m jfcp menu remove` 或 `python -m jfcp gbc remove`。

## 快捷選單與 CAC 預設

依[說明](docs/MENU.zh-TW.md)設定後，按兩下 [Launch-JFCP.cmd](Launch-JFCP.cmd) 可以查看模式指引、備份遊戲存檔、依角色儲存及切換本機配招與外觀。啟動程式透過 Steam 開啟原版。遊戲內仍需選角、前往櫃檯。遊戲內直接換角、自動套用預設和 GBC 修正尚未生效。

本機檔案支援將配招與外觀組合成一套，一次切換。「文字對照」可查閱已安裝遊戲中同一選單或字幕的四種文字，包含日文。

[縮短開場影片](docs/MENU.zh-TW.md) · `python -m jfcp intro status` · `python -m jfcp intro restore`

## 修復順序

1. **強制破防（GBC）**。在破防攻擊命中前，如果防守方還被前一次防禦硬直鎖住，就不能被破防。恢復行動後，正常蓄力破防依舊有效。換人、援護、同角色壓制都用同一判定。
2. **亞斯塔的 Black Meteorite**。優先重現貼身、牆邊和小幅高低差導致的異常落空。保留原有射程和有效閃避，先區分追蹤、碰撞、受身和演出觸發問題。
3. **其他戰鬥異常**。一次驗證一項，保留重現步驟、修復前後記錄和復原方法，防止後續改動讓舊問題重現。

## 語言設定

工具和離線記錄表提供簡體中文、繁體中文、英文和日文。記錄表右上角可直接切換。命令列範例為 `python -m jfcp --lang zh-TW doctor`，也可以指定 `zh-CN`、`en` 或 `ja`。

遊戲文字請在關閉遊戲後透過 **Steam 收藏庫 → JUMP FORCE → 內容 → 一般 → 語言** 切換。已在 Steam 3.02 的標題畫面驗證英文、簡中及繁中。日文未列為可選介面語言。[實測結果與限制](docs/LANGUAGES.zh-TW.md)。

## 參與測試

請先查看[依優先順序整理的問題與建議](feedback/README.zh-TW.md)。每筆都附上證據、判斷與下一步。在本機開啟 [feedback/index.html](feedback/index.html) 可篩選、重新排序並私下儲存決定。收錄不代表採納。

下載或克隆倉庫後，在本機開啟 [playtest/index.html](playtest/index.html)，保留同目錄的指令碼和樣式。無需註冊或安裝依賴。

- 填寫 Steam 組建編號、雙方陣容、場地、幀率和已有模組。參考版本填 A，另行測試的候選版本填 B，未測試時留空。
- 先測 `GBC-06` 正常蓄力破防，再測 `GBC-01` 技能換人。用同一連段對照 `GBC-04` 硬直末幀和 `GBC-05` 恢復行動首幀。無法判斷時記為「存疑」。
- 亞斯塔先測 `AST-07` 平地對照，再測貼身、牆邊與高低差。左右方向、不同連段和不同站位分開存檔。
- 點選結果按鈕只記錄一次觀察，不會讀取遊戲。儲存 JSON 可繼續記錄。匯出 Markdown 報告後先檢查是否含私人資訊，再決定是否分享。請勿上傳遊戲資源、金鑰或存檔。

## 開發環境

Windows 11 x64 需要 Python 3.11 或更新版本，資源檢查另需 .NET 8 桌面執行階段 x64。進入倉庫目錄後執行以下命令。

```powershell
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
```

自動識別失敗時可用 `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` 指定實際路徑。首次快照會讀取整個遊戲安裝資料夾，之後用 `python -m jfcp verify` 核對檔案變化。快照記錄目前狀態，不能代替備份，也不能證明安裝是原版。

`survey` 只篩查個別檔案。參考版本的 `Movies/SkillAsset` 中 170 個資源都引用了 MP4，不能把它們當成技能引數。如果有獲准使用的獨立資源，可將副本按原有相對路徑放進 `.local/exports/`，再用 `python -m jfcp survey --exports` 檢查型別和配套檔案。報告位於 `.local/reports/exports.json`，型別標記只提供調查線索。

## GBC 實驗

`python -m jfcp gbc inspect` 從已安裝的 Steam 更新包讀取 78 個明文項目，核對動作圖和攻擊表。`python -m jfcp gbc build` 在本機生成實驗包。上述命令均不會改動遊戲目錄。生成的 PAK 包含來自你本機的資源，只能留在本機，請勿分發。

共享動作 `common_002_guard_hit.flw` 中有兩條路徑會進入 `common_123_guard_break.flw`。實驗讓兩條路徑都檢查前一個動作是否為防禦受擊。這個條件只能近似反映防禦硬直，必須實測最後一幀、恢復首幀、普通蓄力以及換人和援護壓制。詳細依據見 [GBC 調查記錄和測試步驟](docs/GBC.zh-TW.md)。

尚未確認可用的安裝方式。本輪僅在暫存資料夾驗證站姿檢查與 GBC 資料。請勿手動安裝到遊戲中。舊版使用者請保留安裝記錄並執行 `python -m jfcp gbc remove` 移除。共用和角色攻擊表檢查均為唯讀。

## 許可與署名

本專案原創內容可自由使用、修改、銷售和再發布，也允許用於閉源專案。對外分享本作品或包含、改編其內容的作品時，請在**鳴謝、說明頁或 README** 中明確署名 **gamesplayer0813**，例如

> Jump Force Community Patch by gamesplayer0813

私用無需公開署名。無需另行署名 AI。完整條款見[自定義署名許可](LICENSE)。遊戲資源、商標和第三方工具仍歸各自權利人所有。

[繁體中文授權譯文](docs/LICENSE.zh-TW.md)
