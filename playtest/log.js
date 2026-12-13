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
  const names = (test, zh) => isGuard(test)
    ? (zh ? ["防住", "破防", "存疑"] : ["Held", "Broken", "Unclear"])
    : (zh ? ["命中", "打空", "存疑"] : ["Hit", "Miss", "Unclear"]);

  function restore(text, tests) {
    const input = JSON.parse(text);
    const data = empty();
    const isText = value => typeof value === "string" && value.length <= 4000;
    if (input?.schema !== data.schema || !input.rows || Array.isArray(input.rows) ||
        typeof input.rows !== "object" || !fields.every(field => isText(input[field]))) {
      throw new Error("Invalid session");
    }
    for (const field of fields) data[field] = input[field];
    for (const [id, row] of Object.entries(input.rows)) {
      if (!tests.some(test => test.id === id) || !isText(row?.notes) ||
          !sides.every(side => Array.isArray(row[side]) &&
            row[side].every(value => outcomes.includes(value)))) throw new Error("Invalid case");
      data.rows[id] = { notes: row.notes, reference: row.reference, candidate: row.candidate };
    }
    return data;
  }

  function report(data, tests, zh) {
    // Untrusted notes are indented as Markdown code blocks, including new lines.
    const note = value => value.split(/\r\n?|\n/).map(line => "    " + line).join("\n");
    const label = zh ? ["Steam 构建号", "参考版本", "候选版本", "对局条件"]
                     : ["Steam build", "Reference", "Candidate", "Match setup"];
    const lines = [
      "# Jump Force Community Patch", "", "Jump Force Community Patch by gamesplayer0813", "",
      zh ? "手工测试记录。存疑次数不计入有效样本。" : "Manual observations. Unclear trials are excluded from valid counts.", ""
    ];
    fields.forEach((field, index) => lines.push("## " + label[index], "", note(data[field] || "—"), ""));
    for (const test of tests) {
      const row = data.rows[test.id];
      if (!row || (!row.notes && !row.reference.length && !row.candidate.length)) continue;
      const columns = names(test, zh).join(" | ");
      lines.push("## " + test.id + " · " + test.title[Number(zh)], "",
        "| " + (zh ? "版本" : "Build") + " | " + columns + " | " + (zh ? "有效" : "Valid") + " |",
        "| --- | ---: | ---: | ---: | ---: |");
      sides.forEach((side, i) => {
        lines.push("| " + label[i+1] + " | " + totals(row[side]).join(" | ") +
          " | " + valid(row[side]) + " |");
      });
      lines.push("");
      if (row.notes) lines.push(note(row.notes), "");
    }
    return lines.join("\n");
  }
  return { sides, fields, outcomes, empty, newRow, totals, valid, isGuard, names, restore, report };
})();

if (typeof module !== "undefined") module.exports = Log;
