"use strict";

// One order for the label columns. Saved trials never depend on a column.
const I18n = (() => {
  const languages = ["en", "zh-CN", "zh-TW", "ja"];
  const labels = {
    recoveryFrames: ["Compare recovery after blocking","防住后多久能行动","防住後多久能行動","ガード後の操作復帰を比較"],
    recoveryHint: [
      "Use two constant-rate clips of the same action on the same build. Compare a normal block with a charged hit blocked during prior guard stun. Mark the block, the first frame after hitstop and the first visible response. With no hitstop use the block frame again. If the tested input never responds, mark the last frame observed.",
      "用同版本、同固定帧率的两段录像，对照普通格挡和硬直中防住蓄力攻击后做同一操作的表现。分别标出格挡、打击停顿后首帧和首次可见响应。没有停顿就重复填格挡帧。若尝试中始终没响应，最后一项填观察截止帧。",
      "用同版本、相同固定幀率的兩段影片，比較一般格擋與硬直中防住蓄力攻擊後做相同操作的表現。分別標記格擋、打擊停頓後首格與首次可見回應。沒有停頓就重填格擋格。若始終沒有回應，最後一項填觀察截止格。",
      "同じバージョン・固定フレームレートの 2 本の動画で、通常ガードと硬直中にため攻撃を防いだ後の同じ操作を比較します。ガード、ヒットストップ直後、最初の反応を指定してください。停止がなければガードと同じコマを使います。反応がない場合は観察した最後のコマを指定します。"
    ],
    attemptedAction: ["Defensive input","防守方尝试的操作","防守方嘗試的操作","防御側の入力"],
    stepInput: ["Step","侧步","側步","ステップ"],
    guardInput: ["Guard again","重新防御","重新防禦","再ガード"],
    attackInput: ["Normal attack","普通攻击","普通攻擊","通常攻撃"],
    normalClip: ["Control · ordinary block","对照 · 普通格挡","對照 · 一般格擋","対照 · 通常ガード"],
    protectedClip: ["Trial · protected block","尝试 · 防住蓄力","嘗試 · 防住蓄力","試行 · 崩しを防いだ場合"],
    normalBlock: ["Normal block","普通格挡","一般格擋","通常ガード"],
    protectedBlock: ["Protected block","防住蓄力","防住蓄力","崩しを防御"],
    normalResume: ["After hitstop","停顿后首帧","停頓後首格","停止直後"],
    protectedResume: ["After hitstop","停顿后首帧","停頓後首格","停止直後"],
    normalResponse: ["First response","首次响应","首次回應","最初の反応"],
    trialEnd: ["Response or last frame","首次响应或观察截止","首次回應或觀察截止","反応または観察終了"],
    matchedRecovery: [
      "The prior lock and successful block are confirmed. The attacker stopped. Input timing matches, with no dropped frames or later hits.",
      "已确认前一击的硬直仍在、本次防住且进攻方停手。操作时机一致，没有漏帧或后续命中。",
      "已確認前一擊的硬直仍在、本次防住且進攻方停手。操作時機相同，沒有掉格或後續命中。",
      "直前の硬直中にガードが成立し、攻撃を止めたことを確認。入力タイミングが同じで、コマ落ちや追撃はありません。"
    ],
    needResponseFrames: ["Mark three frames in each clip.","请给每段录像标出三个帧号。","請為每段影片標記三個影格。","各動画で 3 か所を指定してください。"],
    needMatchedRecovery: ["Confirm both blocks and matched inputs.","请确认格挡和操作对照条件。","請確認格擋和操作對照條件。","ガードと入力の比較条件を確認してください。"],
    shortObservation: ["Observation ended before the control responded.","观察时间短于对照的响应时间。","觀察時間短於對照的回應時間。","対照の反応時間より観察が短いため判定保留。"],
    noResponseYet: ["No response by the last frame","截至末帧未响应","截至末格未回應","観察終了まで反応なし"],
    recoveryDelta: ["Response vs. control · {n} frames","响应相对对照 · {n} 帧","回應相對對照 · {n} 格","対照との反応差 · {n} コマ"],
    recoveryBound: ["No response yet · delay > {n} frames","截至末帧未响应 · 比对照晚超过 {n} 帧","截至末格未回應 · 比對照晚超過 {n} 格","観察終了まで反応なし · 対照との差は {n} コマ超"],
    recoveryColumns: [
      "Block → first frame after hitstop → response or end of observation.",
      "格挡 → 停顿后首帧 → 首次响应或观察截止。",
      "格擋 → 停頓後首格 → 首次回應或觀察截止。",
      "ガード → 停止直後 → 最初の反応または観察終了。"
    ],
    recoveryNote: [
      "Δ compares response times after hitstop. Positive means later. A > value is a lower bound. Different block reactions can add time, and a finite clip cannot prove permanent loss of control.",
      "Δ 比较扣除打击停顿后的响应时间，正数表示更晚。> 表示只知道下限。格挡反应不同也会影响时长，有限录像无法证明永久失去操作。",
      "Δ 比較扣除打擊停頓後的回應時間，正數表示較晚。> 表示僅知下限。格擋反應不同也會影響時長，有限影片無法證明永久失去操作。",
      "Δ はヒットストップを除いた反応時間の差です。正の値は遅れ、> は下限です。ガード反応の違いも影響するため、有限の動画だけで操作不能が続くとは断定できません。"
    ],
    frames: ["Compare guard timing","防御硬直逐帧对照","防禦硬直逐格比對","ガード硬直のフレーム比較"],
    caseReview: ["Timing check","时序核对","時序核對","タイミングの確認"],
    needLast: ["GBC-04 requires Δ = −1.", "GBC-04 只计入 Δ = −1 的记录。", "GBC-04 只計入 Δ = −1 的紀錄。", "GBC-04 は Δ = −1 の場合のみ集計します。"],
    needFree: ["GBC-05 requires Δ = 0.", "GBC-05 只计入 Δ = 0 的记录。", "GBC-05 只計入 Δ = 0 的紀錄。", "GBC-05 は Δ = 0 の場合のみ集計します。"],
    needNeutral: ["Neutral requires no earlier hit. Use the counters.", "自由状态没有前一击，请直接用上方计数器。", "自由狀態沒有前一擊，請直接使用上方計數器。", "通常時は直前のガードがないため、カウンターで記録してください。"],
    needLocked: ["Impact must precede recovery.", "本项要求在恢复行动之前命中。", "本項要求在恢復行動之前命中。", "行動再開前に当てる必要があります。"],
    overlapHint: ["Use the first block as frame 0. Enter the offset of the second block and the first free frame in a separate run with only the first hit. The control clip must include both hits.", "以第一次防住为第 0 帧。填入第二次防住的相对帧号，再单独测试只防第一击时的恢复首帧。上方对照录像要包含两次防御。", "以第一次防住為第 0 格。填入第二次防住的相對格數，再單獨測試只防第一擊時的恢復首格。上方對照影片要包含兩次防禦。", "最初のガードを 0 として、2 回目のガードまでのコマ数と、1 発目だけをガードした別試行での行動再開までのコマ数を入力します。上の対照動画は両方をガードしたものを使います。"],
    secondBlockAfter: ["Second block (+ frames)", "第二次防住（+ 帧）", "第二次防住（+ 格）", "2 回目のガード（+ コマ）"],
    singleFreeAfter: ["Recovery after first hit alone (+ frames)", "仅防第一击的恢复首帧（+ 帧）", "只防第一擊的恢復首格（+ 格）", "1 発目だけの行動再開（+ コマ）"],
    needOverlap: ["Check that the locks overlap and only the second remains at impact.", "需证明两段硬直重叠，命中时只剩第二段。", "需證明兩段硬直重疊，命中時只剩第二段。", "硬直が重なり、接触時には 2 発目の硬直だけが残ることを確認してください。"],
    outsideVideo: ["A marker is beyond the clip. Check FPS and frame numbers.", "帧号超出录像长度，请核对帧率和帧号。", "格數超出影片長度，請核對幀率與格數。", "指定位置が動画の範囲外です。FPS とコマ番号を確認してください。"],
    saveUnclear: ["Record as unclear", "记为存疑", "記為存疑", "不明として記録"],
    consistent: ["Matches the rule", "符合判定规则", "符合判定規則", "判定ルールと一致"],
    protectedBreak: ["Guard broke during lock", "硬直未结束就破防", "硬直未結束就破防", "硬直中にガードが崩れた"],
    blockedCharge: ["Normal break failed at recovery", "恢复首帧未能正常破防", "恢復首格未能正常破防", "行動再開時に通常のガードブレイクが失敗"],
    excluded: ["{n} recorded observations fall outside this case. They count as unclear. The report preserves the observations.", "有 {n} 次观察不符合本项时序，计入存疑。报告保留原始表现。", "有 {n} 次觀察不符合本項時序，列為存疑。報告保留原始表現。", "条件外の観測 {n} 件は不明に含めました。実際の結果はレポートに残ります。"],
    timingScope: ["Counts treat off-window clips as unclear. Manual counts have no frame check. A video frame can span multiple simulation steps.", "时序不符的录像计为存疑。手动计数未经逐帧核对。一个录像帧可能跨越多个游戏逻辑帧。", "時序不符的影片列為存疑。手動計數未經逐格核對。一個影格可能跨越多個遊戲邏輯幀。", "対象のタイミングから外れた動画は不明に含めます。手動の記録はコマ未確認です。動画の 1 コマに複数のゲーム更新が含まれる場合があります。"],
    frameHint: ["Use two matched constant-rate clips from the same build. Mark the first blocked hit in both, then the first actionable frame in the control and the charged impact in the attempt. You can also type frame numbers. Only numbers and the result are saved. Stepping is approximate.", "选同一版本、相同固定帧率的两段录像。都先标记第一次防住的帧，再分别标记对照中的恢复首帧和尝试中的蓄力命中帧。也可手填帧号。步进为估算，只保存数值和结果。", "選擇同一版本、相同固定幀率的兩段影片。先標示兩段第一次防住的影格，再分別標示對照中的恢復首格和嘗試中的蓄力命中格。也可手動輸入。逐格定位為估算，只儲存數值與結果。", "同一ビルド、同じ固定フレームレートの動画を 2 本用意します。両方の最初のガードを合わせ、対照の行動可能な最初のフレームと試行のため攻撃の接触を指定します。手入力も可能です。コマ送りは概算で、数値と結果だけを保存します。"],
    controlClip: ["Control · recovery","对照 · 恢复行动","對照 · 恢復行動","対照 · 行動再開"],
    trialClip: ["Attempt · charged hit","尝试 · 蓄力命中","嘗試 · 蓄力命中","試行 · ため攻撃"],
    recordingFps: ["Recording FPS","录像帧率","影片幀率","録画 FPS"],
    controlBlock: ["First block","首次防住","首次防住","最初のガード"],
    trialBlock: ["First block","首次防住","首次防住","最初のガード"],
    firstFree: ["First free frame","恢复首帧","恢復首格","行動可能な最初のコマ"],
    contact: ["Charged impact","蓄力命中","蓄力命中","ため攻撃の接触"],
    markFrame: ["Mark here","标记此帧","標示此格","このコマ"],
    previousFrame: ["Previous video frame","上一帧","上一格","前のコマ"],
    nextFrame: ["Next video frame","下一帧","下一格","次のコマ"],
    matched: ["Same timing, no missing frame and a valid charged break in the control", "已核对时序一致、没有漏帧，且正常蓄力破防有效", "已確認時機一致、未掉格，且正常蓄力破防有效", "タイミングが一致し、欠落がなく、通常のため攻撃でガードを崩せることを確認済み"],
    observed: ["Observed result","实测结果","實測結果","実際の結果"],
    selectResult: ["Select an observation","请选择实际表现","請選擇實際表現","結果を選択"],
    needFrames: ["Mark all four frames for an estimate.","标记四个帧号后显示估算。","標示四個影格後顯示估算。","4 か所を指定すると概算を表示します。"],
    invalidTiming: ["Check frame order, whole numbers and FPS.","请检查帧顺序、整数帧号和帧率。","請檢查影格順序、整數編號與幀率。","コマの順番、整数、FPS を確認してください。"],
    videoFailed: ["Cannot play. Enter frames manually.","无法播放，可手填帧号。","無法播放，可手動輸入。","再生できません。手入力できます。"],
    gapFrames: ["Impact vs. recovery · {n} frames","命中相对恢复 · {n} 帧","命中相對恢復 · {n} 格","行動再開に対する接触 · {n} コマ"],
    deltaNote: ["Negative Δ means the hit preceded recovery. Zero is the first free frame. Unmatched or simultaneous opening hits stay unclear.", "Δ 为负表示命中时尚未恢复，零表示恢复首帧。未核对条件或两次接触同帧时记为存疑。", "Δ 為負表示命中時尚未恢復，零表示恢復首格。條件未確認或兩次接觸同格時記為存疑。", "Δ が負なら行動再開前、0 は行動可能な最初のコマです。条件未確認または最初の攻撃と同時の接触は不明とします。"],
    recordFrames: ["Record one trial","记录一次","記錄一次","1 回記録"],
    suite: ["Test suite","测试类别","測試類別","テスト分類"],
    combat: ["Combat","战斗","戰鬥","対戦"],
    menuChecks: ["Menu & avatars","菜单与角色","選單與角色","メニューとアバター"],
    navigation: ["Navigation","导航","導覽","画面遷移"],
    avatars: ["Avatar profiles","角色档案","角色檔案","アバターの記録"],
    menuSetup: ["Startup conditions","启动条件","啟動條件","起動条件"],
    menuSetupHint: ["Route · language · story progress","入口、语言、剧情阶段","入口、語言、劇情進度","起動先、言語、進行状況"],
    menuNoteHint: ["Screen, input recovery, wait time, slot number. Omit personal data.","记录画面、操作恢复、等待时间和槽位编号。请勿填写个人信息。","記錄畫面、操作恢復、等待時間與欄位編號。請勿填寫個人資訊。","画面、入力の復帰、待ち時間、枠番号。個人情報は含めないでください。"],
    navGoal: ["Record the actual game result. Leave untested cases blank.","请记录游戏内实际表现。未测留空。","請記錄遊戲內實際表現。未測留空。","実際のゲーム画面で確認し、未実施の項目は空欄にします。"],
    localGoal: ["Only the JFCP library changes. Verify persistence in the launcher.","仅改 JFCP 档案。用启动器验证保存结果。","只變更 JFCP 檔案。用啟動程式驗證儲存結果。","変更対象は JFCP 側の記録だけです。ランチャーで保存を確認します。"],
    liveGoal: ["Pending native support. Leave blank until available. A launcher profile switch cannot pass this test.","游戏内功能待实现。可用前留空。启动器切换档案不能算通过。","遊戲內功能尚待實作。可用前留空。啟動程式切換檔案不能算通過。","ゲーム内の機能は未実装です。対応まで空欄にしてください。ランチャーの変更だけでは合格になりません。"],
    pass: ["Pass","通过","通過","合格"],
    fail: ["Fail","失败","失敗","不合格"],
    log: ["Playtest log","对战测试记录","對戰測試紀錄","対戦テスト記録"],
    language: ["Display language","显示语言","顯示語言","表示言語"],
    new: ["New","新建","新增","新規"],
    load: ["Import","导入","匯入","読み込む"],
    save: ["Save JSON","保存 JSON","儲存 JSON","JSON 保存"],
    report: ["Export report ↓","导出报告 ↓","匯出報告 ↓","レポート出力 ↓"],
    build: ["Steam build","Steam 构建号","Steam 組建編號","Steam ビルド"],
    reference: ["Reference · A","参考版本 · A","參考版本 · A","基準版 · A"],
    candidate: ["Candidate · B","候选版本 · B","候選版本 · B","候補版 · B"],
    setup: ["Match setup","对局条件","對戰條件","対戦条件"],
    referenceHint: ["Starting setup + mods","初始环境及已有模组","初始環境及現有模組","初期環境と既存 MOD"],
    candidateHint: ["Patch ID or hash","补丁编号或哈希","修補程式編號或雜湊值","パッチ ID またはハッシュ"],
    setupHint: ["Teams · stage · FPS · side","双方阵容、地图、帧率、站位","雙方陣容、場地、幀率、站位","チーム、ステージ、FPS、立ち位置"],
    coverage: ["Cases with valid trials","已有有效记录的场景","已有有效紀錄的情境","有効な記録がある項目"],
    expect: ["Target","预期","預期","期待する結果"],
    notes: ["Evidence & notes","证据和备注","佐證與備註","確認資料とメモ"],
    noteHint: ["Inputs, spacing, timestamp, last locked frame, first actionable frame, uncertainties…","输入顺序、距离、录像时间点、硬直末帧、可行动首帧、存疑原因…","輸入順序、距離、影片時間點、硬直末幀、可行動首幀、存疑原因…","入力、間合い、動画の時刻、硬直の最終フレーム、行動可能な最初のフレーム、不明な点…"],
    guidance: ["Each click records one trial. Use Unclear for uncertain timing or invalid setups. Compare like-for-like runs only.","每次点击记一次尝试。时序不明或条件不符时记为存疑，不计入有效样本。只比较条件一致的两组。","每次點選記錄一次嘗試。時機不明或條件不符時記為存疑，不列入有效樣本。只比較條件一致的兩組。","クリックごとに 1 回記録します。タイミングが不明な場合や条件が違う場合は「不明」とし、有効回数に含めません。同じ条件で比較してください。"],
    locked: ["Guard holds during pre-existing guard stun, regardless of the attacker.","只要命中前仍被防御硬直锁住，无论攻击来自谁都不能破防。","命中前若仍處於防禦硬直，無論攻擊來自誰都不能破防。","攻撃したキャラに関係なく、直前のガード硬直が残っている間はガードが崩れないこと。"],
    break: ["A normally valid charged guard break still works.","原本有效的蓄力破防仍应生效。","原本有效的蓄力破防仍應生效。","通常ならガードを崩せるため攻撃が引き続き有効であること。"],
    hit: ["Check that a vulnerable target in range is hit consistently. Rule out recovery or invulnerability first.","确认射程内、可受击的目标是否稳定被击中。判定问题前先排除无敌、受身等因素。","確認射程內可受擊的目標能否穩定被擊中。先排除無敵和受身等因素。","無敵や受け身の影響を除き、射程内で攻撃を受ける状態の相手に安定して当たること。"],
    miss: ["Preserve a reliable miss from the reference setup.","参考版本中稳定打空的情况应继续打空。","參考版本中穩定落空的情況應繼續落空。","基準版で確実に外れる条件では引き続き外れること。"],
    validCount: ["{n} valid","{n} 次有效","{n} 次有效","有効 {n} 回"],
    undo: ["Undo","撤销一次","復原上一次","1 回戻す"],
    local: ["Saved in this browser · Export JSON to keep a backup.","已存于当前浏览器。保存 JSON 可另留备份。","已儲存於目前瀏覽器。匯出 JSON 可另存備份。","このブラウザーに保存済みです。JSON でバックアップできます。"],
    memory: ["Browser storage unavailable. Save JSON before closing.","浏览器本地存储不可用。关闭前请保存 JSON。","瀏覽器無法儲存資料。關閉前請儲存 JSON。","ブラウザーに保存できません。閉じる前に JSON を保存してください。"],
    replace: ["Replace this log? Save JSON first if you want to keep it.","要替换当前记录吗？需要保留时请先保存 JSON。","要取代目前的紀錄嗎？如要保留，請先儲存 JSON。","現在の記録を置き換えますか？残す場合は先に JSON を保存してください。"],
    invalid: ["Invalid session file. Current log unchanged.","记录文件无效，当前内容未更改。","紀錄檔無效，目前內容未更改。","記録ファイルが無効です。現在の記録は変更されていません。"],
    gbc: ["Guard Break Cheese","强制破防 · GBC","強制破防 · GBC","硬直中のガード崩し · GBC"],
    asta: ["Asta · Black Meteorite","阿斯塔 · Black Meteorite","亞斯塔 · Black Meteorite","アスタ · ブラックメテオライト"],
    session: ["Test session","测试场次","測試場次","テストセッション"],
    cases: ["Test cases","测试场景","測試情境","テスト項目"],
    previous: ["Previous case","上一个场景","上一個情境","前の項目"],
    next: ["Next case","下一个场景","下一個情境","次の項目"],
    held: ["Held","防住","防住","ガード維持"],
    recovery: ["After the new reaction ends the defender can act and guard normally.", "新一击的反应结束后，应能正常行动和防御。", "新一擊的反應結束後，應能正常行動與防禦。", "新しい攻撃への反応が終わると、通常どおり行動とガードができること。"],
    responded: ["Responded","恢复操作","恢復操作","操作可能"],
    noResponse: ["No response","无响应","無回應","反応なし"],
    broken: ["Broken","破防","破防","崩れた"],
    landed: ["Hit","命中","命中","ヒット"],
    whiff: ["Miss","打空","落空","空振り"],
    unclear: ["Unclear","存疑","存疑","不明"],
    version: ["Build","版本","版本","バージョン"],
    valid: ["Valid","有效","有效","有効"],
    ref: ["Reference","参考版本","參考版本","基準版"],
    cand: ["Candidate","候选版本","候選版本","候補版"],
    manual: ["Manual observations. Unclear trials are excluded from valid counts.","手工测试记录。存疑次数不计入有效样本。","手動測試紀錄。存疑次數不列入有效樣本。","手動で記録した結果です。不明な試行は有効回数に含めていません。"],
    scope: ["Windows 11 x64 · Steam only · You must own JUMP FORCE. No game files, DLC or unlockers.","仅限 Windows 11 x64 Steam 版，需已拥有 JUMP FORCE。不提供游戏文件、DLC 或解锁器。","僅限 Windows 11 x64 Steam 版，須已擁有 JUMP FORCE。不提供遊戲檔案、DLC 或解鎖工具。","Windows 11 x64 の Steam 版専用です。JUMP FORCE の所有が必要です。ゲームファイル、DLC、解放ツールは提供しません。"],
  };

  function normalize(code) {
    const tag = String(code ?? "").toLowerCase().replaceAll("_", "-");
    if (/^zh-(hant|tw|hk|mo|cht)(-|$)/.test(tag)) return "zh-TW";
    if (/^zh(-|$)/.test(tag)) return "zh-CN"; // Includes the v1 preference "zh".
    if (/^ja(-|$)/.test(tag)) return "ja";
    if (/^en(-|$)/.test(tag)) return "en";
    return null;
  }

  function select(saved, preferences) {
    return normalize(saved) || preferences.map(normalize).find(Boolean) || "en";
  }

  function t(code, key) {
    return labels[key][languages.indexOf(code)];
  }

  return { languages, labels, select, t };
})();

if (typeof module !== "undefined") module.exports = I18n;
