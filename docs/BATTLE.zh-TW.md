# GBC 自動對戰測試

[English](BATTLE.md) · [简体中文](BATTLE.zh-CN.md) · [繁體中文](BATTLE.zh-TW.md) · [日本語](BATTLE.ja.md)

[安裝說明](MENU.zh-TW.md) · [判定原理與手動複測](GBC.zh-TW.md) · [開發環境](DEVELOPMENT.zh-TW.md)

限已擁有並安裝 Steam 版 JUMP FORCE 的 Windows 11 x64 用戶端，組建編號 `8523149`。請先依安裝說明設定環境。僅供離線使用。請勿分享暫存套件、記錄檔、存檔或遊戲檔案。

## 目前驗證結果

2026-12-14 在已有其他啟動器的電腦上，從 Windows 鎖定狀態透過 Steam 啟動三次。遊戲主程序三次都開啟了測試套件，均未收到大廳腳本回呼。保留原片頭並傳入 `-unattended` 的一次也未進入可驗證的對戰。現有資訊無法區分標題或選角等待與遊戲內 Lua 檔案介面無法使用。**從鎖定狀態直接進入對戰尚未成功，已確認實戰結果為 0 場。** 先進入大廳再鎖定的入口已通過模擬，待實機確認。

## 無須開啟遊戲的回歸測試

按兩下 [Check-GBC.cmd](../Check-GBC.cmd)，或在儲存庫根目錄執行以下命令。第一、二行擇一，第二行還要求每次取樣都處於鎖定狀態。最後一行只重新產生摘要。

```powershell
.\.venv\Scripts\python.exe -m jfcp battle check
.\.venv\Scripts\python.exe -m jfcp battle check --locked
.\.venv\Scripts\python.exe -m jfcp battle report
```

程式讀取已驗證的本機 Steam 資料，建立六個暫存套件，讀回動作流程與 Lua，為遊戲回呼提供模擬輸入。每組都核對單次開戰許可、記憶體記錄和實際磁碟記錄。不會啟動 Steam、部署至遊戲目錄、讀取存檔或接管桌面。

| 場景 | A 原版防禦規則 | B 候選規則 |
| --- | --- | --- |
| `neutral` 單獨地面蓄滿力 | 破防 | 破防 |
| `pressure` 第一拳被擋後立即接滿蓄力 | 破防 | 保持防禦 |
| `recovered` 第一拳被擋後完整收招再攻擊 | 破防 | 破防 |

鎖定狀態下六組模擬均符合預期。另從候選套件核對 68 張攻擊表的 142 條初段變更。155 條滿蓄力時間軸有 145 條可配對，10 條未配對。模擬假設接觸成立、破防檢查位於有效時間窗內，並以前一個動作代表硬直。實際可行動首幀、[換人與支援](GBC.zh-TW.md#practice)仍待實測。

## 在遊戲裡試一場

[Arm-GBC.cmd](../Arm-GBC.cmd) 啟動 B 組連續壓制測試。請先退出其他遊戲工作階段。照常通過標題、選角並進入**離線大廳**。看到主控台提示大廳就緒後，手動按 Win + L。工具只讀取 Windows 的鎖定狀態，不會鎖定、解除鎖定、輸入密碼、按鍵、點選或模擬手把。新手劇情、安裝未完成或連線至大廳伺服器時不會要求開戰。

```powershell
.\.venv\Scripts\python.exe -m jfcp battle run --variant B --case pressure --wait-for-lock --timeout 420
.\.venv\Scripts\python.exe -m jfcp battle run --variant A --case neutral --locked
.\.venv\Scripts\python.exe -m jfcp battle suite --locked
```

- `run` 預設執行 A 組 `neutral`。`--wait-for-lock` 在收到大廳就緒和鎖定訊號後才發出單次許可。`--locked` 要求啟動前已鎖定，過程中若偵測到解鎖，該次鎖定測試無效。兩項互斥。
- `suite` 每個條件分別啟動 A、B，一次一局。遇到無法判定的場次即停止。預設等待主程序 120 秒，再等大廳 240 秒。`--timeout` 可將後者改為 45 至 600 秒。選用 `--short-intro` 需另裝片頭相依套件。
- 測試使用紐約場地，悟空對防禦型貝吉達，單局 25 秒，經驗與金幣設為零。腳本會進入指定動作，略過手動按鍵蓄力。請勿用此測試套件進入一般對戰或連線對戰。
- 啟動前備份已寫入磁碟的存檔。工具只要求本次啟動且路徑、工作階段和程序識別資訊一致的遊戲正常關閉，不強制結束。若遊戲仍在執行，請保留主控台，正常退出遊戲。中斷後先關閉遊戲，再執行 `python -m jfcp offline restore`。遊戲仍可能自動儲存，工具不覆寫存檔。

## 查看證據

摘要位於 `.local/reports/gbc-auto/summary-zh-TW.md`。每次檢查使用獨立目錄。資源模擬寫入 `checks.json`，實機嘗試寫入 `result.json` 與 `events.log`。鎖定狀態按間隔取樣。讀取套件、進入大廳、要求開戰與實際觀察到結果分別記錄。

只有記錄到本次許可、指定出招順序、明確結果訊號、返回大廳和清理成功才會判定實機結果。訓練 AI 保留原防禦回呼。動作 123 或其結束訊號 174 表示破防，非破防出口後的訊號 175 表示保持防禦。訊號動作僅供測試，可能影響後續畫面。AI 回呼序號無法當作幀數。沒觀察到破防不能推斷防住。沒有訊號、順序不符、相互矛盾或中斷時請保留「無法判定」。

結束代碼 0 表示所選檢查完成且符合預期，1 表示未完成、無法判定、實測不符或環境錯誤。查看摘要本身不會重跑對戰。

[Windows 工作階段狀態](https://learn.microsoft.com/en-us/windows/win32/api/wtsapi32/ns-wtsapi32-wtsinfoex_level1_w)用於判斷鎖定狀態。[檔案使用查詢](https://learn.microsoft.com/en-us/windows/win32/api/restartmanager/nf-restartmanager-rmgetlist)只核對本機測試程序對指定檔案的存取。
