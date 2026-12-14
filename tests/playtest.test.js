const {test} = require("node:test");
const assert = require("node:assert/strict");
const cases = require("../playtest/cases.js");
const menuCases = require("../playtest/menu-cases.js");
const Log = require("../playtest/log.js");
const I18n = require("../playtest/i18n.js");

test("practice templates land on the control and do not count as observations", () => {
  for (const startCase of ["GBC-06", "AST-07"]) {
    const data = {...Log.empty(), build:"8523149", reference:"A", candidate:"B", startCase};
    const text = JSON.stringify(data);
    assert.deepEqual(Log.restore(text, cases), data);
    assert.throws(() => Log.restore(text, menuCases));
    assert.doesNotMatch(Log.report(data, cases, "en"), /## (GBC|AST)-/);
  }
  for (const startCase of [null, [], "GBC-00", "__proto__"]) {
    assert.throws(() => Log.restore(JSON.stringify({...Log.empty(), startCase}), cases));
  }
});

test("case IDs are unique, stable and translated in every language", () => {
  assert.equal(cases.length, 18);
  assert.equal(new Set(cases.map(c => c.id)).size, cases.length);
  for (const item of cases) {
    assert.match(item.id, /^(GBC|AST)-\d\d$/);
    for (const field of [item.title, item.setup]) {
      assert.deepEqual(Object.keys(field), I18n.languages);
      assert.ok(Object.values(field).every(s => s.trim() && !s.includes("�")));
    }
    assert.ok((Log.isGuard(item) ? ["locked", "break", "recovery"] : ["hit", "miss"]).includes(item.type));
  }
  assert.equal(cases.find(c => c.id === "GBC-04").type, "locked");
  assert.equal(cases.find(c => c.id === "GBC-05").type, "break");
  assert.equal(cases.find(c => c.id === "GBC-06").type, "break");
  assert.equal(cases.find(c => c.id === "GBC-08").type, "recovery");
  assert.equal(cases.find(c => c.id === "GBC-09").type, "break");
});

test("recovery after guard and jumping smash controls cannot inherit paired block timings", () => {
  const Timing = require("../playtest/timing.js");
  assert.deepEqual(cases.filter(c => Timing.canMeasure(c.id)).map(c => c.id),
    ["GBC-01","GBC-02","GBC-03","GBC-04","GBC-05","GBC-07"]);
  for (const id of ["GBC-08","GBC-09"]) {
    const data = Log.empty();
    const row = data.rows[id] = Log.newRow();
    row.reference.push("first","unclear","second");
    for (const lang of I18n.languages) {
      const report = Log.report(data,cases,lang);
      const label = id === "GBC-08" ? "responded" : "held";
      assert.ok(report.includes(I18n.t(lang,label)));
      assert.ok(report.includes(cases.find(c => c.id === id).setup[lang]));
      assert.match(report,/1 \| 1 \| 1 \| 2/);
    }
    row.timings = [];
    assert.throws(() => Log.restore(JSON.stringify(data),cases));
  }
});

test("logs preserve undo order, notes and independent A/B trials", () => {
  const data = Log.empty();
  const row = data.rows["GBC-01"] = Log.newRow();
  row.reference.push("second", "first", "unclear", "second");
  row.candidate.push("first");
  row.notes = "Sample\n测试";
  assert.deepEqual(Log.restore(JSON.stringify(data), cases), data);
  assert.deepEqual(Log.totals(row.reference), [1, 2, 1]);
  assert.equal(Log.valid(row.reference), 3);
  row.reference.pop();
  assert.deepEqual(Log.totals(row.reference), [1, 1, 1]);
  assert.equal(Log.valid(row.candidate), 1);
});

test("menu observations stay separate from combat and distinguish native from local changes", () => {
  assert.equal(menuCases.length, 14);
  assert.equal(new Set(menuCases.map(test => test.id)).size, menuCases.length);
  assert.equal(menuCases.filter(test => test.type === "liveGoal").length, 2);
  const data = Log.empty();
  for (const item of menuCases) {
    assert.ok(Log.isMenu(item));
    assert.match(item.id, /^(NAV|CAC)-\d\d$/);
    for (const field of [item.title, item.setup]) {
      assert.deepEqual(Object.keys(field), I18n.languages);
      assert.ok(Object.values(field).every(value => value.trim() && !value.includes("�")));
    }
    data.rows[item.id] = { reference: [], candidate: ["unclear"], notes:"" };
  }
  for (const lang of I18n.languages) {
    const report = Log.report(data, menuCases, lang);
    assert.ok(report.includes(I18n.t(lang, "liveGoal")));
    assert.ok(report.includes(I18n.t(lang, "localGoal")));
    assert.ok(report.includes(I18n.t(lang, "pass")));
    assert.ok(report.includes(I18n.t(lang, "fail")));
    assert.doesNotMatch(report, /undefined|GBC-01|AST-01/);
  }
  assert.deepEqual(Log.restore(JSON.stringify(data), menuCases), data);
  assert.throws(() => Log.restore(JSON.stringify(data), cases));
});

test("unknown cases, bad outcomes and malformed imports are rejected", () => {
  for (const data of [null, {}, {...Log.empty(), setup: 42},
    {...Log.empty(), rows: {unknown: Log.newRow()}},
    {...Log.empty(), rows: {"GBC-02": {...Log.newRow(), reference: ["unexpected"]}}},
    {...Log.empty(), rows: {"AST-01": {...Log.newRow(), candidate: "not a list"}}}]) {
    assert.throws(() => Log.restore(JSON.stringify(data), cases));
  }
  assert.throws(() => Log.restore("not JSON", cases));
});

test("reports separate unclear outcomes and escape notes without inventing results", () => {
  const data = Log.empty();
  const guard = data.rows["GBC-02"] = Log.newRow();
  const asta = data.rows["AST-03"] = Log.newRow();
  guard.notes = "note\r\n# text\n<img src='external'>";
  guard.reference.push("unclear");
  asta.candidate.push("first", "second", "unclear");
  const report = Log.report(data, cases, "en");
  assert.match(report, /by gamesplayer0813/);
  assert.match(report, /Held \| Broken \| Unclear/);
  assert.match(report, /Hit \| Miss \| Unclear/);
  assert.match(report, /Reference \| 0 \| 0 \| 1 \| 0/);
  assert.match(report, /Candidate \| 1 \| 1 \| 1 \| 2/);
  assert.match(report, /    # text\n    <img/);
  assert.doesNotMatch(report, /GBC-01|AST-01/);
  assert.match(Log.report(data, cases, "zh-CN"), /命中 \| 打空 \| 存疑/);
});

test("old preferences and browser locales select the right language", () => {
  assert.equal(I18n.select("zh", ["en"]), "zh-CN");
  assert.equal(I18n.select(null, ["zh-Hant-HK"]), "zh-TW");
  assert.equal(I18n.select(null, ["ja-JP"]), "ja");
  assert.equal(I18n.select(null, ["fr", "zh-SG"]), "zh-CN");
  assert.equal(I18n.select("zh-TW", ["ja"]), "zh-TW");
  assert.equal(I18n.select(null, ["fr-FR"]), "en");
});

test("translations and report exports cover every case and preserve player data", () => {
  for (const values of Object.values(I18n.labels)) {
    assert.equal(values.length, I18n.languages.length);
    assert.ok(values.every(s => s.trim() && !s.includes("�")));
  }
  const data = Log.empty();
  for (const {id} of cases) {
    data.rows[id] = {reference:["unclear","first","first"], candidate:["second"], notes:"試験｜测试 · 원본"};
  }
  const original = JSON.stringify(data);
  for (const lang of I18n.languages) {
    const restored = Log.restore(original, cases);
    const report = Log.report(restored, cases, lang);
    assert.deepEqual(restored, data);
    for (const item of cases) {
      assert.ok(report.includes(item.title[lang]));
      assert.ok(report.includes(Log.names(item, lang).join(" | ")));
    }
    assert.ok(report.includes("試験｜测试 · 원본"));
    assert.ok(report.includes("2 | 0 | 1 | 2"));
    assert.doesNotMatch(report, /undefined|\[object Object\]/);
  }
});
