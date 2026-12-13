"use strict";

const Review = (() => {
  const db = typeof module !== "undefined" ? require("./catalog.js") : Catalog;
  const labels = typeof module !== "undefined" ? require("./labels.js") : FeedbackLabels;
  const schema = "jfcp-feedback-1";
  const byId = new Map(db.issues.map(item => [item.id, item]));
  const baseline = item => ({
    tier: item.tier, rank: item.rank, result: "todo", decision: "pending", note: ""
  });
  const known = (list, key) => typeof key === "string" && Object.hasOwn(list, key);
  function validate(id, data) {
    if (!byId.has(id) || !data || !Number.isInteger(data.rank) || data.rank < 1 ||
        data.rank > 9999 || !Number.isInteger(data.tier) || data.tier < 0 ||
        data.tier >= labels.tiers.length || !known(labels.results, data.result) ||
        !known(labels.decisions, data.decision) || typeof data.note !== "string" ||
        data.note.length > 4000) throw new Error("Invalid review entry");
    const {rank, tier, result, decision, note} = data;
    return {rank, tier, result, decision, note};
  }

  function restore(text) {
    const value = JSON.parse(text);
    if (value?.schema !== schema || !value.changes || Array.isArray(value.changes) ||
        typeof value.changes !== "object") throw new Error("Invalid review");
    return Object.fromEntries(Object.entries(value.changes).map(([id, data]) => [id, validate(id, data)]));
  }

  const serialize = changes => JSON.stringify({schema, catalogDate: db.asOf, changes}, null, 2);
  const view = (item, changes) => ({...item, ...(changes[item.id] || baseline(item))});

  function filter(changes, filters = {}, query = "") {
    const term = query.trim().normalize("NFKC").toLowerCase();
    return db.issues.map(item => view(item, changes)).filter(item => {
      for (const [field, value] of Object.entries(filters)) {
        if (value !== "" && String(item[field]) !== value) return false;
      }
      return !term || [item.id, ...item.title, ...item.check, item.note].join(" ")
        .normalize("NFKC").toLowerCase().includes(term);
    }).sort((a, b) => a.tier - b.tier || a.rank - b.rank || a.id.localeCompare(b.id));
  }

  return {byId, baseline, view, filter, validate, restore, serialize};
})();

if (typeof module !== "undefined") module.exports = Review;
