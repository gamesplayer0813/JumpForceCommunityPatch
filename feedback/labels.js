"use strict";

const FeedbackLabels = {
  // English, Simplified Chinese, Traditional Chinese, Japanese
  heading: ["Community feedback", "玩家反馈清单", "玩家回饋清單", "プレイヤーの声"],
  subtitle: ["Windows 11 x64 · Steam build", "Windows 11 x64 · Steam 构建号", "Windows 11 x64 · Steam 組建編號", "Windows 11 x64 · Steam ビルド"],
  tiers: [
    ["P0 · First checks", "P0 · 优先核查", "P0 · 優先查證", "P0 · 最優先で確認"],
    ["P1 · High", "P1 · 高", "P1 · 高", "P1 · 高"],
    ["P2 · Medium", "P2 · 中", "P2 · 中", "P2 · 中"],
    ["P3 · Low", "P3 · 低", "P3 · 低", "P3 · 低"],
    ["P4 · Parked", "P4 · 暂不排期", "P4 · 暫不排程", "P4 · 予定外"]
  ],
  areas: {
    fight: ["Combat", "战斗判定", "戰鬥判定", "戦闘判定"],
    pc: ["PC stability & display", "稳定性与显示", "穩定性與顯示", "安定性・表示"],
    save: ["Saves & ownership", "存档与已购内容", "存檔與已購內容", "セーブ・購入済み内容"],
    balance: ["Balance", "平衡性", "平衡性", "バランス"],
    input: ["Input", "操作与输入", "操作與輸入", "操作・入力"],
    training: ["Training & replays", "训练与回放", "練習與重播", "練習・リプレイ"],
    pve: ["Missions & CPU", "任务与电脑对手", "任務與電腦對手", "任務・CPU"],
    ui: ["Navigation", "菜单与大厅", "選單與大廳", "メニュー・ロビー"],
    text: ["Text & language", "文字与语言", "文字與語言", "テキスト・言語"],
    audio: ["Audio", "音频", "音訊", "音声"],
    creator: ["Avatar creation", "自建角色", "自創角色", "アバター"],
    story: ["Story & roster", "剧情与阵容", "劇情與陣容", "物語・参戦枠"],
    visual: ["Visuals", "美术与演出", "美術與演出", "映像・演出"],
    mode: ["Modes & rules", "模式与规则", "模式與規則", "モード・ルール"],
    network: ["Online", "联机体验", "連線體驗", "通信対戦"],
    service: ["Services & accounts", "服务与账号", "服務與帳號", "サービス・アカウント"],
    history: ["Historical & platform", "旧说法与其他平台", "舊說法與其他平台", "過去の報告・他機種"]
  },
  states: {
    observed: ["Observed in part", "已部分实测", "已部分實測", "一部を実機確認"],
    trace: ["Local data only", "有本机数据线索", "有本機資料線索", "ローカル資料あり"],
    recent: ["Reported since 2023", "2023 年起有报告", "2023 年起有回報", "2023 年以降の報告"],
    old: ["Older, unconfirmed", "旧报告待复测", "舊回報待重測", "古い報告・要再現"],
    mixed: ["Conflicting evidence", "有反例或条件差异", "有反例或條件差異", "反例・条件差あり"],
    adjusted: ["Changed, retest", "官方调整过，待复测", "官方調整過，待重測", "調整済み・要再確認"],
    fixed: ["Historical claim superseded", "原说法已过时", "原說法已過時", "当時の主張は古い"],
    retired: ["Service retired", "相关服务已终止", "相關服務已終止", "サービス終了"],
    design: ["Preference or design", "偏好或规则争议", "偏好或規則爭議", "好み・仕様の議論"],
    platform: ["Other platform", "其他平台", "其他平台", "別プラットフォーム"]
  },
  fits: {
    core: ["Combat review", "战斗修复候选", "戰鬥修正候選", "対戦修正の候補"],
    qa: ["Diagnose first", "先诊断", "先診斷", "先に調査"],
    option: ["Discuss as option", "可选调整待议", "可選調整待議", "任意調整を検討"],
    later: ["Later expansion", "后期扩展", "後期擴充", "将来の拡張"],
    out: ["Outside scope", "范围外", "範圍外", "対象外"],
    archive: ["Archive", "建议归档", "建議歸檔", "保管候補"]
  },
  results: {
    todo: ["Untested", "未测试", "未測試", "未検証"],
    yes: ["Reproduced", "已复现", "已重現", "再現した"],
    no: ["Not reproduced", "未复现", "未重現", "再現せず"],
    unclear: ["Inconclusive", "存疑", "存疑", "判定保留"],
    obsolete: ["Obsolete", "确认过时", "確認過時", "過去の問題"],
    rule: ["Intended", "符合设计", "符合設計", "仕様どおり"]
  },
  decisions: {
    pending: ["Undecided", "待决定", "待決定", "未決定"],
    accept: ["Accept", "采纳", "採納", "採用"],
    test: ["Investigate", "先调查", "先調查", "調査"],
    defer: ["Defer", "暂缓", "暫緩", "保留"],
    reject: ["Decline", "不采纳", "不採納", "見送り"]
  },
  columns: {
    tier: ["Priority", "优先级", "優先順序", "優先度"],
    rank: ["Order", "顺序", "次序", "順番"],
    area: ["Area", "类别", "類別", "分類"],
    state: ["Evidence status", "证据现状", "證據現況", "根拠の状況"],
    fit: ["Suggested fit", "方向建议", "方向建議", "方針案"],
    title: ["Reported issue", "玩家反馈", "玩家回饋", "報告内容"],
    check: ["Assessment and next check", "判断与下一项检查", "判斷與下一項檢查", "見立てと次の確認"],
    decision: ["Your decision", "采纳决定", "採納決定", "採否"],
    result: ["Your test result", "实测结果", "實測結果", "実測結果"],
    note: ["Test conditions and notes", "复现条件与备注", "重現條件與備註", "再現条件とメモ"],
    sources: ["Evidence", "证据来源", "證據來源", "出典"]
  },
  ui: {
    lang: ["Language", "语言", "語言", "言語"],
    summary: ["Proposed test order. Reports do not prove a defect on this build.", "按建议核查顺序排列。玩家报告不能单独证明当前版本存在缺陷。", "依建議查證順序排列。玩家回報無法單獨證明目前版本存在缺陷。", "確認順の提案です。報告だけでは現行版の不具合を証明できません。"],
    import: ["Import JSON", "导入 JSON", "匯入 JSON", "JSON 読込"],
    export: ["Save JSON", "保存 JSON", "儲存 JSON", "JSON 保存"],
    search: ["Search ID, issue, notes…", "搜索编号、反馈或备注…", "搜尋編號、回饋或備註…", "ID・内容・メモを検索…"],
    all: ["All", "全部", "全部", "すべて"],
    reset: ["Clear filters", "清除筛选", "清除篩選", "絞り込み解除"],
    visible: ["Shown", "当前显示", "目前顯示", "表示中"],
    chosen: ["Accepted", "已采纳", "已採納", "採用済み"],
    empty: ["No matching reports.", "没有符合条件的记录。", "沒有符合條件的紀錄。", "該当する項目がありません。"],
    saved: ["Browser storage only. Save JSON to keep your choices.", "只保存在当前浏览器。请另存 JSON 保留决定。", "只存於目前的瀏覽器。請另存 JSON 保留決定。", "ブラウザー内に保存します。判断は JSON にも保存してください。"],
    memory: ["Storage unavailable. Export JSON before closing.", "无法使用本地存储。关闭前请保存 JSON。", "無法使用本機儲存。關閉前請儲存 JSON。", "保存できません。閉じる前に JSON を出力してください。"],
    overwrite: ["Replace your current choices with this file?", "要用导入的文件替换当前决定吗？", "要用匯入的檔案取代目前決定嗎？", "現在の判断をこのファイルで置き換えますか？"],
    invalid: ["Invalid or unfamiliar IDs. Current choices unchanged.", "文件无效或编号不匹配。原有决定未改动。", "檔案無效或編號不符。原有決定未更改。", "形式または ID が不正です。現在の判断は変更していません。"],
    previous: ["Previous", "上一项", "上一項", "前へ"],
    next: ["Next", "下一项", "下一項", "次へ"],
    hint: ["Lower order numbers come first within a priority. Filters do not affect export.", "同级按顺序数字从小到大排列。导出包含所有决定，不受筛选影响。", "同級按數字由小到大排列。匯出包含所有決定，不受篩選影響。", "同じ優先度では番号が小さい順に表示。保存はフィルターに関係なく全件が対象です。"],
    default: ["Restore this row", "重置本项", "重設本項", "この項目を戻す"],
    confirm: ["Reset this row’s choices and notes?", "要重置这一项的决定和备注吗？", "要重設這一項的決定和備註嗎？", "この項目の判断とメモを初期化しますか？"],
    audit: ["Research & limits", "调查方法与限制", "調查方法與限制", "調査方法と制限"],
    team: ["Review", "逐项评审", "逐項審查", "個別確認"],
    trial: ["Playtest log", "实测记录表", "實測紀錄表", "対戦テスト記録"]
  }
};
if (typeof module !== "undefined") module.exports = FeedbackLabels;
