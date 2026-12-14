"use strict";

// Video frame numbers are local to each clip. Compare delays from matched
// block impacts, never file timestamps or nominal engine ticks.
const Timing = (() => {
  const markers = ["controlBlock", "firstFree", "trialBlock", "contact"];
  const responseMarkers = [
    "normalBlock", "normalResume", "normalResponse", "protectedBlock", "protectedResume", "trialEnd"
  ];
  const actions = ["stepInput", "guardInput", "attackInput"];
  const overlap = ["secondBlockAfter", "singleFreeAfter"];
  const outcomes = ["first", "second", "unclear"];
  const canMeasure = id => /^GBC-0[1-57]$/.test(id);
  const frame = n => Number.isSafeInteger(n) && n >= 0 && n <= 100000000;
  const validRate = fps => Number.isFinite(fps) && fps >= 1 && fps <= 480;

  function analysis(m) {
    if (!m || !validRate(m.fps) ||
        !markers.every(k => frame(m[k])) ||
        (overlap.some(k => Object.hasOwn(m, k)) && !overlap.every(k => frame(m[k]) && m[k] > 0)) ||
        typeof m.matched !== "boolean") throw new Error("invalidTiming");
    const recovery = m.firstFree - m.controlBlock;
    const impact = m.contact - m.trialBlock;
    if (recovery <= 0 || impact < 0) throw new Error("invalidTiming");
    const delta = impact - recovery;
    // A zero gap between both attacks cannot establish which event was first.
    const expected = (!m.matched || impact === 0) ? "unclear" : delta < 0 ? "first" : "second";
    return { recovery, impact, delta, expected };
  }

  // GBC-08 starts at the block being studied, not at the previous attack.
  // Count from the first frame after hitstop in each clip. A clip that ends
  // before a response can supply a lower bound only, never a recovery time.
  function response(m, observed) {
    if (!m || !validRate(m.fps) || typeof m.matched !== "boolean" ||
        !actions.includes(m.action) || !outcomes.includes(observed) ||
        !responseMarkers.every(k => frame(m[k])) ||
        m.normalResume < m.normalBlock || m.normalResponse < m.normalResume ||
        m.protectedResume < m.protectedBlock || m.trialEnd < m.protectedResume ||
        m.normalResponse === m.normalBlock || m.trialEnd === m.protectedBlock) {
      throw new Error("invalidTiming");
    }
    const normal = m.normalResponse - m.normalResume;
    const elapsed = m.trialEnd - m.protectedResume;
    let reason = null;
    if (!m.matched) reason = "needMatchedRecovery";
    else if (observed === "second" && elapsed < normal) reason = "shortObservation";
    const scored = reason ? "unclear" : observed;
    return {
      normal, elapsed, reason, scored,
      delta: scored === "first" ? elapsed - normal : null,
      lowerBound: scored === "second" ? elapsed - normal : null,
      verdict: reason || (scored === "first" ? "responded" :
        scored === "second" ? "noResponseYet" : "unclear"),
    };
  }

  // Score only the setup chosen by the tester. Keep the original observation
  // in the JSON even if the clip was attached to the wrong timing window.
  function evaluate(id, sample, observed = "unclear") {
    if (id === "GBC-08") return response(sample, observed);
    const result = analysis(sample);
    const {expected, delta, impact} = result;
    if (!outcomes.includes(observed)) throw new Error("invalidTiming");
    let reason = null;
    if (id === "GBC-06") reason = "needNeutral";
    else if (expected === "unclear") reason = "unclear";
    else if (id === "GBC-04") reason = delta === -1 ? null : "needLast";
    else if (id === "GBC-05") reason = delta === 0 ? null : "needFree";
    else if (id === "GBC-07") {
      // All offsets use the first block as zero. The second hit must arrive
      // before the isolated first source releases. At impact only the later
      // lock should remain. The combined control supplies actual recovery.
      const {secondBlockAfter, singleFreeAfter} = sample;
      if (!(secondBlockAfter < singleFreeAfter && singleFreeAfter <= impact && delta < 0)) {
        reason = "needOverlap";
      }
    } else if (["GBC-01", "GBC-02", "GBC-03"].includes(id)) {
      if (delta >= 0) reason = "needLocked";
    } else throw new Error("invalidTiming");
    const scored = reason ? "unclear" : observed;
    const verdict = reason || (observed === "unclear" ? "unclear" :
      observed === expected ? "consistent" : expected === "first" ? "protectedBreak" : "blockedCharge");
    return {...result, reason, scored, verdict};
  }

  function scores(row, id, side) {
    const entries = id === "GBC-08" ? row.recoveries : row.timings;
    if (!entries?.length) return row[side];
    const values = row[side].slice();
    for (const entry of entries) {
      if (entry.side === side) {
        values[entry.index] = evaluate(id, entry.sample, row[side][entry.index]).scored;
      }
    }
    return values;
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

  function clean(value, recovery = false) {
    const allowed = recovery ? ["fps", "matched", "action", ...responseMarkers] :
      ["fps", "matched", ...markers];
    if (!recovery && value && overlap.some(k => Object.hasOwn(value, k))) allowed.push(...overlap);
    if (!value || typeof value !== "object" || Array.isArray(value) ||
        Object.keys(value).length !== allowed.length ||
        !allowed.every(k => Object.hasOwn(value, k))) throw new Error("invalidTiming");
    const copy = Object.fromEntries(allowed.map(k => [k, value[k]]));
    if (recovery) response(copy, "unclear");
    else analysis(copy);
    return copy;
  }

  function record(row, side, observation, sample, id) {
    if (!["reference","candidate"].includes(side) || !outcomes.includes(observation)) {
      throw new Error("invalidTiming");
    }
    const recovery = id === "GBC-08";
    const value = clean(sample, recovery);
    const actual = !recovery && analysis(value).expected === "unclear" ? "unclear" : observation;
    const entry = {side, index:row[side].length, sample:value};
    row[side].push(actual);
    (row[recovery ? "recoveries" : "timings"] ??= []).push(entry);
    return actual;
  }

  function undo(row, side) {
    if (!["reference","candidate"].includes(side)) throw new Error("invalidTiming");
    row[side].pop();
    for (const field of ["timings", "recoveries"]) {
      if (!row[field]) continue;
      row[field] = row[field].filter(x => x.side !== side || x.index < row[side].length);
      if (!row[field].length) delete row[field];
    }
  }

  function restore(row, id) {
    const recovery = id === "GBC-08";
    const entries = recovery ? row.recoveries : row.timings;
    if (!Array.isArray(entries)) throw new Error("invalidTiming");
    const seen = new Set();
    return entries.map(entry => {
      if (!entry || Object.keys(entry).length !== 3 ||
          !["reference","candidate"].includes(entry.side) || !Number.isSafeInteger(entry.index) ||
          entry.index < 0 || entry.index >= row[entry.side].length) throw new Error("invalidTiming");
      const {side,index} = entry;
      const key = side + "/" + index;
      if (seen.has(key)) throw new Error("invalidTiming");
      seen.add(key);
      const sample = clean(entry.sample, recovery);
      if (id !== "GBC-07" && Object.hasOwn(sample, overlap[0])) throw new Error("invalidTiming");
      if (!recovery && analysis(sample).expected === "unclear" && row[side][index] !== "unclear") {
        throw new Error("invalidTiming");
      }
      return {side, index, sample};
    });
  }
  return {markers, responseMarkers, actions, overlap, canMeasure, analysis, evaluate, scores,
    point, seek, record, undo, restore};
})();
if (typeof module !== "undefined") module.exports = Timing;
