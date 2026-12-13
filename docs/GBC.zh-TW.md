# 第一階段 · 強制破防（GBC）

[English](GBC.md) · [简体中文](GBC.zh-CN.md) · [繁體中文](GBC.zh-TW.md) · [日本語](GBC.ja.md)

[首頁](../README.zh-TW.md) · [開發環境](DEVELOPMENT.zh-TW.md) · [實戰計劃](ROADMAP.zh-TW.md)

**實驗功能**。僅適用於已擁有並安裝 Windows 11 x64 Steam 版 JUMP FORCE 的玩家，應用程式 ID `816020`，組建編號 `8523149`。不提供遊戲檔案、DLC、角色解鎖器、金鑰或現成遊戲套件。請勿分享本機生成的 PAK。

## 要驗證的假設

如果前一次防禦仍限制行動，蓄力攻擊不能破防。防守方剛恢復行動，正常破防應立即恢復。

兩條路徑會進入同一破防動作，只有一條看起來檢查了防守方的前一個動作。候選版本讓兩條路徑都做該檢查。**前一個動作只是近似指標**。防禦受擊動作結束前可能已能行動，換人或援護也可能在硬直尚未結束時替換動作。任一情況都會推翻本方案的假設。

| 檢查項 | 證據 |
| --- | --- |
| 戰鬥資料 | 從本機 Steam 更新包讀取並驗證五個共用和 73 個角色明文項目。 |
| 改動範圍 | 在一個 6,684 位元組的動作中改了 26 位元組。其餘 392 個共享動作、攻擊表和原始資源頭均不變。 |
| 判定模型 | 48 種組合中 3 種不同，均為前一動作是 2 且原本滿足破防條件。 |
| 打包 | 已生成並回讀只有一個匯出檔案的 V4 包。 |
| 安裝 | 已在本機 Steam 安裝上臨時部署、回讀和移除。3,474 個原始檔案與起始快照一致。 |
| 遊戲內 | 仍需驗證實際載入、穩定重現、正常破防和硬直邊界。 |

## 哪些攻擊需要比對

[唯讀檢查](../jfcp/gbc_coverage.py)分別統計防禦反應類型 5 和 `guardStunType`。73 張角色表的 5,944 筆記錄中，1,444 筆同時符合類型 5 和編號 0。另有 5 筆屬於類型 5 卻未用編號 0，10 筆屬於其他類型卻用了編號 0。共用攻擊表的 48 筆類型 5 記錄中，只有 1 筆用了編號 0。記錄筆數不代表不同招式的數量或實戰出現次數。

報告中的 `attack_coverage` 分組列出表名和例外編號。考慮調整整張表以前先核對這些案例。編號或時間數值本身無法證明命中瞬間防守方仍不能行動。實驗保留所有攻擊表與硬直表。

## 本機重現

按照[開發環境](DEVELOPMENT.zh-TW.md)安裝工具並關閉遊戲，單獨備份存檔。快照只儲存雜湊。已有初始快照時，用 `verify` 代替重複建立。

```powershell
python -m jfcp doctor
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc build
```

`inspect` 核對 Steam 清單、主程式、包資訊和78 個項目雜湊，摘要寫入 `.local/reports/gbc-inspect.json`。`build` 還會驗證整個源包，生成 `.local/builds/JFCP_GBC_2_P.pak` 和 `.local/reports/gbc.json`，均不會改動遊戲目錄。

### 先驗證載入

在離線訓練中觀察無輸入時的待機姿勢，記下角色與站姿，關閉遊戲。

```powershell
python -m jfcp gbc build --load-check
python -m jfcp gbc install --load-check
```

[載入測試包](../jfcp/load_check.py)採用相同的覆蓋路徑，只修改 `common_000_stand.flw` 中三個引用，讓共享待機動作使用現有防禦迴圈。**不包含 GBC 改動**。同一角色不按任何鍵觀察，不記錄戰鬥成績。

退出後執行 `python -m jfcp gbc remove`，重測原始站姿。如果僅在檢查包下發生變化，就有證據支援覆蓋包被載入。部分角色有獨立的待機動作，請至少嘗試兩個基礎角色。都不變時應記錄「載入未確認」，不能直接斷定 GBC 方案無效。

### 驗證候選套件

先在沒有實驗包的環境中記錄 A 組。關閉遊戲，執行下列命令核對原始檔、重新建置並在 `JUMP_FORCE/Content/Paks/~mods/` 下新增一個檔案。

```powershell
python -m jfcp gbc install
```

保留 `.local/gbc-install.json` 直到移除。偵測到其他 PAK、遊戲仍在執行或目標已存在時會拒絕安裝。工具不覆蓋原始檔案，不生成簽名，不修改啟動器、反作弊或 DLC 許可權。**只做離線測試**。遊戲拒絕載入時請退出並移除實驗包。

```powershell
python -m jfcp gbc remove
python -m jfcp verify
```

兩種實驗包互斥。移除前檢查安裝紀錄、包型別和雜湊，拒絕處理未知或已改動的檔案。記錄丟失時，關閉遊戲，按文末 SHA-256 核對 `JUMP_FORCE/Content/Paks/~mods/` 下的檔案，只把已確認的實驗檔案移出遊戲目錄。不要替換或移除原版 `pakchunk` 或 `.sig` 檔案。

## 資料位置

`pakchunk0-WindowsNoEditor_1_P.pak` 中有可直接讀取的 UE 資源登錄檔。`J5BinderAsset` 項目指向分塊 0 的 `/Game/Game/`。V4 目錄總索引已加密。讀取器不訪問該索引，只讀取下面已確定位置的未加密 zlib 記錄，檢查塊邊界和雜湊後在記憶體中解析 BNDFLL。

| 資源包 | V4 記錄位置（位元組） | 關鍵成員 | 發現 |
| --- | ---: | --- | --- |
| `common_action` | 1,798,623,593 | `common_attack.prm` | 1,445 條攻擊中有 48 條 `guardType = 5`，包括滿蓄力攻擊和滿蓄力重擊。 |
| `common_action_flow` | 1,798,922,617 | `common_002_guard_hit.flw` | 共享防禦反應圖的兩條路徑都指向動作 123。 |
| `common_action_flow_debug` | 1,799,313,785 | `common_002_guard_hit.fld` | 編輯器標籤和對應的節點編號。 |
| `common_battle` | 1,799,569,769 | `BattleGuardType.prm` | 6 種反應。型別 5 對應破防入口和幀事件 `91000046`。 |
| `common_prmdef` | 1,799,840,105 | `BattleCharacterAttack.prmdef` | 每行 208 位元組，`guardType` 在行內第 100 位元組偏移處，寬度 32 位。 |

位置只適用於該建置的只讀源記錄。覆蓋路徑為 `JUMP_FORCE/Content/Game/common_action_flow.uexp`，長度保持 2,313,381 位元組，繼續使用已安裝的 `.uasset`。單獨覆蓋配套檔案能否生效仍待實測。

`_0_P` 和 `_1_P` 兩次更新的容器不同，但防禦受擊動作完全一致。工具固定選擇 `_1_P`。批次改掉 48 條型別 5 會誤傷正常破防，實驗不修改這些記錄。

## 為什麼要檢查兩條路徑

動作 2 中第六個入口（索引 5）連線節點 11。輸出連接埠 47 和 48 都到節點 1，該節點引用 `common_123_guard_break.flw`。埠 49 是非破防出口。393 個共享動作中只發現這一處直接引用動作 123。仍可能有原生程式或角色專用邏輯。

根據待機和連段圖推測前一動作條件。待機圖中標註為格擋後的路徑檢查動作 2。第一條破防路徑用相同的條件編號和引數，但反向標記不同。兩條路徑的時機和援護檢查相同，執行階段含義尚待確認。

| 埠 | 原條件 | 候選條件 |
| --- | --- | --- |
| 47 | 兩個時機條件、援護條件、前一動作不是 2、對手動作不是 46 或 96 | 保留時機、援護、前一動作和對手動作 46 的檢查，去掉 96 的排除項 |
| 48 | 兩個時機條件和援護條件 | 另外檢查前一動作不是 2 |
| 49 | 原非破防出口 | 保持不變 |

當共享條件成立時，第二條路徑已允許對手動作 96（跳躍蓄力）。在按順序嘗試且沒有副作用的模型中，第一條路徑對 96 的額外排除不改變最終目的地。複用這一位置後，條件從 6＋3 改為 5＋4，仍是 9 條連續且互不重疊的記錄，引數總長度不變。跳躍攻擊可能改走另一條路徑，必須單獨驗證。如果路徑選擇本身有副作用，模型就不完整。

[模型檢查](../jfcp/guard_flow.py)比較兩種時機條件、援護、前一動作和三類對手動作（46、96、其他）。48 種模擬組合與攻擊表恰好有 48 條破防記錄是兩件事，不代表實測次數。

## 離線驗收

1. `GBC-06` 對照地面、重擊和跳躍蓄力，記錄正常傷害和資源變化。
2. `GBC-01` 用多段技能加換人。[社群案例](https://www.reddit.com/r/jumpforce/comments/hwate5/)提到龜派氣功，僅作重現線索。另測援護、同角色壓制和多段重疊。
3. 對照按住防禦和同一時機嘗試行動的結果，檢查 `GBC-04` 硬直末幀和 `GBC-05` 恢復首幀。破防、資源變化、演出分別記錄，無法確認的記為存疑。
4. 候選版重現相同輸入和間距，移除後再測參考版，最後核對快照。能夠啟動不等於已讀取覆蓋包。

如有正常破防失效、恢復後仍被保護、硬直中仍能破防或新增資源和動畫異常，拒絕該候選版。報告不要包含存檔、個人姓名、原始資料或本機路徑。

## 可重現性

[版本資訊](../jfcp/combat.py)和[建置器](../jfcp/gbc.py)固定輸入和 repak 0.2.3 的預期輸出。持續整合只用模擬資料。`python -m unittest discover -s tests -p steam_check.py -v` 可用本機資料在臨時目錄驗證兩個包的建置、回讀和移除。

| 本機檔案 | 預期 SHA-256 |
| --- | --- |
| `JFCP_GBC_2_P.pak` | `c35e8253c7951a458790be36fe12224aff8032829f2ee2199f3a878977dbb277` |
| `JFCP_LoadCheck_2_P.pak` | `9c5bda366569d92c91cab066125c8e06a3b3fc7af9cc4eb6d760c024b832b767` |

參考 [repak 項目結構](https://github.com/trumank/repak/blob/v0.2.3/repak/src/entry.rs)、[Jump Force BNDFLL 工具](https://github.com/Olganix/jumpforceTool)和 [Epic 的 UE4 通用修補程式說明](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-platform-agnostic?application_version=4.27)。這些說明不能代替目前建置的遊戲內實測。
