"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const Timing = require("../playtest/timing.js");
const Log = require("../playtest/log.js");
const cases = require("../playtest/cases.js");
const I18n = require("../playtest/i18n.js");

const sample = (contact, matched=true) => ({
  fps:60, matched, controlBlock:91, firstFree:101, trialBlock:320, contact
});

test("a charged hit is protected only before recovery, with separate clip origins", () => {
  for (let k = 1; k <= 21; k++) {
    const result = Timing.analysis(sample(320 + k));
    assert.equal(result.recovery, 10);
    assert.equal(result.impact, k);
    assert.equal(result.delta, k - 10);
    assert.equal(result.expected, k < 10 ? "first" : "second");
  }
  assert.equal(Timing.analysis(sample(329)).expected, "first");
  assert.equal(Timing.analysis(sample(330)).expected, "second");
  assert.equal(Timing.analysis(sample(331)).expected, "second");
});

test("simultaneous opening hits or uncertain evidence never count as valid trials", () => {
  const row = Log.newRow();
  for (const value of [sample(320), sample(329, false), sample(330, false)]) {
    assert.equal(Timing.record(row,"reference","second",value), "unclear");
  }
  assert.equal(Log.valid(row.reference), 0);
  assert.deepEqual(Log.totals(row.reference), [0,0,3]);
});

test("a reported result remains independent of the predicted result", () => {
  const data = Log.empty();
  const row = data.rows["GBC-04"] = Log.newRow();
  row.reference.push("first");
  const source = sample(329);
  Timing.record(row, "reference", "second", source);
  source.contact = 330;
  Timing.record(row, "candidate", "first", source);
  const saved = Log.restore(JSON.stringify(data), cases);
  assert.deepEqual(saved,data);
  for (const lang of I18n.languages) {
    const report = Log.report(saved,cases,lang);
    assert.ok(report.includes(I18n.t(lang,"deltaNote")));
    assert.ok(report.includes(I18n.t(lang,"frames")));
    assert.ok(report.includes("91 → 101 | 320 → 329 | -1"));
    assert.doesNotMatch(report, /undefined|NaN|blob:/);
  }
  const english = Log.report(data, cases, "en");
  assert.ok(english.includes("Reference 2 | 60 | 91 → 101 | 320 → 329 | -1 | Held | Broken"));
  assert.ok(english.includes("Candidate 1 | 60 | 91 → 101 | 320 → 330 | 0 | Broken | Held"));
});

test("undo never detaches a measurement from a different observation", () => {
  const row = Log.newRow();
  Timing.record(row,"reference","first",sample(329));
  Timing.record(row,"candidate","second",sample(330));
  row.reference.push("second");
  Timing.undo(row,"reference");
  assert.equal(row.timings.length,2);
  Timing.undo(row,"reference");
  assert.equal(row.timings.length,1);
  assert.equal(row.timings[0].side,"candidate");
  Timing.undo(row,"candidate");
  assert.deepEqual(row,Log.newRow());
});

test("malformed markers, attachment paths and stale indexes fail without touching stored data", () => {
  for (const value of [
    sample(319), {...sample(329),firstFree:91}, {...sample(329),controlBlock:91.1},
    {...sample(329),fps:0}, {...sample(329),matched:1}, {...sample(329),fps:Infinity},
    {...sample(329),path:"personal recording"}, {...sample(329),fps:481},
  ]) {
    const row = Log.newRow();
    assert.throws(() => Timing.record(row,"candidate","second",value));
    assert.deepEqual(row,Log.newRow());
  }
  const data = Log.empty();
  const row = data.rows["GBC-01"] = Log.newRow();
  Timing.record(row,"reference","first",sample(329));
  const e = row.timings[0];
  for (const timings of [
    null, [e,e], [{...e,index:3}], [{...e,side:"not-a-side"}], [{...e,sample:sample(320)}],
    [{...e,sample:{...sample(329),url:"blob:local-file"}}],
  ]) {
    const bad = {...data,rows:{"GBC-01":{...row,timings}}};
    assert.throws(() => Log.restore(JSON.stringify(bad),cases));
  }
  assert.throws(() => Log.restore(JSON.stringify({...data,rows:{"AST-01":row}}),cases));
});

test("seek uses the middle of each nominal frame and stays inside the clip", () => {
  for (const fps of [24,30,59.94,60,120,144]) {
    for (const frame of [0,1,12,100]) {
      assert.equal(Timing.point(Timing.seek(frame,fps,10), fps),frame);
    }
  }
  assert.ok(Timing.seek(9999,60,1) < 1);
  assert.ok(Timing.seek(-1,60,1) >= 0);
  assert.throws(() => Timing.seek(1,60,Infinity));
});

test("offline video review prohibits connections and stores no file names", () => {
  const root = path.resolve(__dirname,"../playtest");
  const html = fs.readFileSync(path.join(root,"index.html"),"utf8");
  assert.match(html,/media-src blob:/);
  assert.match(html,/connect-src 'none'/);
  const code = fs.readFileSync(path.join(root,"review.js"),"utf8");
  assert.doesNotMatch(code,/fetch\(|XMLHttpRequest|getDisplayMedia|\.files.*\.name|FileReader|\.innerHTML/);
  assert.match(code,/URL\.revokeObjectURL/);
});
