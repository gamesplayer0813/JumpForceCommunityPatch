"use strict";

// Video frame numbers are local to each clip. Compare delays from matched
// block impacts, never file timestamps or nominal engine ticks.
const Timing = (() => {
  const markers = ["controlBlock", "firstFree", "trialBlock", "contact"];
  const outcomes = ["first", "second", "unclear"];

  function analysis(m) {
    if (!m || !Number.isFinite(m.fps) || m.fps < 1 || m.fps > 480 ||
        !markers.every(k => Number.isSafeInteger(m[k]) && m[k] >= 0 && m[k] <= 100000000) ||
        typeof m.matched !== "boolean") throw new Error("invalidTiming");
    const recovery = m.firstFree - m.controlBlock;
    const impact = m.contact - m.trialBlock;
    if (recovery <= 0 || impact < 0) throw new Error("invalidTiming");
    const delta = impact - recovery;
    // A zero gap between both attacks cannot establish which event was first.
    const expected = (!m.matched || impact === 0) ? "unclear" : delta < 0 ? "first" : "second";
    return { recovery, impact, delta, expected };
  }

  function point(seconds, fps) {
    if (!Number.isFinite(seconds) || seconds < 0 || !Number.isFinite(fps) || fps <= 0) {
      throw new Error("invalidTiming");
    }
    return Math.floor(seconds * fps + 1e-7);
  }

  function seek(frame, fps, duration) {
    if (!Number.isFinite(duration) || duration <= 0 || !Number.isSafeInteger(frame) ||
        !Number.isFinite(fps) || fps <= 0) throw new Error("invalidTiming");
    return Math.max(0, Math.min((Math.max(0, frame) + 0.5) / fps, duration - 0.0001));
  }

  function clean(value) {
    const allowed = ["fps", "matched", ...markers];
    if (!value || typeof value !== "object" || Array.isArray(value) ||
        Object.keys(value).length !== allowed.length ||
        !allowed.every(k => Object.hasOwn(value, k))) throw new Error("invalidTiming");
    const copy = Object.fromEntries(allowed.map(k => [k, value[k]]));
    analysis(copy);
    return copy;
  }

  function record(row, side, observation, sample) {
    if (!["reference","candidate"].includes(side) || !outcomes.includes(observation)) {
      throw new Error("invalidTiming");
    }
    const value = clean(sample);
    const result = analysis(value);
    const actual = result.expected === "unclear" ? "unclear" : observation;
    const entry = {side, index:row[side].length, sample:value};
    row[side].push(actual);
    (row.timings ??= []).push(entry);
    return actual;
  }

  function undo(row, side) {
    if (!["reference","candidate"].includes(side)) throw new Error("invalidTiming");
    row[side].pop();
    if (row.timings) {
      row.timings = row.timings.filter(x => x.side !== side || x.index < row[side].length);
      if (!row.timings.length) delete row.timings;
    }
  }

  function restore(row) {
    if (!Array.isArray(row.timings)) throw new Error("invalidTiming");
    const seen = new Set();
    return row.timings.map(entry => {
      if (!entry || Object.keys(entry).length !== 3 ||
          !["reference","candidate"].includes(entry.side) || !Number.isSafeInteger(entry.index) ||
          entry.index < 0 || entry.index >= row[entry.side].length) throw new Error("invalidTiming");
      const {side,index} = entry;
      const key = side + "/" + index;
      if (seen.has(key)) throw new Error("invalidTiming");
      seen.add(key);
      const sample = clean(entry.sample);
      if (analysis(sample).expected === "unclear" && row[side][index] !== "unclear") {
        throw new Error("invalidTiming");
      }
      return {side, index, sample};
    });
  }
  return {markers, analysis, point, seek, record, undo, restore};
})();
if (typeof module !== "undefined") module.exports = Timing;
