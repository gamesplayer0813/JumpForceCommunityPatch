const { test } = require("node:test");
const assert = require("node:assert/strict");
const db = require("../feedback/catalog.js");
const labels = require("../feedback/labels.js");
const Review = require("../feedback/model.js");
const I18n = require("../playtest/i18n.js");

test("every issue has stable IDs, four language variants and traceable evidence", () => {
  assert.deepEqual(db.languages, I18n.languages);
  assert.equal(db.issues.length, Review.byId.size);
  const links = new Set();
  for (const [index, item] of db.issues.entries()) {
    assert.match(item.id, /^[A-Z]\d{2,}$/);
    assert.equal(item.rank, index + 1);
    assert.ok(item.tier >= (db.issues[index-1]?.tier ?? 0));
    for (const values of [item.title, item.check, labels.tiers[item.tier],
      labels.states[item.state], labels.areas[item.area], labels.fits[item.fit]]) {
      assert.equal(values.length, db.languages.length);
      assert.ok(values.every(value => value.trim() && !value.includes("�")));
    }
    assert.ok(item.refs.length);
    for (const key of item.refs) {
      const source = db.sources[key];
      assert.equal(new URL(source.url).protocol, "https:");
      assert.match(source.date, /^20\d\d(-\d\d(-\d\d)?)?$/);
      assert.ok(source.date <= db.asOf);
      links.add(key);
    }
    if (item.state === "recent") {
      assert.ok(item.refs.some(k => db.sources[k].date >= "2023" && db.sources[k].kind !== "JFCP"));
    }
  }
  assert.equal(links.size, Object.keys(db.sources).length);
});

test("partial Steam observations remain separate from personal decisions and unrelated launch issues", () => {
  const observations = Review.filter({}, {state:"observed"});
  assert.ok(observations.some(row => row.id === "U01"));
  for (const id of ["G01", "A01"]) {
    const trace = Review.byId.get(id);
    assert.equal(trace.state, "trace");
    assert.ok(trace.refs.includes("local"));
  }
  for (const row of observations) {
    assert.ok(row.refs.includes("local"));
    assert.equal(row.result, "todo");
    assert.equal(row.decision, "pending");
  }
  for (const id of ["P01", "P03", "U04"]) {
    const row = Review.byId.get(id);
    assert.ok(row.refs.includes("local"));
    assert.equal(row.state, "recent");
  }
  const custom = {U01:{...Review.baseline(Review.byId.get("U01")), result:"yes", note:"录像待核对"}};
  const restored = Review.restore(Review.serialize(custom));
  const [row] = Review.filter(restored, {state:"observed", result:"yes"}, "录像");
  assert.equal(row.id, "U01");
  assert.equal(row.note, "录像待核对");
});

test("proposals leave decisions and playtest results independent", () => {
  const all = Review.filter({});
  assert.ok(all.every(item => item.decision === "pending" && item.result === "todo"));
  assert.deepEqual(all.slice(0,2).map(item => item.id), ["G01","A01"]);
  const before = all.at(-1);
  const changes = {[before.id]:{...Review.baseline(before),tier:0,rank:1,result:"yes",note:"日本語 / 测试"}};
  const moved = Review.filter(changes);
  const item = moved.find(row => row.id === before.id);
  assert.equal(item.decision, "pending");
  assert.ok(moved.indexOf(item) < 2);
  assert.equal(Review.filter(changes,{tier:"0",result:"yes"},"日本語")[0].id,before.id);
  assert.equal(Review.filter(changes,{decision:"accept"}).length,0);
  assert.deepEqual(Review.restore(Review.serialize(changes)),changes);
  assert.equal(Review.byId.get(before.id).tier,4);
});

test("invalid imports never replace review data with unknown IDs or invalid statuses", () => {
  const original = Review.baseline(db.issues[0]);
  for (const bad of [{Z999:original}, {G01:{...original,rank:-3}},
    {G01:{...original,tier:99}}, {G01:{...original,decision:"toString"}},
    {G01:{...original,result:"unknown"}}, {G01:{...original,note:12}}]) {
    assert.throws(() => Review.restore(Review.serialize(bad)));
  }
  assert.throws(() => Review.restore('{"schema":"jfcp-playtest-1","rows":{}}'));
});
