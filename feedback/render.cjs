"use strict";
// Regenerate the four plain lists from the same records as the offline page.
const fs = require("node:fs");
const path = require("node:path");
const db = require("./catalog.js");
const L = require("./labels.js");
const copy = {
  home: ["Project", "项目首页", "專案首頁", "プロジェクト"],
  board: ["Offline review board", "离线评审页", "離線審查頁", "オフライン確認ページ"],
  test: ["Test log", "实测记录表", "實測紀錄表", "テスト記録"],
  intro: [
    "Distinct reports and requests, sorted by proposed review priority. Nothing here commits the team to a fix. GBC and Asta remain the first gameplay investigations.",
    "已归并重复报告与建议，按建议核查优先级从高到低排列。收录不代表采纳。战斗问题仍先查 GBC 和阿斯塔。",
    "已合併重複回報與建議，依建議查證順序由高到低排列。收錄不代表採納。對戰問題仍先查 GBC 和亞斯塔。",
    "重複する報告や要望をまとめ、確認優先度の高い順に並べています。掲載は採用を意味しません。対戦では GBC とアスタを先に調べます。"
  ],
  usage: [
    "Download the repository and open feedback/index.html locally. Filter the list, set a priority and order, then record the test result separately from your decision. Export JSON for backup. No sign-in, installation or game changes. The JSON is private.",
    "下载仓库后，在本机打开 feedback/index.html。可以筛选、调整优先级和同级顺序，分别填写实测结果与采纳决定。导出 JSON 另存备份。无需登录，不会修改游戏。请勿公开个人评审文件。",
    "下載存放庫後，在本機開啟 feedback/index.html。可篩選、調整優先順序與同級次序，分別記錄實測結果及採納決定。匯出 JSON 備份。無須登入，不會修改遊戲。請勿公開個人審查紀錄。",
    "リポジトリをダウンロードして feedback/index.html をローカルで開きます。絞り込みや優先度・順番の変更ができます。テスト結果と採否を別々に保存し、JSON でバックアップしてください。ログインやゲームの変更は不要です。個人の記録は公開しないでください。"
  ],
  scope: [
    "Read 22,490 unique Steam review records from 2019-02-14 to 2026-12-12. The API summary listed 22,492. Keyword screening across 29 language tags was followed by targeted reading of reviews, Steam discussions, Reddit, press and patch notes. Coverage is incomplete. Subsequent offline checks of the hub and startup are marked separately.",
    "读取了 2019-02-14 至 2026-12-12 的 22,490 条不同 Steam 评价记录，接口汇总为 22,492 条。对 29 种语言标签的记录做关键词筛查，再选读评价、Steam 讨论、Reddit、媒体和官方补丁说明。覆盖并不穷尽，另标出后续离线实测的大厅与启动情况。",
    "讀取了 2019-02-14 至 2026-12-12 的 22,490 筆不同 Steam 評論，介面彙總為 22,492 筆。先對 29 種語言標籤的紀錄做關鍵字篩查，再選讀評論、Steam 討論、Reddit、媒體及官方更新說明。未涵蓋所有意見，另列後續離線實測的大廳與啟動狀況。",
    "2019-02-14～2026-12-12 の Steam レビュー 22,490 件を取得しました。API 集計は 22,492 件です。29 言語タグをキーワードで調べ、レビュー、Steam 掲示板、Reddit、メディア、公式更新を選んで確認しました。すべてを網羅したものではありません。ロビーと起動の追加検証は別に記載しました。"
  ],
  caution: [
    "Recent means a relevant player report from 2023 onward, not a verified Windows 11 bug. Old reports still need testing. A patch can change a move without fixing every complaint. Label evidence does not prove a working menu. P4 is parked even if the underlying impact was severe.",
    "“2023 年起有报告”只说明有较新的相关反馈，不代表已在 Windows 11 复现。旧报告仍待核实。官方调整不保证全部解决，文本条目也不保证入口实际可用。P4 表示暂不排期，影响未必轻微。",
    "「2023 年起有回報」只表示有較新的相關意見，不代表已在 Windows 11 重現。舊回報仍待查證。官方調整不保證完全解決，文字項目也不代表功能可用。P4 表示暫不排程，影響未必輕微。",
    "2023 年以降の報告は Windows 11 での再現を示しません。過去の報告も要確認です。調整済みでも問題が残る可能性があり、表示項目だけで機能の利用可否は判断できません。P4 は影響の大きさにかかわらず予定外です。"
  ],
  rows: ["items", "项", "項", "件"],
  count: ["Items", "数量", "數量", "件数"],
  methodology: ["Methods and evidence limits", "调查方法与证据限制", "調查方式與證據限制", "調査方法と根拠の限界"],
  overview: ["Jump to a priority", "按优先级查看", "依優先順序查看", "優先度別に表示"]
};
const names = ["README.md", "README.zh-CN.md", "README.zh-TW.md", "README.ja.md"];
const navigation = ["English", "简体中文", "繁體中文", "日本語"].map((v,i)=>"["+v+"]("+names[i]+")").join(" · ");
const cell = s => String(s).replaceAll("|","&#124;").replaceAll("\n"," ");
for (const [lang,file] of names.entries()) {
  const t = values => values[lang];
  const fields = L.columns;
  const rows = [
    "# JUMP FORCE · " + t(L.heading), "", navigation, "",
    "["+t(copy.home)+"](../"+file+") · ["+t(copy.board)+"](index.html) · ["+t(copy.test)+"](../playtest/index.html) · ["+t(copy.methodology)+"](EVIDENCE.md)",
    "", "**"+db.issues.length+" "+t(copy.rows)+" · "+db.asOf+" · "+t(L.subtitle)+" "+db.build+"**", "",
    t(copy.intro), "", t(copy.usage).replace("feedback/index.html","`feedback/index.html`"), "",
    t(copy.scope), "", t(copy.caution), "",
    "## "+t(copy.overview), "",
    "| "+t(fields.tier)+" | "+t(copy.count)+" |", "| --- | ---: |"
  ];
  const priorities = L.tiers.map((label, tier) => db.issues.filter(item => item.tier === tier));
  priorities.forEach((group,tier) => rows.push("| ["+t(L.tiers[tier])+"](#p"+tier+") | "+group.length+" |"));
  for (const [tier, group] of priorities.entries()) {
    rows.push("",'<a id="p'+tier+'"></a>',"", "## "+t(L.tiers[tier]), "",
      "| ID | "+[fields.title, fields.area, fields.state, fields.fit, fields.check, fields.sources].map(t).join(" | ")+" |",
      "| --- | --- | --- | --- | --- | --- | --- |");
    for (const item of group) {
      const refs = item.refs.map(k => {
        const r = db.sources[k];
        return "["+r.kind+" "+r.date+"][src-"+k+"]";
      });
      const row = [item.id,t(item.title),t(L.areas[item.area]),t(L.states[item.state]),t(L.fits[item.fit]),t(item.check),refs.join(" · ")];
      rows.push("| "+row.map(cell).join(" | ")+" |");
    }
  }
  rows.push("", "Jump Force Community Patch by gamesplayer0813", "");
  for (const [key, source] of Object.entries(db.sources)) rows.push("[src-"+key+"]: "+source.url);
  const expected = rows.join("\n")+"\n";
  const destination = path.join(__dirname, file);
  if (process.argv.includes("--check")) {
    if (fs.readFileSync(destination,"utf8").replaceAll("\r\n","\n")!==expected) {
      throw new Error("Regenerate feedback lists with node feedback/render.cjs");
    }
  } else {
    fs.writeFileSync(destination,expected);
  }
}
