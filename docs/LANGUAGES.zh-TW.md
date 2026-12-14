# 語言設定

[English](LANGUAGES.md) · [简体中文](LANGUAGES.zh-CN.md) · [繁體中文](LANGUAGES.zh-TW.md) · [日本語](LANGUAGES.ja.md)

[首頁](../README.zh-TW.md) · [開發環境](DEVELOPMENT.zh-TW.md) · [測試紀錄表](../playtest/index.html)

**修補程式命令僅支援 Windows 11 x64，必須已擁有並安裝 Steam 版 JUMP FORCE。** 工具、記錄表和遊戲文字可以各自選擇不同的語言。

| 語言 | JFCP 語言代碼 | 遊戲設定 | 本機 STXT 標記 |
| --- | --- | --- | --- |
| 英文 | `en` | `en` | EN |
| 簡體中文 | `zh-CN` | `zh-Hans` | CN |
| 繁體中文 | `zh-TW` | `zh-Hant` | TW |
| 日文 | `ja` | `ja` | JA |

## 工具和記錄表

命令列預設跟隨 Windows 顯示語言，找不到相符語言時使用英文。`--lang` 優先於環境變數 `JFCP_LANG`，`auto` 表示跟隨系統。例如，`python -m jfcp --lang ja text preview en` 用日文顯示遊戲文字切換為英文的預覽。在 PowerShell 中執行 `$env:JFCP_LANG = "zh-TW"` 可將目前工作階段的工具語言設為繁體中文。

記錄表首次開啟時跟隨瀏覽器語言。右上角手動選擇後，瀏覽器會在允許本機儲存時記住選擇。介面與 Markdown 報告同步切換。JSON 保留原有場景編號、結果和玩家備註，可直接匯入舊記錄。

## 本機文字對照

依[啟動程式說明](MENU.zh-TW.md)設定好 [Launch-JFCP.cmd](../Launch-JFCP.cmd)，開啟後選擇「文字對照」。選擇「選單與物品」「大廳與劇情」「角色台詞」或「試玩台詞」，可輸入四種語言中任一種的詞語或台詞片段。劇情結果可能含有劇透。

工具按需讀取已核對安裝套件中的一個類別，依表名和項目編號對齊四種語言。完全相符的項目優先，超過八筆時可輸入較長的片段。搜尋時忽略大小寫、空格、換行和全形半形差異，顯示時保留原文。空白項目會明確標示。本機服務只在記憶體保留目前類別，不記錄搜尋歷程，也不匯出遊戲文字。

此功能供手動查閱。不會辨識螢幕，也不會切換遊戲內選單、即時字幕或配音。

## 遊戲選單和字幕

遊戲文字請在關閉遊戲後透過 **Steam 收藏庫 → JUMP FORCE → 內容 → 一般 → 語言** 切換。已在 Steam 3.02 的標題畫面驗證英文、簡中及繁中。日文未列為可選介面語言。

**暫時離線文字**適用於組建 `8523149`。先在 Steam 將本遊戲設為 **English**。開啟 [Launch-JFCP.cmd](../Launch-JFCP.cmd)，選擇離線目的地，在啟動確認視窗選跟隨 Steam（英文）、簡中、繁中或日文。選單與字幕於該次啟動時一起切換。日文也能用以下指令啟動

```powershell
python -m jfcp offline play --start home --text ja
```

其他選項為 `--text zh-CN`、`--text zh-TW`、`--text steam`。英文容器的空間足以放下其他三種語言，非英文底本可跟隨 Steam。工作階段不改 Steam 設定、配音、地區或 INI。退出後等待清理即可恢復底本。舊版 INI 實驗須另外還原。

**實機結果**顯示標題、選人、技能名稱、大廳標籤、離線櫃台和訓練規則都出現日文。部分狀態欄仍為英文。劇情字幕與字形還須全程核對。下方 INI 指令屬於獨立診斷。

Steam 設為簡中時，分別測試 `Language=ja`、`-language=ja`、`-language=en` 和 `-language=zh-Hant`，標題皆維持簡中。遊戲退出後將 INI 檔案還原至變更前的內容。以下指令僅供實驗。`text status` 會區分使用者選擇及已掛載的語言。兩次成功透過 Steam 切換語言時，已掛載值仍為舊值。若設定與備份逐位元組相同，還原指令只清除過期記錄，不重寫設定。

1. `python -m jfcp text status` 顯示 Steam 語言和使用者設定，兩者都不能單獨證明遊戲中實際顯示的語言。
2. `python -m jfcp text audit` 檢查本機語言表，只把統計和語言標記寫入 `.local/reports/text-audit.json`。
3. `python -m jfcp text preview ja` 只做預覽。把 `ja` 換成表中任一程式碼即可。
4. 關閉遊戲後執行 `python -m jfcp text set ja`，再從 Steam 啟動遊戲。工具不會代為啟動。
5. 再次關閉遊戲後可換成其他語言，或執行 `python -m jfcp text restore` 還原。還原前請保留 `.local/game-text/restore.json`，不要上傳。

工具只管理 `%LOCALAPPDATA%\JUMP_FORCE\Saved\Config\WindowsNoEditor\GameUserSettings.ini` 中 `[Internationalization]` 下的 `Language`。首次修改會備份原設定，連續切換也能一次恢復。還原會保留後來改過的其他選項。如果語言鍵已被其他程式改動，工具會拒絕覆蓋，請先檢查目前設定和備份。備份含私人設定。

`Culture`、`Locale`、音訊設定、Steam 偏好、存檔、DLC 和原始遊戲套件均保持不動。[Epic 的 UE4 語言與地區說明](https://dev.epicgames.com/documentation/en-us/unreal-engine/managing-the-active-culture-at-runtime?application_version=4.27)介紹了這些獨立設定。遊戲自身仍可能覆蓋 UE4 的通用偏好。

## 資源核對和限制

每種語言都有 515 張表，其中系統文字 112 張、大廳和劇情 303 張、角色臺詞 94 張、試玩臺詞 6 張。四種版本的 40,544 個項目編號一致，12,788 項在各版本中均為空。不能僅憑空項認定缺少翻譯。

| 版本 | 非空項目 | 其他版本有文字而此版本為空 | 系統選單 |
| --- | ---: | ---: | ---: |
| EN | 27,627 | 129 | 120/120 |
| CN | 27,574 | 182 | 120/120 |
| TW | 27,584 | 172 | 120/120 |
| JA | 27,728 | 28 | 120/120 |

[工作階段建置工具](../jfcp/game_overlay.py)讀取本機四類文字，按編號對齊並逐條回讀。日文使用現有對應句與技能名補了 10 處空缺。簡繁中文各補 120 個外觀編號和 3 條社群譯文。回退英文的項目都在系統表中，涉及平台資訊、預留文字與聲明，日文 9 條、簡中 40 條、繁中 30 條。每種語言的兩項字型參照無法保證所有字形完整。

[Steam 語言表](https://help.steampowered.com/en/wizard/HelpWithGameTechnicalIssue?appid=816020)分別列出介面語言和日語配音。日文選單屬於社群實驗。JFCP 不散布原版文字或語音檔。

依次檢查標題畫面、系統選單、大廳對話、開啟字幕的配音場景和戰鬥臺詞，記錄缺字、溢位、備用語言和配音變化，再還原對照。如果遊戲忽略該偏好，可使用 [Steam 的單個遊戲語言選項](https://help.steampowered.com/zh-tw/faqs/view/4984-C127-121D-B3F2)選擇正式支援的語言。無需改 Steam 清單或帳號地區。
