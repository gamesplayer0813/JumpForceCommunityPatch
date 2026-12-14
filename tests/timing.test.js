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

const recovery = (trialEnd, matched=true) => ({
  fps:60, matched, action:"stepInput",
  normalBlock:30, normalResume:33, normalResponse:43,
  protectedBlock:140, protectedResume:148, trialEnd,
});

test("post-block response subtracts each freeze separately and reports only observed differences", () => {
  for (let freeze = 0; freeze <= 20; freeze++) {
    for (let delay = 1; delay <= 25; delay++) {
      const m = {...recovery(140 + freeze + delay), protectedResume:140 + freeze};
      const result = Timing.evaluate("GBC-08", m, "first");
      assert.equal(result.scored, "first");
      assert.equal(result.normal, 10);
      assert.equal(result.elapsed, delay);
      assert.equal(result.delta, delay - 10);
      assert.equal(result.lowerBound, null);
      const noResponse = Timing.evaluate("GBC-08", m, "second");
      assert.equal(noResponse.delta, null);
      assert.equal(noResponse.lowerBound, delay < 10 ? null : delay - 10);
      assert.equal(noResponse.scored, delay < 10 ? "unclear" : "second");
    }
  }
  for (const value of [recovery(162,false), recovery(161)]) {
    const result = Timing.evaluate("GBC-08", value, value.matched ? "unclear" : "first");
    assert.equal(result.scored, "unclear");
    assert.equal(result.delta, null);
    assert.equal(result.lowerBound, null);
  }
});

test("recovery records retain raw observations, conservative totals, labels and per-side undo", () => {
  const data = Log.empty();
  const row = data.rows["GBC-08"] = Log.newRow();
  row.reference.push("first");  // Legacy manual observation
  const sample = recovery(162);
  Timing.record(row,"reference","first",sample,"GBC-08");
  sample.trialEnd = 0;
  Timing.record(row,"candidate","second",recovery(152),"GBC-08");
  Timing.record(row,"reference","second",recovery(166),"GBC-08");
  Timing.record(row,"candidate","first",recovery(163,false),"GBC-08");
  const copy = Log.restore(JSON.stringify(data),cases);
  assert.deepEqual(copy,data);
  assert.equal(row.recoveries[0].sample.trialEnd,162);
  assert.deepEqual(Timing.scores(row,"GBC-08","reference"),["first","first","second"]);
  assert.deepEqual(Timing.scores(row,"GBC-08","candidate"),["unclear","unclear"]);
  assert.deepEqual(row.candidate,["second","first"]);
  for (const lang of I18n.languages) {
    const report = Log.report(copy,cases,lang);
    assert.ok(report.includes(I18n.t(lang,"recoveryColumns")));
    assert.ok(report.includes("30 → 33 → 43 | 140 → 148 → 162 | 4 |"));
    assert.ok(report.includes("140 → 148 → 166 | > 8 |"));
    assert.ok(report.includes("140 → 148 → 152 | — | " + I18n.t(lang,"noResponse")));
    assert.ok(report.includes(I18n.t(lang,"shortObservation")));
    assert.ok(report.includes(I18n.t(lang,"needMatchedRecovery")));
    assert.doesNotMatch(report,/undefined|NaN|blob:|null/);
  }
  Timing.undo(row,"reference");
  assert.equal(row.recoveries.length,3);
  Timing.undo(row,"reference");
  Timing.undo(row,"candidate");
  Timing.undo(row,"candidate");
  assert.deepEqual(row,{reference:["first"], candidate:[], notes:""});
});

test("invalid frames and mixed evidence cannot enter a recovery log", () => {
  const row = Log.newRow();
  for (const diff of [
    {fps:0}, {fps:481}, {normalResponse:32}, {normalBlock:34}, {normalResume:30,normalResponse:30},
    {protectedResume:139}, {trialEnd:147}, {trialEnd:149.5}, {trialEnd:100000001},
    {action:"__proto__"}, {path:"file://private"}, {firstFree:100}, {matched:"true"},
  ]) {
    assert.throws(() => Timing.record(row,"reference","first",{...recovery(158),...diff},"GBC-08"));
  }
  assert.deepEqual(row,Log.newRow());
  Timing.record(row,"reference","second",recovery(158),"GBC-08");
  const e = row.recoveries[0];
  const load = (id, extra) => Log.restore(JSON.stringify({...Log.empty(),rows:{[id]:{...row,...extra}}}),cases);
  for (const evidence of [null, [e,e], [{...e,index:1}], [{...e,side:"candidate"}],
    [{...e,sample:sample(160)}], [{...e,sample:{...e.sample,filename:"private.mov"}}]]) {
    assert.throws(() => load("GBC-08",{recoveries:evidence}));
  }
  assert.throws(() => load("GBC-08",{timings:[]}));
  for (const id of ["GBC-04","GBC-09","AST-07"]) assert.throws(() => load(id,{}));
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

test("each guard scenario counts only its target window, with no opening hit in neutral", () => {
  for (let offset = 0; offset <= 15; offset++) {
    const value = sample(320 + offset);
    for (const id of ["GBC-01","GBC-02","GBC-03"]) {
      assert.equal(!Timing.evaluate(id,value).reason, offset > 0 && offset < 10);
    }
    assert.equal(!Timing.evaluate("GBC-04",value).reason, offset === 9);
    assert.equal(!Timing.evaluate("GBC-05",value).reason, offset === 10);
    assert.equal(Timing.evaluate("GBC-06",value).reason, "needNeutral");
  }
  assert.equal(Timing.evaluate("GBC-04",sample(329),"second").verdict,"protectedBreak");
  assert.equal(Timing.evaluate("GBC-05",sample(330),"first").verdict,"blockedCharge");
  assert.equal(Timing.evaluate("GBC-05",sample(330),"second").verdict,"consistent");
  assert.equal(Timing.evaluate("GBC-05",sample(330,false),"second").scored,"unclear");
});

test("overlap requires a second block before isolated release and impact during only the remaining lock", () => {
  // Compare the offset test to explicitly enumerated half-open video-frame intervals.
  for (let start = 1; start <= 11; start++) {
    for (let release = 1; release <= 11; release++) {
      const first = new Set(Array.from({length:release}, (_,i) => i));
      const second = new Set(Array.from({length:Math.max(0,10-start)}, (_,i) => start+i));
      for (let impact = 0; impact <= 11; impact++) {
        const both = [...first].some(n => second.has(n));
        const shouldCount = both && !first.has(impact) && second.has(impact);
        const trial = {...sample(320+impact),secondBlockAfter:start,singleFreeAfter:release};
        const result = Timing.evaluate("GBC-07",trial,"second");
        assert.equal(result.scored,shouldCount ? "second" : "unclear");
        if (shouldCount) assert.equal(result.verdict, "protectedBreak");
      }
    }
  }
  assert.equal(Timing.evaluate("GBC-07",sample(329)).reason, "needOverlap");
});

test("legacy out-of-window measurements stay auditable without inflating case coverage", () => {
  const data = Log.empty();
  const row = data.rows["GBC-04"] = Log.newRow();
  Timing.record(row,"reference","second",sample(328));
  Timing.record(row,"reference","second",sample(329));
  Timing.record(row,"candidate","first",sample(330));
  const raw = JSON.stringify(data);
  const copy = Log.restore(raw,cases);
  assert.deepEqual(Timing.scores(copy.rows["GBC-04"],"GBC-04","reference"),["unclear","second"]);
  assert.deepEqual(Timing.scores(copy.rows["GBC-04"],"GBC-04","candidate"),["unclear"]);
  const text = Log.report(copy,cases,"en");
  assert.match(text,/Reference \| 0 \| 1 \| 1 \| 1/);
  assert.match(text,/Candidate \| 0 \| 0 \| 1 \| 0/);
  assert.ok(text.includes("0 | Broken | Held | " + I18n.t("en","needLast")));
  assert.deepEqual(copy,data);
  Timing.undo(copy.rows["GBC-04"],"reference");
  assert.equal(Log.valid(Timing.scores(copy.rows["GBC-04"],"GBC-04","reference")),0);
});

test("overlap proof is local to GBC-07, optional in legacy data and validated on import", () => {
  const data = Log.empty();
  const row = data.rows["GBC-07"] = Log.newRow();
  const value = {...sample(327),secondBlockAfter:4,singleFreeAfter:7};
  Timing.record(row,"reference","second",value);
  Timing.record(row,"reference","first",sample(327));
  assert.deepEqual(Log.restore(JSON.stringify(data),cases),data);
  assert.deepEqual(Timing.scores(row,"GBC-07","reference"),["second","unclear"]);
  for (const lang of I18n.languages) {
    const report = Log.report(data,cases,lang);
    assert.ok(report.includes(" | 4 | 7 | " + I18n.t(lang,"protectedBreak")));
    assert.ok(report.includes(" | — | — | " + I18n.t(lang,"needOverlap")));
    assert.doesNotMatch(report,/undefined|NaN|blob:/);
  }
  assert.throws(() => Log.restore(JSON.stringify({...data,rows:{"GBC-01":row}}),cases));
  for (const invalid of [0, -1, 0.5, "3", null, undefined, 100000001]) {
    row.timings[0].sample.secondBlockAfter = invalid;
    assert.throws(() => Log.restore(JSON.stringify(data),cases));
  }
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
