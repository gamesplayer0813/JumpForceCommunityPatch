"use strict";

const $ = id => document.getElementById(id);
const key = "jfcp-playtest-1";
const labels = {
  log: ["Playtest log", "对战测试记录"],
  new: ["New", "新建"], load: ["Import", "导入"], save: ["Save JSON", "保存 JSON"],
  report: ["Export report ↓", "导出报告 ↓"],
  build: ["Steam build", "Steam 构建号"], reference: ["Reference · A", "参考版本 · A"],
  candidate: ["Candidate · B", "候选版本 · B"], setup: ["Match setup", "对局条件"],
  referenceHint: ["Starting setup + mods", "初始环境及已有模组"],
  candidateHint: ["Patch ID / hash", "补丁编号或哈希"],
  setupHint: ["Teams · map · FPS · side", "双方阵容、地图、帧率、站位"],
  coverage: ["Cases with valid trials", "已有有效记录的场景"],
  expect: ["Target", "预期"], notes: ["Evidence & notes", "证据和备注"],
  noteHint: ["Inputs, spacing, clip time, last locked frame, first actionable frame, uncertainties…",
    "输入顺序、距离、录像时间点、硬直末帧、可行动首帧、存疑原因…"],
  guidance: ["Each click records one trial. Use Unclear for uncertain timing or invalid setups. Compare like-for-like runs only.",
    "每次点击记一次尝试。时序不明或条件不符时记为存疑，不计入有效样本。只比较条件一致的两组。"],
  locked: ["Guard holds during pre-existing guard stun, regardless of the attacker.",
    "只要命中前仍被防御硬直锁住，无论攻击来自谁都不能破防。"],
  break: ["A normally valid charged guard break still works.", "原本有效的蓄力破防仍应生效。"],
  hit: ["Check for a consistent hit on a vulnerable, in-range target. Verify the setup before labeling a bug.",
    "确认射程内、可受击的目标是否稳定被击中。判定问题前先排除无敌、受身等因素。"],
  miss: ["Preserve a reliable miss from the reference setup.", "参考版本中稳定打空的情况应继续打空。"],
  valid: ["valid", "次有效"], undo: ["Undo", "撤销一次"],
  local: ["Saved in this browser · Export JSON to keep a backup.", "已存于当前浏览器。保存 JSON 可另留备份。"],
  memory: ["Browser storage unavailable. Save JSON before closing.", "浏览器本地存储不可用。关闭前请保存 JSON。"],
  replace: ["Replace this log? Save JSON first if you want to keep it.", "要替换当前记录吗？需要保留时请先保存 JSON。"],
  invalid: ["Invalid session file. Current log unchanged.", "记录文件无效，当前内容未更改。"],
  gbc: ["Guard Break Cheese", "强制破防 · GBC"],
  asta: ["Asta · Black Meteorite", "阿斯塔 · Black Meteorite"]
};

let zh = navigator.language.toLowerCase().startsWith("zh");
let data = Log.empty();
let index = 0;
let storage = true;
try {
  const saved = localStorage.getItem(key);
  if (saved) data = Log.restore(saved, cases);
  const lang = localStorage.getItem(key + "-lang");
  if (lang) zh = lang === "zh";
} catch {
  storage = false;
}

const t = label => labels[label][Number(zh)];
function elem(tag, text, className) {
  const el = document.createElement(tag);
  el.textContent = text;
  if (className) el.className = className;
  return el;
}
function button(text, action, className) {
  const el = elem("button", text, className);
  el.addEventListener("click", action);
  return el;
}
function persist() {
  if (storage) {
    try {
      localStorage.setItem(key, JSON.stringify(data));
      localStorage.setItem(key + "-lang", zh ? "zh" : "en");
    } catch {
      storage = false;
    }
  }
  $("status").textContent = t(storage ? "local" : "memory");
}
function activeRow() {
  return (data.rows[cases[index].id] ??= Log.newRow());
}
function count(id) {
  const row = data.rows[id];
  return row ? Log.valid(row.reference) + Log.valid(row.candidate) : 0;
}
function progress() {
  const recorded = cases.filter(test => count(test.id) > 0).length;
  $("coverage").textContent = recorded + " / " + cases.length;
  $("meter").max = cases.length;
  $("meter").value = recorded;
  for (const test of cases) $("n-" + test.id).textContent = count(test.id) || "·";
}
function refresh() {
  progress();
  for (const side of Log.sides) {
    const values = activeRow()[side];
    $("total-" + side).textContent = Log.valid(values) + " " + t("valid");
    $("undo-" + side).disabled = !values.length;
    Log.totals(values).forEach((n, i) => {
      $(side + "-" + i).textContent = n;
    });
  }
}
function board(side, test) {
  const box = elem("section", "", "board " + side);
  box.setAttribute("aria-label", t(side));
  const top = elem("div", "", "row");
  const total = elem("span", "");
  total.id = "total-" + side;
  total.setAttribute("aria-live", "polite");
  top.append(elem("b", t(side)), total);
  const buttons = elem("div", "", "scores");
  Log.names(test, zh).forEach((label, i) => {
    const select = button("", () => {
      activeRow()[side].push(Log.outcomes[i]);
      persist();
      refresh();
    });
    const counter = elem("strong", "0");
    counter.id = side + "-" + i;
    select.append(counter, elem("span", label));
    buttons.append(select);
  });
  const undo = button(t("undo"), () => {
    activeRow()[side].pop();
    persist();
    refresh();
  }, "undo");
  undo.id = "undo-" + side;
  box.append(top, buttons, undo);
  return box;
}
function selectCase(position) {
  index = position;
  const test = cases[index];
  $("picker").value = test.id;
  $("eyebrow").textContent = test.id + "   /   " + t(Log.isGuard(test) ? "gbc" : "asta");
  $("title").textContent = test.title[Number(zh)];
  $("instructions").textContent = test.setup[Number(zh)];
  $("expected").textContent = t(test.type);
  $("notes").value = activeRow().notes;
  $("previous").disabled = index === 0;
  $("next").disabled = index === cases.length - 1;
  $("boards").replaceChildren(...Log.sides.map(side => board(side, test)));
  document.querySelectorAll("#tests button").forEach((el, i) =>
    el.setAttribute("aria-current", String(index === i)));
  refresh();
}
function render() {
  document.documentElement.lang = zh ? "zh-CN" : "en";
  $("language").textContent = zh ? "EN" : "中文";
  document.querySelectorAll("[data-i]").forEach(el => el.textContent = t(el.dataset.i));
  document.querySelectorAll("[data-ph]").forEach(el => el.placeholder = t(el.dataset.ph));
  for (const field of Log.fields) $(field).value = data[field];
  $("tests").replaceChildren();
  $("picker").replaceChildren();
  cases.forEach((test, i) => {
    if (!i || Log.isGuard(test) !== Log.isGuard(cases[i-1])) {
      $("tests").append(elem("h2", t(Log.isGuard(test) ? "gbc" : "asta")));
    }
    const item = button("", () => selectCase(i));
    const total = elem("b", "");
    total.id = "n-" + test.id;
    item.append(elem("small", test.id), elem("span", test.title[Number(zh)]), total);
    $("tests").append(item);
    $("picker").add(new Option(test.id + " · " + test.title[Number(zh)], test.id));
  });
  selectCase(index);
  $("status").textContent = t(storage ? "local" : "memory");
}
function download(type, text, mime, extension) {
  const url = URL.createObjectURL(new Blob([text], {type: mime + ";charset=utf-8"}));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "jfcp-" + type + "-" + new Date().toISOString().slice(0, 10) + extension;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function replace(next) {
  const busy = Log.fields.some(field => data[field]) ||
    Object.values(data.rows).some(row => row.notes || row.reference.length || row.candidate.length);
  if (busy && !confirm(t("replace"))) return;
  data = next;
  index = 0;
  persist();
  render();
}
for (const field of Log.fields) {
  $(field).oninput = () => { data[field] = $(field).value; persist(); };
}
$("notes").oninput = () => { activeRow().notes = $("notes").value; persist(); };
$("picker").onchange = () => selectCase($("picker").selectedIndex);
$("previous").onclick = () => selectCase(index - 1);
$("next").onclick = () => selectCase(index + 1);
$("language").onclick = () => { zh = !zh; persist(); render(); };
$("save").onclick = () => download("session", JSON.stringify(data, null, 2), "application/json", ".json");
$("report").onclick = () => download("report", Log.report(data, cases, zh), "text/markdown", ".md");
$("new").onclick = () => replace(Log.empty());
$("load").onclick = () => $("file").click();
$("file").onchange = async () => {
  const file = $("file").files[0];
  if (!file) return;
  try {
    replace(Log.restore(await file.text(), cases));
  } catch {
    $("status").textContent = t("invalid");
  } finally {
    $("file").value = "";
  }
};
render();
