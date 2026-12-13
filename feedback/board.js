"use strict";

(() => {
  const $ = id => document.getElementById(id);
  const db = Catalog;
  const labels = FeedbackLabels;
  const storeKey = "jfcp-feedback-1";
  const fields = {
    tier: labels.tiers, area: labels.areas, state: labels.states,
    fit: labels.fits, result: labels.results, decision: labels.decisions
  };
  let language = I18n.select("", navigator.languages?.length ? navigator.languages : [navigator.language]);
  let edits = {}, storage = true;
  try {
    language = I18n.select(localStorage.getItem(storeKey + "-lang"), [language]);
    const saved = localStorage.getItem(storeKey);
    if (saved) edits = Review.restore(saved);
  } catch { storage = false; }

  let selected = db.issues[0].id, visible = [];
  const filters = Object.fromEntries(Object.keys(fields).map(key => [key, ""]));
  const text = values => values[db.languages.indexOf(language)];
  const ui = key => text(labels.ui[key]);
  const col = key => text(labels.columns[key]);
  const val = (field, value) => text(fields[field][value]);
  const el = (type, value, cls) => {
    const element = document.createElement(type);
    element.textContent = value;
    if (cls) element.className = cls;
    return element;
  };

  function save() {
    if (storage) {
      try {
        localStorage.setItem(storeKey, Review.serialize(edits));
        localStorage.setItem(storeKey + "-lang", language);
      } catch { storage = false; }
    }
    $("message").textContent = ui(storage ? "saved" : "memory");
  }

  function options(select, field, current, allowAll = false) {
    select.replaceChildren();
    if (allowAll) select.add(new Option(ui("all"), ""));
    for (const key of Object.keys(fields[field])) {
      select.add(new Option(val(field, key), key));
    }
    select.value = String(current);
  }

  function renderFilters() {
    $("filters").replaceChildren();
    for (const field of Object.keys(fields)) {
      const label = el("label", col(field));
      const select = document.createElement("select");
      select.id = "filter-" + field;
      options(select, field, filters[field], true);
      select.onchange = () => {
        filters[field] = select.value;
        render(true);
      };
      label.append(select);
      $("filters").append(label);
    }
  }

  function choose(id, reveal = false) {
    const current = visible.findIndex(item => item.id === id);
    $("detail").hidden = current < 0;
    if (current < 0) return;
    const old = $("item-" + selected);
    if (old) old.removeAttribute("aria-current");
    selected = id;
    const row = $("item-" + selected);
    row.setAttribute("aria-current", "true");
    if (reveal) row.scrollIntoView?.({block: "nearest"});
    const item = visible[current];
    $("prev").disabled = current === 0;
    $("next").disabled = current === visible.length - 1;
    $("eyebrow").textContent = item.id + "  /  " + val("area", item.area);
    $("subject").textContent = text(item.title);
    $("context").replaceChildren(
      el("span", val("state", item.state)),
      el("span", col("fit") + " · " + val("fit", item.fit))
    );
    $("reason").textContent = text(item.check);
    $("sources").replaceChildren(el("b", col("sources")));
    for (const key of item.refs) {
      const source = db.sources[key];
      const link = el("a", source.kind + " · " + source.date);
      link.href = source.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      $("sources").append(link);
    }
    for (const key of ["tier", "decision", "result"]) options($(key), key, item[key]);
    $("rank").value = item.rank;
    $("note").value = item.note;
  }

  function render(top = false, reveal = false) {
    visible = Review.filter(edits, filters, $("search").value);
    $("shown").textContent = visible.length + " / " + db.issues.length;
    $("accepted").textContent = Object.values(edits).filter(item => item.decision === "accept").length;
    $("empty").hidden = visible.length !== 0;
    const fragment = document.createDocumentFragment();
    for (const item of visible) {
      const tr = document.createElement("tr");
      tr.id = "item-" + item.id;
      const tier = el("td", "");
      tier.append(el("span", "P" + item.tier, "badge t" + item.tier), el("small", String(item.rank)));
      const title = el("td", "");
      const button = el("button", text(item.title), "open");
      button.onclick = () => {
        choose(item.id);
        if (window.matchMedia?.("(max-width: 960px)").matches) $("detail").scrollIntoView({block:"start"});
      };
      title.append(el("small", item.id + " · " + val("area",item.area)), button);
      const status = el("td", val("state", item.state));
      status.append(el("small", val("result", item.result)));
      const decision = el("td", val("decision", item.decision), "decision " + item.decision);
      tr.append(tier, title, status, decision);
      fragment.append(tr);
    }
    $("items").replaceChildren(fragment);
    if (top) $("scroller").scrollTop = 0;
    choose(visible.some(item => item.id === selected) ? selected : visible[0]?.id, reveal);
  }

  function translate() {
    document.documentElement.lang = language;
    document.title = "JFCP · " + text(labels.heading);
    $("language").value = language;
    $("build").textContent = text(labels.subtitle) + " " + db.build + "  /  " + db.asOf;
    document.querySelectorAll("[data-label]").forEach(e => e.textContent = text(labels[e.dataset.label]));
    document.querySelectorAll("[data-ui]").forEach(e => e.textContent = ui(e.dataset.ui));
    document.querySelectorAll("[data-col]").forEach(e => e.textContent = col(e.dataset.col));
    $("search").placeholder = ui("search");
    for (const [id, key] of Object.entries({prev:"previous",next:"next",language:"lang",search:"search"})) {
      $(id).setAttribute("aria-label", ui(key));
    }
    $("message").textContent = ui(storage ? "saved" : "memory");
    renderFilters();
    render();
  }

  function change(key, value) {
    const item = Review.byId.get(selected);
    edits[selected] = Review.validate(selected, {...Review.view(item, edits), [key]: value});
    save();
    if (key !== "note") render(false, true);
  }

  for (const key of ["tier", "rank", "result", "decision"]) {
    $(key).onchange = () => {
      if (key === "rank" && !$("rank").checkValidity()) {
        $("rank").value = Review.view(Review.byId.get(selected), edits).rank;
        return;
      }
      change(key, ["tier", "rank"].includes(key) ? Number($(key).value) : $(key).value);
    };
  }
  $("note").oninput = () => change("note", $("note").value);
  $("language").onchange = () => { language = $("language").value; translate(); save(); };
  $("search").oninput = () => render(true);
  $("clear").onclick = () => {
    $("search").value = "";
    for (const key of Object.keys(filters)) filters[key] = "";
    renderFilters();
    render(true, true);
  };
  for (const [id, step] of [["prev", -1], ["next", 1]]) {
    $(id).onclick = () => {
      const index = visible.findIndex(item => item.id === selected);
      if (visible[index + step]) choose(visible[index + step].id, true);
    };
  }
  $("reset").onclick = () => {
    if (!edits[selected] || !confirm(ui("confirm"))) return;
    delete edits[selected];
    save();
    render(false, true);
  };
  $("load").onclick = () => $("file").click();
  $("file").onchange = async () => {
    const file = $("file").files[0];
    if (!file) return;
    try {
      const incoming = Review.restore(await file.text());
      if (Object.keys(edits).length && !confirm(ui("overwrite"))) return;
      edits = incoming;
      save();
      render(true, true);
    } catch { $("message").textContent = ui("invalid"); }
    finally { $("file").value = ""; }
  };
  $("save").onclick = () => {
    const blob = new Blob([Review.serialize(edits)], {type:"application/json;charset=utf-8"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "jfcp-feedback-" + new Date().toISOString().slice(0, 10) + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
  translate();
})();
