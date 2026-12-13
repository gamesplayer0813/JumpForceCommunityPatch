const {test} = require("node:test");
const assert = require("node:assert/strict");
const cases = require("../playtest/cases.js");
const Log = require("../playtest/log.js");

test("case IDs are unique, stable and bilingual", () => {
  assert.equal(cases.length, 16);
  assert.equal(new Set(cases.map(c => c.id)).size, cases.length);
  for (const item of cases) {
    assert.match(item.id, /^(GBC|AST)-\d\d$/);
    assert.equal(item.title.length, 2);
    assert.equal(item.setup.length, 2);
    assert.ok([...item.title, ...item.setup].every(s => s.trim()));
    assert.ok((Log.isGuard(item) ? ["locked", "break"] : ["hit", "miss"]).includes(item.type));
  }
  assert.equal(cases.find(c => c.id === "GBC-04").type, "locked");
  assert.equal(cases.find(c => c.id === "GBC-05").type, "break");
  assert.equal(cases.find(c => c.id === "GBC-06").type, "break");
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
  const report = Log.report(data, cases, false);
  assert.match(report, /by gamesplayer0813/);
  assert.match(report, /Held \| Broken \| Unclear/);
  assert.match(report, /Hit \| Miss \| Unclear/);
  assert.match(report, /Reference \| 0 \| 0 \| 1 \| 0/);
  assert.match(report, /Candidate \| 1 \| 1 \| 1 \| 2/);
  assert.match(report, /    # text\n    <img/);
  assert.doesNotMatch(report, /GBC-01|AST-01/);
  assert.match(Log.report(data, cases, true), /命中 \| 打空 \| 存疑/);
});
