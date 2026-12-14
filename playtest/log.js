// Data stays in this browser unless the tester exports a file.
const Log = (() => {
  const sides = ["reference", "candidate"];
  const fields = ["build", "reference", "candidate", "setup"];
  const outcomes = ["first", "second", "unclear"];
  const empty = () => ({
    schema: "jfcp-playtest-1", build: "", reference: "", candidate: "", setup: "", rows: {}
  });
  const newRow = () => ({ reference: [], candidate: [], notes: "" });
  const totals = row => outcomes.map(outcome => row.filter(x => x === outcome).length);
  const valid = list => list.filter(x => x !== "unclear").length;
  const isGuard = test => test.id.startsWith("GBC");
  const group = test => ({GBC:"gbc", AST:"asta", NAV:"navigation", CAC:"avatars"})[test.id.split("-")[0]];
  const isMenu = test => ["navigation","avatars"].includes(group(test));
  const i18n = typeof module !== "undefined" ? require("./i18n.js") : I18n;
  const timing = typeof module !== "undefined" ? require("./timing.js") : Timing;
  const names = (test, language) => (isMenu(test) ? ["pass", "fail", "unclear"] :
    test.type === "recovery" ? ["responded", "noResponse", "unclear"] :
    isGuard(test) ? ["held", "broken", "unclear"] : ["landed", "whiff", "unclear"])
    .map(key => i18n.t(language, key));

  function restore(text, tests) {
    const input = JSON.parse(text);
    const data = empty();
    const isText = value => typeof value === "string" && value.length <= 4000;
    if (input?.schema !== data.schema || !input.rows || Array.isArray(input.rows) ||
        typeof input.rows !== "object" || !fields.every(field => isText(input[field]))) {
      throw new Error("Invalid session");
    }
    for (const field of fields) data[field] = input[field];
    if (Object.hasOwn(input, "startCase")) {
      if (!tests.some(test => test.id === input.startCase)) throw new Error("Invalid case");
      data.startCase = input.startCase;
    }
    for (const [id, row] of Object.entries(input.rows)) {
      if (!tests.some(test => test.id === id) || !isText(row?.notes) ||
          !sides.every(side => Array.isArray(row[side]) &&
            row[side].every(value => outcomes.includes(value)))) throw new Error("Invalid case");
      data.rows[id] = { notes: row.notes, reference: row.reference, candidate: row.candidate };
      if (Object.hasOwn(row, "timings")) {
        // Older versions offered timing on the neutral control. Keep such
        // observations visible, but never score them as a neutral trial.
        if (!timing.canMeasure(id) && id !== "GBC-06") throw new Error("Invalid case");
        data.rows[id].timings = timing.restore(row, id);
      }
      if (Object.hasOwn(row, "recoveries")) {
        if (id !== "GBC-08") throw new Error("Invalid case");
        data.rows[id].recoveries = timing.restore(row, id);
      }
    }
    return data;
  }

  function report(data, tests, language) {
    const t = key => i18n.t(language, key);
    const menu = tests.length && isMenu(tests[0]);
    const note = value => value.split(/\r\n?|\n/).map(line => "    " + line).join("\n");
    const label = ["build", "ref", "cand", menu ? "menuSetup" : "setup"].map(t);
    const lines = [
      "# Jump Force Community Patch · " + t(menu ? "menuChecks" : "log"), "", "Jump Force Community Patch by gamesplayer0813", "",
      t("manual"), "", t("scope"), ""
    ];
    fields.forEach((field, index) => lines.push("## " + label[index], "", note(data[field] || "—"), ""));
    for (const test of tests) {
      const row = data.rows[test.id];
      if (!row || (!row.notes && !row.reference.length && !row.candidate.length)) continue;
      const columns = names(test, language).join(" | ");
      lines.push("## " + test.id + " · " + test.title[language], "");
      if (isMenu(test) || isGuard(test)) lines.push(test.setup[language], "", t(test.type), "");
      lines.push("| " + t("version") + " | " + columns + " | " + t("valid") + " |",
        "| --- | ---: | ---: | ---: | ---: |");
      sides.forEach((side, i) => {
        const values = timing.scores(row, test.id, side);
        lines.push("| " + label[i+1] + " | " + totals(values).join(" | ") +
          " | " + valid(values) + " |");
      });
      lines.push("");
      if (row.timings?.length) {
        const extra = test.id === "GBC-07";
        lines.push("### " + t("frames"), "",
          "| # | FPS | " + t("controlClip") + " | " + t("trialClip") +
          " | Δ | " + t("expect") + " | " + t("observed") + " | " +
          (extra ? t("secondBlockAfter") + " | " + t("singleFreeAfter") + " | " : "") +
          t("caseReview") + " |",
          "| --- | ---: | --- | --- | ---: | --- | --- |" + (extra ? " ---: | ---: |" : "") + " --- |");
        const labels = names(test, language);
        for (const {side, index, sample} of row.timings) {
          const result = timing.evaluate(test.id, sample, row[side][index]);
          const name = label[sides.indexOf(side)+1];
          const target = labels[outcomes.indexOf(result.expected)];
          const observed = labels[outcomes.indexOf(row[side][index])];
          lines.push("| " + [name + " " + (index + 1), sample.fps,
            sample.controlBlock + " → " + sample.firstFree, sample.trialBlock + " → " + sample.contact,
            result.delta, target, observed,
            ...(extra ? timing.overlap.map(k => sample[k] ?? "—") : []),
            t(result.verdict)].join(" | ") + " |");
        }
        lines.push("", t("deltaNote"), "", t("timingScope"), "");
      }
      if (row.recoveries?.length) {
        lines.push("### " + t("recoveryFrames"), "", t("recoveryColumns"), "",
          "| # | FPS | " + t("attemptedAction") + " | " + t("normalClip") + " | " +
          t("protectedClip") + " | Δ | " + t("observed") + " | " + t("caseReview") + " |",
          "| --- | ---: | --- | --- | --- | ---: | --- | --- |");
        const labels = names(test, language);
        for (const {side, index, sample} of row.recoveries) {
          const observed = row[side][index];
          const result = timing.evaluate(test.id, sample, observed);
          const delta = result.delta ?? (result.lowerBound === null ? "—" : "> " + result.lowerBound);
          const name = label[sides.indexOf(side) + 1];
          lines.push("| " + [name + " " + (index + 1), sample.fps, t(sample.action),
            sample.normalBlock + " → " + sample.normalResume + " → " + sample.normalResponse,
            sample.protectedBlock + " → " + sample.protectedResume + " → " + sample.trialEnd,
            delta, labels[outcomes.indexOf(observed)], t(result.verdict)].join(" | ") + " |");
        }
        lines.push("", t("recoveryNote"), "", t("timingScope"), "");
      }
      if (row.notes) lines.push(note(row.notes), "");
    }
    return lines.join("\n");
  }
  return { sides, fields, outcomes, empty, newRow, totals, valid, isGuard, group, isMenu, names, restore, report };
})();

if (typeof module !== "undefined") module.exports = Log;
