"use strict";

const $ = id => document.getElementById(id);
const key = "jfcp-playtest-1";
const preferences = navigator.languages?.length ? navigator.languages : [navigator.language];
let language = I18n.select(null, preferences);
const groups = {combat:cases, menu:menuCases};
const sessions = {combat:Log.empty(), menu:Log.empty()};
const positions = {combat:0, menu:0};
let suite = menuCases.some(c => "#" + c.id === location.hash) ? "menu" : "combat";
let trials = groups[suite];
let index = Math.max(0, trials.findIndex(c => "#" + c.id === location.hash));
const storageKey = name => name === "combat" ? key : key + "-menu";
let storage = true;
try {
  for (const name of Object.keys(groups)) {
    const saved = localStorage.getItem(storageKey(name));
    if (saved) sessions[name] = Log.restore(saved, groups[name]);
  }
  const lang = localStorage.getItem(key + "-lang");
  language = I18n.select(lang, preferences);
} catch {
  storage = false;
}

let data = sessions[suite];
if (!location.hash && data.startCase) index = trials.findIndex(test => test.id === data.startCase);
const menuLabels = {log:"menuChecks",setup:"menuSetup",setupHint:"menuSetupHint",noteHint:"menuNoteHint"};
const t = label => I18n.t(language, suite === "menu" && menuLabels[label] || label);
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
      localStorage.setItem(storageKey(suite), JSON.stringify(data));
      localStorage.setItem(key + "-lang", language);
    } catch {
      storage = false;
    }
  }
  $("status").textContent = t(storage ? "local" : "memory");
}
function activeRow() {
  return (data.rows[trials[index].id] ??= Log.newRow());
}
const review = makeReview({ getRow: activeRow, onRecord: () => { persist(); refresh(); }, t });
function count(id) {
  const row = data.rows[id];
  return row ? Log.sides.reduce((n, side) => n + Log.valid(Timing.scores(row, id, side)), 0) : 0;
}
function progress() {
  const recorded = trials.filter(test => count(test.id) > 0).length;
  $("coverage").textContent = recorded + " / " + trials.length;
  $("meter").max = trials.length;
  $("meter").value = recorded;
  for (const test of trials) $("n-" + test.id).textContent = count(test.id) || "·";
}
function refresh() {
  progress();
  for (const side of Log.sides) {
    const values = Timing.scores(activeRow(), trials[index].id, side);
    $("total-" + side).textContent = t("validCount").replace("{n}", String(Log.valid(values)));
    $("undo-" + side).disabled = !values.length;
    Log.totals(values).forEach((n, i) => {
      $(side + "-" + i).textContent = n;
    });
  }
  const row = activeRow();
  const excluded = (row.timings || row.recoveries || []).filter(entry =>
    row[entry.side][entry.index] !== "unclear" && Timing.evaluate(trials[index].id, entry.sample).reason
  ).length;
  $("exclusions").hidden = !excluded;
  $("exclusions").textContent = excluded ? t("excluded").replace("{n}", String(excluded)) : "";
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
  Log.names(test, language).forEach((label, i) => {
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
    Timing.undo(activeRow(), side);
    review.clearStatus();
    persist();
    refresh();
  }, "undo");
  undo.id = "undo-" + side;
  box.append(top, buttons, undo);
  return box;
}
function selectCase(position) {
  index = position;
  const test = trials[index];
  $("picker").value = test.id;
  $("eyebrow").textContent = test.id + "   /   " + t(Log.group(test));
  $("title").textContent = test.title[language];
  $("instructions").textContent = test.setup[language];
  $("expected").textContent = t(test.type);
  $("notes").value = activeRow().notes;
  $("previous").disabled = index === 0;
  $("next").disabled = index === trials.length - 1;
  $("boards").replaceChildren(...Log.sides.map(side => board(side, test)));
  review.selected(test);
  document.querySelectorAll("#tests button").forEach((el, i) =>
    el.setAttribute("aria-current", String(index === i)));
  refresh();
}
function render() {
  document.documentElement.lang = language;
  document.title = "JFCP · " + t("log");
  $("language").value = language;
  $("suite").value = suite;
  document.querySelectorAll("[data-aria]").forEach(el => el.setAttribute("aria-label", t(el.dataset.aria)));
  document.querySelectorAll("[data-i]").forEach(el => el.textContent = t(el.dataset.i));
  document.querySelectorAll("[data-ph]").forEach(el => el.placeholder = t(el.dataset.ph));
  for (const field of Log.fields) $(field).value = data[field];
  $("tests").replaceChildren();
  $("picker").replaceChildren();
  trials.forEach((test, i) => {
    if (!i || Log.group(test) !== Log.group(trials[i-1])) {
      $("tests").append(elem("h2", t(Log.group(test))));
    }
    const item = button("", () => selectCase(i));
    const total = elem("b", "");
    total.id = "n-" + test.id;
    item.append(elem("small", test.id), elem("span", test.title[language]), total);
    $("tests").append(item);
    $("picker").add(new Option(test.id + " · " + test.title[language], test.id));
  });
  selectCase(index);
  $("status").textContent = t(storage ? "local" : "memory");
}
function download(type, text, mime, extension) {
  const url = URL.createObjectURL(new Blob([text], {type: mime + ";charset=utf-8"}));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "jfcp-" + type + (suite === "menu" ? "-menu-" : "-") + new Date().toISOString().slice(0, 10) + extension;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function replace(next) {
  const busy = Log.fields.some(field => data[field]) ||
    Object.values(data.rows).some(row => row.notes || row.reference.length || row.candidate.length);
  if (busy && !confirm(t("replace"))) return;
  data = sessions[suite] = next;
  review.reset();
  index = Math.max(0, trials.findIndex(test => test.id === data.startCase));
  persist();
  render();
}
for (const field of Log.fields) {
  $(field).oninput = () => { data[field] = $(field).value; persist(); };
}
$("suite").onchange = () => {
  positions[suite] = index;
  suite = $("suite").value;
  trials = groups[suite];
  data = sessions[suite];
  index = positions[suite];
  render();
};
$("notes").oninput = () => { activeRow().notes = $("notes").value; persist(); };
$("picker").onchange = () => selectCase($("picker").selectedIndex);
$("previous").onclick = () => selectCase(index - 1);
$("next").onclick = () => selectCase(index + 1);
$("language").onchange = () => {
  language = I18n.select($("language").value, preferences);
  persist();
  render();
};
$("save").onclick = () => download("session", JSON.stringify(data, null, 2), "application/json", ".json");
$("report").onclick = () => download("report", Log.report(data, trials, language), "text/markdown", ".md");
$("new").onclick = () => replace(Log.empty());
$("load").onclick = () => $("file").click();
$("file").onchange = async () => {
  const file = $("file").files[0];
  if (!file) return;
  try {
    replace(Log.restore(await file.text(), trials));
  } catch {
    $("status").textContent = t("invalid");
  } finally {
    $("file").value = "";
  }
};
render();
