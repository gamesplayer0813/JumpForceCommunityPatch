# Jump Force 社群修補程式

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[快捷選單](docs/MENU.zh-TW.md) · [玩家回饋清單](feedback/README.zh-TW.md) · [路線圖](docs/ROADMAP.zh-TW.md) · [開發環境](docs/DEVELOPMENT.zh-TW.md) · [語言設定](docs/LANGUAGES.zh-TW.md) · [回報問題](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat-zh-TW.yml)

> **僅支援 Windows 11 x64 的 Steam 版，必須已擁有並安裝遊戲。**
>
> 本專案不提供遊戲本體、任何遊戲檔案、DLC 或 DLC 角色解鎖器。使用 DLC 角色需要你的 Steam 帳號已擁有對應內容。

這是《JUMP FORCE》的非官方社群專案。優先處理強制破防（GBC），現有戰鬥問題修完並透過迴歸測試後，再考慮新角色。

[gamesplayer0813](https://github.com/gamesplayer0813) 負責專案方向、優先順序和玩法取捨。**目前由 OpenAI Codex 承擔開發工作**，包括工具、測試和文件，未來也可能有其他 AI 參與。

> **Steam 3.02 · 組建 `8523149`**。本機已有其他啟動器，透過 Steam 啟動後已驗證暫時離線包能在遊戲內生效。尚未驗證純原版啟動器。請保留主控台直到清理完成，勿手動複製產生的 PAK。

## 快捷選單與 CAC 預設

依照[安裝說明](docs/MENU.zh-TW.md)準備後，雙擊 [Launch-JFCP.cmd](Launch-JFCP.cmd)。選「離線對戰」、勾選 GBC 實驗再啟動。照常選人後，劇情允許時自動開啟櫃台，無須走路。選「快捷選單」則先進入遊戲內選單。「線上對戰」由 Steam 啟動，不載入暫時補丁。

快捷選單顯示時會隱藏大廳背景，底層 3D 地圖仍會載入。任務、商店、強化和 J 技能鑑賞使用原版介面。啟動器可依 CAC 儲存、切換配招與外觀，也可組合成套。遊戲內直接換人和自動套用尚未實作。

[縮短開場影片](docs/MENU.zh-TW.md) · `python -m jfcp intro status` · `python -m jfcp intro restore`

**固定條件練習**。選「離線對戰」，在確認視窗切換「離線模式」。GBC 用 3 對 1 測換人和支援，亞斯塔用 1 對 1 測追蹤。先選 A 組，再單獨啟動 B 組。「準備 A/B 記錄表」僅建立並核對本機套件和空表，不啟動遊戲。[練習步驟](docs/MENU.zh-TW.md#practice) · 新場次待實測。

[GBC 自動測試](docs/BATTLE.zh-TW.md) · 按兩下 [Check-GBC.cmd](Check-GBC.cmd) 執行六組本機模擬，無須啟動遊戲。[Arm-GBC.cmd](Arm-GBC.cmd) 供先進入離線大廳、再鎖定電腦的實機壓制測試。從鎖定狀態直接啟動仍未取得完整對戰結果。

## 修復順序

1. **強制破防（GBC）**。在破防攻擊命中前，如果防守方還被前一次防禦硬直鎖住，就不能被破防。恢復行動後，正常蓄力破防依舊有效。換人、援護、同角色壓制都用同一判定。
2. **亞斯塔的 Black Meteorite**。優先重現貼身、牆邊和小幅高低差導致的異常落空。保留原有射程和有效閃避，先區分追蹤、碰撞、受身和演出觸發問題。
3. **其他戰鬥異常**。一次驗證一項，保留重現步驟、修復前後記錄和復原方法，防止後續改動讓舊問題重現。

## 語言設定

工具和離線記錄表提供簡體中文、繁體中文、英文和日文。記錄表右上角可直接切換。命令列範例為 `python -m jfcp --lang zh-TW doctor`，也可以指定 `zh-CN`、`en` 或 `ja`。

Steam 可選英文、簡中和繁中。要試用日文選單與字幕，請先在 Steam 將本遊戲設為 **English**，再於啟動確認視窗選「日本語」。已在遊戲中看到日文介面，部分標籤仍為英文，劇情字幕尚未全程驗證。配音不變。詳見[語言說明](docs/LANGUAGES.zh-TW.md)。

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
python -m pip install -r requirements-menu.txt
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
```

自動識別失敗時可用 `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` 指定實際路徑。首次快照會讀取整個遊戲安裝資料夾，之後用 `python -m jfcp verify` 核對檔案變化。快照記錄目前狀態，不能代替備份，也不能證明安裝是原版。

`survey` 只篩查個別檔案。參考版本的 `Movies/SkillAsset` 中 170 個資源都引用了 MP4，不能把它們當成技能引數。如果有獲准使用的獨立資源，可將副本按原有相對路徑放進 `.local/exports/`，再用 `python -m jfcp survey --exports` 檢查型別和配套檔案。報告位於 `.local/reports/exports.json`，型別標記只提供調查線索。

## GBC 實驗

`python -m jfcp gbc charge` 核對蓄力判定。`python -m jfcp offline build --guard` 僅產生本機套件，`python -m jfcp offline play --start offline --guard` 啟動一次離線測試。詳見 [GBC 測試記錄](docs/GBC.zh-TW.md)。

**一組受控測試通過。** 對持續防禦的電腦，單獨滿蓄力可破防，第一拳被擋後立即接滿蓄力無法破防，留出收招時間後又可正常破防。測試以腳本固定時序。換人、援護與恢復首格仍待實測。測 GBC 時先關閉亞斯塔追蹤。產生的套件只可留在本機。

## 許可與署名

本專案原創內容可自由使用、修改、銷售和再發布，也允許用於閉源專案。對外分享本作品或包含、改編其內容的作品時，請在**鳴謝、說明頁或 README** 中明確署名 **gamesplayer0813**，例如

> Jump Force Community Patch by gamesplayer0813

私用無需公開署名。無需另行署名 AI。完整條款見[自定義署名許可](LICENSE)。遊戲資源、商標和第三方工具仍歸各自權利人所有。

[繁體中文授權譯文](docs/LICENSE.zh-TW.md)
