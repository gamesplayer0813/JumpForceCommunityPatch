"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const root = document.documentElement;
  const modal = $("dialog"), fields = $("fields"), form = $("form");
  const model = JFMenu;
  const { routes } = model;
  const stored = { revision: 0, state: {active: null, slots: []}, canUndo: false };
  let language = menuLanguages.find(lang => navigator.language === lang) ||
    (navigator.language.startsWith("zh") ? "zh-CN" : navigator.language.startsWith("ja") ? "ja" : "en");
  let token = "", catalog = {}, installed = null, index = 0, busy = false;
  let submit, toastTimer, closed = false, floating = null;
  let baseLanguage = null, session = {state:"idle"}, pollTimer, pollGeneration = 0;
  const playing = () => ["starting", "active", "restoring"].includes(session.state);
  const t = key => menuStrings[key][menuLanguages.indexOf(language)];
  const item = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  function icon(name) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    const use = document.createElementNS(ns, "use");
    use.setAttribute("href", "#" + name);
    svg.append(use);
    svg.setAttribute("aria-hidden", "true");
    return svg;
  }
  function button(label, callback, style = "", symbol = "") {
    const b = item("button", undefined, style);
    b.type = "button";
    if (symbol) b.append(icon(symbol));
    if (style !== "square") b.append(item("span", label));
    b.title = label;
    b.setAttribute("aria-label", label);
    b.addEventListener("click", () => { if (!busy) callback(); });
    return b;
  }
  function notify(text) {
    clearTimeout(toastTimer);
    $("toast").textContent = text;
    $("toast").hidden = false;
    toastTimer = setTimeout(() => { $("toast").hidden = true; }, 3600);
  }
  function notice(text) {
    $("notice").textContent = text;
    $("notice").hidden = !text;
  }
  function failure(error) {
    const text = ["invalid", "duplicate", "duplicatePair"].includes(error.message) ? t(error.message) : error.message || t("invalid");
    if (modal.open) {
      $("error").textContent = text;
      $("error").hidden = false;
    } else {
      notice(text);
      if (floating) floating.document.querySelector("[role=alert]").textContent = text;
    }
  }
  async function request(action, payload = {}) {
    if (!token) throw new Error(t("preview"));
    let data, response;
    try {
      response = await fetch("/api/" + action, {
        method: "POST", cache: "no-store", credentials: "omit",
        headers: { "Content-Type": "application/json", "X-JFCP-Session": token },
        body: JSON.stringify(payload),
      });
      data = await response.json();
    } catch {
      throw new Error(t("expired"));
    }
    if (!response.ok) throw new Error(data.error || t("expired"));
    return data;
  }
  async function task(work, loading) {
    if (busy || closed) return;
    busy = true;
    root.setAttribute("aria-busy", "true");
    document.querySelector("main").inert = true;
    document.querySelector("header").inert = true;
    form.inert = true;
    if (floating) floating.document.body.inert = true;
    $("error").hidden = true;
    if (loading) {
      $("error").textContent = t(loading);
      $("error").hidden = false;
    }
    try {
      await work();
    } catch (error) {
      failure(error);
    } finally {
      busy = false;
      root.removeAttribute("aria-busy");
      document.querySelector("main").inert = closed;
      document.querySelector("header").inert = closed;
      form.inert = false;
      if (floating) floating.document.body.inert = false;
    }
  }
  function open(title, confirm, action, pending) {
    if (modal.open) modal.close();
    delete modal.dataset.launch;
    form.reset();
    fields.replaceChildren();
    $("modalTitle").textContent = title;
    $("error").hidden = true;
    const save = button(confirm, () => {}, "primary");
    save.type = "submit";
    $("buttons").replaceChildren(button(t("cancel"), () => modal.close(), "quiet"), save);
    submit = () => task(action, pending);
  }
  function destroy(label, action, warning = "") {
    $("buttons").prepend(button(t("remove"), () => {
      open(t("remove"), t("remove"), () => commit(action));
      fields.append(item("strong", label), item("p", t("deleteText")));
      if (warning) fields.append(item("p", warning));
      modal.showModal();
      $("cancel").focus();
    }, "danger"));
  }
  function input(value, maxLength=40, required=true) {
    const node = item("input");
    node.value = value;
    node.maxLength = maxLength;
    node.required = required;
    node.autocomplete = "off";
    return node;
  }
  function select(rows, selected, label) {
    const node = item("select");
    node.setAttribute("aria-label", label);
    for (const [id, text] of rows) node.add(new Option(text, id));
    if (selected !== null && selected !== undefined) node.value = String(selected);
    return node;
  }
  function field(title, control, half) {
    const node = item("label", undefined, half ? "half" : "");
    node.append(item("span", title), control);
    fields.append(node);
    return control;
  }
  function status() {
    const waiting = playing() || session.state === "recover";
    $("remove").hidden = !installed;
    $("remove").title = t("restore");
    $("recover").hidden = session.state !== "recover";
    $("installState").textContent = installed ? t("installed") + " · " + t(installed) :
      session.state === "idle" ? t("uninstalled") : t("session_" + session.state);
    $("launch").disabled = !token || !!installed || waiting;
    $("backup").disabled = !token;
    $("intro").disabled = !token || waiting;
    $("lookup").disabled = !token;
  }
  function updateSession(value) {
    clearTimeout(pollTimer);
    session = value || {state:"idle"};
    const generation = ++pollGeneration;
    status();
    if (session.error) notice(session.error);
    if (playing() && !closed) {
      let interrupted = false;
      const poll = async () => {
        if (closed || generation !== pollGeneration) return;
        try {
          const latest = await request("session", {language});
          if (closed || generation !== pollGeneration) return;
          if (interrupted) notice("");
          updateSession(latest);
        } catch (error) {
          if (closed || generation !== pollGeneration) return;
          interrupted = true;
          notice(error.message);
          pollTimer = setTimeout(poll, 5000);
        }
      };
      pollTimer = setTimeout(poll, 3000);
    }
  }
  function choose(route, focus=false) {
    index = route;
    const id = routes[index];
    $("title").textContent = t(id);
    $("category").textContent = String(index + 1).padStart(2, "0") + "   /   " + t("category");
    $("summary").textContent = t(id + "Text");
    $("launch").querySelector("span").textContent = t(id === "online" ? "stock" : "launch");
    Array.from($("routes").children).forEach((b,i) => {
      b.setAttribute("aria-pressed", String(i === index));
    });
    if (focus) $("routes").children[index].focus();
  }
  function routesUI() {
    $("routes").replaceChildren();
    routes.forEach((route, i) => {
      const b = button(t(route), () => choose(i));
      b.prepend(item("span", String(i + 1).padStart(2, "0")));
      b.addEventListener("focus", () => choose(i));
      b.addEventListener("dblclick", () => launch());
      $("routes").append(b);
    });
    choose(index);
  }
  function launch(original = false) {
    if (busy || !token || installed || modal.open || $("launch").disabled) return;
    const route = routes[index];
    const stock = original === true || route === "online";
    const label = t(stock ? "stock" : "launch");
    const options = {text:"steam", guard:false, tracking:false, short:false};
    let mode = "counter";
    open(label, label, async () => {
      try {
        if (stock) {
          const data = await request("launch", {language, route, installed, confirmed: true});
          installed = data.installed;
        } else {
          const sessionPlan = model.offlineRequest(route, mode, options);
          updateSession(await request("offline", {language,...sessionPlan,confirmed:true}));
        }
      } catch (error) {
        const current = await request("status", {language}).catch(() => null);
        if (current) {
          installed = current.installed;
          updateSession(await request("session",{language}).catch(() => session));
        }
        throw error;
      }
      modal.close();
      status();
      notify(t("launched"));
    }, "launching");
    modal.dataset.launch = stock ? "stock" : "offline";
    if (stock) {
      fields.append(item("p",t("stockInfo")),item("p", t("caution")));
      if (route === "online") fields.append(item("strong",t("onlineWarning")));
    } else {
      const hint = item("p",t("confirmLaunch"));
      const switches = [];
      const stockButton = button(t("stock"), () => { modal.close(); launch(true); }, "quiet");
      $("buttons").prepend(stockButton);
      const result = item("p", undefined, "details");
      result.setAttribute("role","status");
      result.hidden = true;
      if (route === "offline") {
        const modes = ["counter", ...Object.keys(model.drills)].map(id => [id, t(id)]);
        const practice = field(t("battleMode"), select(modes,mode,t("battleMode")));
        const pair = button(t("pair"), () => task(async () => {
          const reply = await request("pair", {
            language, route:model.drills[mode].route, confirmed:true,
            options:{text:options.text, short:options.short},
          });
          $("error").hidden = true;
          result.textContent = t("pairDone").replace("{file}", ".local/reports/" + reply.file);
          result.hidden = false;
        }, "pairBusy"), "quiet", "save-icon");
        pair.disabled = pair.hidden = true;
        $("buttons").prepend(pair);
        hint.setAttribute("aria-live","polite");
        practice.onchange = () => {
          mode = practice.value;
          const drill = model.drills[mode];
          hint.textContent = t(drill?.hint || "confirmLaunch");
          result.hidden = true;
          pair.disabled = pair.hidden = !drill;
          stockButton.disabled = stockButton.hidden = Boolean(drill);
          for (const toggle of switches) {
            toggle.disabled = toggle.parentElement.hidden = Boolean(drill);
          }
        };
      } else {
        fields.append(item("strong",t(route)));
      }
      fields.append(hint);
      const languages = [["steam",t("followSteam")]];
      if (baseLanguage === "en") {
        for (const option of $("language").options) {
          if (option.value !== "en") languages.push([option.value,option.textContent]);
        }
      }
      const choice = field(t("gameText"),select(languages,"steam",t("gameText")));
      choice.disabled = languages.length === 1;
      choice.onchange = () => { options.text = choice.value; result.hidden = true; };
      fields.append(item("p", t(baseLanguage === "en" ? "overlayHint" : "baseHint"),"details"));
      const group = item("div",undefined,"offline-options");
      for (const [key,title] of [["short","sessionIntro"],["guard","guardExperiment"],["tracking","trackingExperiment"]]) {
        const row = item("label");
        const toggle = item("input");
        toggle.type = "checkbox";
        if (key !== "short") switches.push(toggle);
        toggle.onchange = () => { options[key] = toggle.checked; result.hidden = true; };
        row.append(toggle,item("span",t(title)));
        group.append(row);
      }
      fields.append(group,item("p",t("offlineWarning"),"details"),result);
    }
    modal.showModal();
    $("buttons").lastElementChild.focus();
  }
  function removePatch() {
    open(t("restore"), t("restore"), async () => {
      installed = (await request("remove", {language, installed, confirmed:true})).installed;
      modal.close();
      status();
      notify(t("restored"));
    }, "busy");
    fields.append(item("strong", t(installed)), item("p", t("restoreText")));
    modal.showModal();
  }
  async function commit(operation) {
    const update = operation.type === "undo" ? undefined : model.change(stored.state, operation);
    try {
      const reply = await request(update ? "save" : "undo", {language, state:update, revision:stored.revision});
      Object.assign(stored, reply);
      if (modal.open) modal.close();
      profiles();
      notice("");
      notify(t(update ? "saved" : "undone"));
    } catch (error) {
      profiles();
      throw error;
    }
  }
  function profileForm(edit) {
    const slot = model.current(stored.state);
    const name = input(edit ? slot.name : "");
    const numbers = edit ? [slot.number] : model.freeSlots(stored.state);
    const slotPicker = select(numbers.map(n => [n, "#" + n]), numbers[0], t("slot"));
    slotPicker.disabled = edit;
    open(t(edit ? "editSlot" : "addSlot"), t("save"), () => commit({
      type:edit ? "renameSlot" : "addSlot", number:Number(slotPicker.value), name:name.value,
    }));
    field(t("slot"), slotPicker, true);
    field(t("name"), name, true);
    fields.append(item("p", t("scope")));
    if (edit) destroy(slot.name, {type:"dropSlot"});
    modal.showModal();
    name.focus();
  }
  function presetForm(group, edit) {
    const slot = model.current(stored.state);
    const preset = edit ? model.selected(slot, group) : undefined;
    const name = input(preset?.name || "");
    const notes = input(preset?.notes || "", 200, false);
    const search = input("", 60, false);
    search.type = "search";
    const controls = {}, lists = {};
    const save = type => {
      const items = Object.fromEntries(Object.entries(controls).map(([k, control]) => [k, control.value]));
      return commit({type, group, name:name.value, notes:notes.value, items});
    };
    open(t(group) + "  /  " + slot.name, t("save"), () => save(edit ? "edit" : "create"));
    field(t("name"), name, true);
    field(t("search"), search, true);
    for (const [key, kind] of Object.entries(model.fields[group])) {
      const label = t(kind) + (key.match(/\d$/) ? " " + key.slice(-1) : "");
      const list = catalog[kind].map(([id, text]) => [id, (text ? text + "  " : "") + "#" + id]);
      lists[key] = [["", t("unset")], ...list];
      const control = select(lists[key], preset?.items[key] ?? "", label);
      controls[key] = field(label, control, true);
    }
    search.addEventListener("input", () => {
      const query = search.value.trim().toLocaleLowerCase();
      for (const [key, control] of Object.entries(controls)) {
        const value = control.value;
        control.replaceChildren();
        for (const [id, label] of lists[key]) {
          if (id === "" || String(id) === value || label.toLocaleLowerCase().includes(query)) {
            control.add(new Option(label, id));
          }
        }
        control.value = value;
      }
    });
    field(t("notes"), notes);
    fields.append(item("p", t("catalogHint")));
    if (edit) {
      const copy = button(t("saveAs"), () => {
        if (form.reportValidity()) task(() => save("create"));
      });
      $("buttons").insertBefore(copy, $("buttons").lastElementChild);
      const links = (slot.loadouts || []).filter(p => p[group] === preset.name);
      const warning = links.length ? t("unlink").replace("{n}", String(links.length)) +
        " " + links.map(p => p.name).join(" · ") : "";
      destroy(preset.name, {type:"drop", group, unlink:links.length > 0}, warning);
    }
    modal.showModal();
    name.focus();
  }
  function presets(slot, group) {
    const block = item("div", undefined, "preset");
    const row = item("div", undefined, "row");
    const label = item("div", undefined, "preset-title");
    label.append(icon(group === "moves" ? "bolt" : "shirt"), item("span", t(group)));
    const actions = item("div", undefined, "actions");
    const add = button(t("newPreset") + " · " + t(group), () => presetForm(group, false), "square", "plus");
    actions.append(add);
    row.append(label, actions);
    block.append(row);
    const preset = model.selected(slot, group);
    if (!preset) {
      block.append(button(t("noPreset"), () => presetForm(group, false), "quiet"));
      return block;
    }
    actions.append(button(t("editPreset") + " · " + t(group), () => presetForm(group, true), "square", "edit"));
    const picker = select(slot[group].presets.map(p => [p.name,p.name]), preset.name, t(group));
    picker.addEventListener("change", () => task(() => commit({type:"select", group, name:picker.value})));
    block.append(picker);
    const labels = Object.entries(preset.items).map(([key, id]) => {
      const kind = model.fields[group][key];
      const value = catalog[kind].find(([itemId]) => itemId === id)?.[1];
      return value || t(kind) + " #" + id;
    });
    const details = item("p", labels.join(" · ") || t("unset"), "details");
    details.title = preset.notes;
    block.append(details);
    if (preset.notes) block.append(item("p", preset.notes, "details"));
    return block;
  }
  function loadoutForm(slot, existing) {
    const name = input(existing?.name || "");
    const picks = {};
    open(t(existing ? "editLoadout" : "newLoadout"), t("save"), () => commit({
      type:existing ? "editLoadout" : "addLoadout", previous:existing?.name,
      name:name.value, moves:picks.moves.value, looks:picks.looks.value,
    }));
    field(t("name"), name);
    for (const group of ["moves","looks"]) {
      picks[group] = field(t(group), select(slot[group].presets.map(p => [p.name,p.name]),
        existing?.[group] ?? slot[group].selected, t(group)), true);
    }
    fields.append(item("p", t("loadoutInfo")), item("p", t("scope")));
    if (existing) destroy(existing.name, {type:"dropLoadout", name:existing.name}, t("keepPresets"));
    modal.showModal();
    name.focus();
  }
  function loadoutOptions(slot) {
    const options = slot.loadouts.map(p => [p.name, p.name]);
    const value = model.activeLoadout(slot)?.name || "";
    if (!value) options.unshift(["", t("customPair")]);
    const control = select(options, value, t("loadouts"));
    if (!value) control.options[0].disabled = true;
    control.addEventListener("change", () => {
      if (modal.open) { control.value = value; return; }
      task(() => commit({type:"selectLoadout", name:control.value}));
    });
    return control;
  }
  function loadouts(slot) {
    const block = item("div", undefined, "preset loadouts");
    if (!slot.loadouts?.length) {
      block.append(button(t("newLoadout"), () => loadoutForm(slot), "quiet", "plus"));
      return block;
    }
    const row = item("div", undefined, "row");
    const label = item("div", undefined, "preset-title");
    label.append(icon("layers"), item("span", t("loadouts")));
    const actions = item("div", undefined, "actions");
    actions.append(button(t("newLoadout"), () => loadoutForm(slot), "square", "plus"));
    const active = model.activeLoadout(slot);
    if (active) actions.append(button(t("editLoadout"), () => loadoutForm(slot,active), "square", "edit"));
    row.append(label, actions);
    block.append(row, loadoutOptions(slot));
    return block;
  }
  function profiles() {
    const node = $("profiles");
    const state = stored.state;
    const slot = model.current(state);
    const more = model.freeSlots(state).length > 0;
    $("undo").disabled = !stored.canUndo;
    $("pin").hidden = !slot || !("documentPictureInPicture" in window);
    if (!slot && floating) floating.close();
    renderFloating();
    node.replaceChildren();
    if (!slot) {
      const empty = item("div", undefined, "empty");
      const mark = icon("slot");
      mark.classList.add("ghost");
      const add = button(t("addSlot"), () => profileForm(false), "", "plus");
      add.disabled = !token;
      empty.append(mark, item("h3", t("empty")), item("p", t("emptyText")), add);
      node.append(empty);
      return;
    }
    const tools = item("div", undefined, "slot-tools");
    const picker = select(state.slots.map(s => [s.number, "#" + s.number + "   " + s.name]), state.active, t("slot"));
    picker.addEventListener("change", () => task(() => commit({type:"switchSlot", number:Number(picker.value)})));
    tools.append(picker, button(t("editSlot"), () => profileForm(true), "square", "edit"));
    if (more) tools.append(button(t("addSlot"), () => profileForm(false), "square", "plus"));
    node.append(tools);
    if (slot.moves.selected && slot.looks.selected) node.append(loadouts(slot));
    node.append(presets(slot,"moves"), presets(slot,"looks"));
  }
  function renderFloating() {
    if (!floating || floating.closed) return;
    const doc = floating.document;
    const slot = model.current(stored.state);
    if (!slot) return;
    doc.documentElement.lang = language;
    doc.title = t("avatars");
    const body = doc.body;
    body.replaceChildren(item("h2", "JFCP  /  " + t("avatars")));
    const picker = (heading, options, value, action) => {
      const control = select(options, value, heading);
      control.addEventListener("change", () => {
        if (modal.open) { control.value = String(value); return; }
        task(() => commit(action(control.value)));
      });
      body.append(item("label", heading), control);
    };
    picker(t("slot"), stored.state.slots.map(s => [s.number, "#" + s.number + "  " + s.name]),
      slot.number, number => ({ type:"switchSlot", number:Number(number) }));
    if (slot.loadouts?.length) body.append(item("label",t("loadouts")), loadoutOptions(slot));
    for (const group of ["moves", "looks"]) {
      const preset = model.selected(slot, group);
      if (!preset) continue;
      picker(t(group), slot[group].presets.map(p => [p.name,p.name]), preset.name,
        name => ({ type:"select", group, name }));
      for (const [key, id] of Object.entries(preset.items)) {
        const kind = model.fields[group][key];
        const text = catalog[kind].find(([value]) => value === id)?.[1] || "";
        body.append(item("p", t(kind) + "  ·  " + text + " #" + id, "details"));
      }
      if (preset.notes) body.append(item("p", preset.notes, "details"));
    }
    const error = item("p");
    error.setAttribute("role", "alert");
    body.append(error, item("p", t("scope"), "scope"));
  }
  async function togglePanel() {
    if (floating) { floating.close(); return; }
    try {
      floating = await window.documentPictureInPicture.requestWindow({width:370,height:530});
      const sheet = item("link");
      sheet.href = new URL("app.css", location.href).href;
      sheet.rel = "stylesheet";
      floating.document.head.append(sheet);
      floating.document.body.className = "compact";
      $("pin").setAttribute("aria-pressed","true");
      $("pin").title = t("unpin");
      floating.addEventListener("pagehide", () => {
        floating = null;
        $("pin").setAttribute("aria-pressed","false");
        $("pin").title = t("pin");
      }, {once:true});
      renderFloating();
    } catch {
      if (floating) floating.close();
      notice(t("pinFailed"));
    }
  }
  function render() {
    root.lang = language;
    $("language").value = language;
    document.querySelectorAll("[data-t]").forEach(node => { node.textContent = t(node.dataset.t); });
    document.querySelectorAll("[data-hint]").forEach(node => {
      node.title = t(node.dataset.hint);
      node.setAttribute("aria-label", node.title);
    });
    routesUI();
    profiles();
    status();
  }
  async function initialize(lang) {
    if (!token) {
      language = lang || language;
      render();
      notice(t("preview"));
      return;
    }
    try {
      const data = await request("open", {language:lang});
      language = data.language;
      catalog = data.catalog;
      installed = data.installed;
      $("build").textContent = data.build;
      stored.revision = data.revision;
      stored.state = data.state;
      stored.canUndo = data.canUndo;
      baseLanguage = data.baseLanguage || null;
      updateSession(data.session);
      if (!lang && installed) index = routes.indexOf(installed);
      render();
      notice(session.error || "");
    } catch (error) {
      $("language").value = language;
      throw error;
    }
  }
  $("language").addEventListener("change", event => task(() => initialize(event.target.value)));
  $("launch").addEventListener("click", launch);
  $("remove").addEventListener("click", removePatch);
  $("recover").addEventListener("click", () => {
    open(t("recover"),t("recover"),async () => {
      updateSession(await request("restore",{language,confirmed:true}));
      notice("");
      modal.close();
      notify(t("session_finished"));
    },"busy");
    fields.append(item("p", t("recoverInfo")));
    modal.showModal();
  });
  function lookupDialog() {
    const categories = ["systemtext","lobbytext","voicetext","trial_voicetext"];
    const group = select(categories.map(key => [key,t(key)]), categories[0], t("lookupGroup"));
    const query = input("",96);
    query.type = "search";
    query.spellcheck = false;
    query.setAttribute("autocorrect","off");
    const summary = item("p", "", "lookup-status");
    summary.setAttribute("role","status");
    const results = item("div", undefined, "lookup-results");
    const clear = () => {
      results.replaceChildren();
      summary.textContent = "";
    };
    const languages = Array.from($("language").options).sort((a,b) =>
      Number(b.value === language) - Number(a.value === language));
    open(t("lookupTitle"), t("lookupSearch"), async () => {
      clear();
      if (!query.value.trim()) throw new Error(t("lookupEmpty"));
      const reply = await request("lookup",{language, group:group.value, query:query.value});
      $("error").hidden = true;
      summary.textContent = reply.count ? t("lookupCount").replace("{n}",reply.matches.length)
        .replace("{total}",reply.count) : t("lookupNone");
      for (const [i,match] of reply.matches.entries()) {
        const entry = item("details");
        const heading = item("summary");
        const preview = match.text[language] || Object.values(match.text).find(Boolean);
        heading.append(item("b",match.sheet + " #" + match.id),item("span",preview));
        entry.append(heading);
        for (const lang of languages) {
          const line = item("div");
          const text = item("span",match.text[lang.value] || t("lookupBlank"));
          if (!match.text[lang.value]) text.className = "missing";
          else text.lang = lang.value;
          line.append(item("b",lang.textContent),text);
          entry.append(line);
        }
        entry.open = i === 0;
        results.append(entry);
      }
      results.scrollTop = 0;
    }, "lookupBusy");
    field(t("lookupGroup"), group, true);
    field(t("lookupQuery"), query, true);
    fields.append(item("p",t("lookupInfo"),"details"), summary, results);
    group.addEventListener("change",clear);
    query.addEventListener("input",clear);
    modal.addEventListener("close", () => {
      query.value = "";
      clear();
    },{once:true});
    modal.showModal();
    query.focus();
  }
  $("lookup").addEventListener("click", lookupDialog);
  $("intro").addEventListener("click", () => task(async () => {
    const current = await request("intro", {language, action:"status"});
    const action = current.intro === "original" ? "short" : "restore";
    open(t("intro"), t(action === "short" ? "introShort" : "introRestore"), async () => {
      const result = await request("intro", {language, action, confirmed:true});
      modal.close();
      notify(t(result.intro === "short" ? "shortOn" : "shortOff"));
    }, "busy");
    if (action === "restore") fields.append(item("strong", t("introRestore")));
    fields.append(item("p", t("introAbout")));
    modal.showModal();
  }));
  $("backup").addEventListener("click", () => {
    open(t("backup"), t("backup"), async () => {
      const result = await request("backup", {language, confirmed:true});
      modal.close();
      notify(t("backupDone") + " · .local/save-backups/" + result.sha256.slice(0, 12) + "…");
    }, "busy");
    fields.append(item("p", t("backupInfo")));
    modal.showModal();
  });
  $("pin").addEventListener("click", togglePanel);
  $("undo").addEventListener("click", () => task(() => commit({type:"undo"})));
  $("cancel").addEventListener("click", () => modal.close());
  modal.addEventListener("cancel", event => { if (busy) event.preventDefault(); });
  form.addEventListener("submit", event => {
    event.preventDefault();
    submit();
  });
  $("quit").addEventListener("click", () => task(async () => {
    if (token) await request("close", {language});
    if (floating) floating.close();
    closed = true;
    clearTimeout(pollTimer);
    notice(t("closed"));
  }));
  function navigate(direction) {
    const columns = getComputedStyle($("routes")).gridTemplateColumns.split(" ").length;
    choose(model.navigate(index, direction, columns), true);
  }
  function launchController(key) {
    const controls = Array.from(modal.querySelectorAll(
      '#fields select:enabled, #fields input[type="checkbox"]:enabled, #buttons button:enabled'
    ));
    const active = document.activeElement;
    const current = controls.indexOf(active);
    if (key === 0) {
      if (current >= 0 && !active.matches("select")) active.click();
      return;
    }
    if (key < 12 || key > 15 || !controls.length) return;
    const step = key === 12 || key === 14 ? -1 : 1;
    if (current >= 0 && active.matches("select") && key >= 14) {
      active.selectedIndex = (active.selectedIndex + step + active.length) % active.length;
      active.dispatchEvent(new Event("change", {bubbles:true}));
      return;
    }
    controls[(current + step + controls.length) % controls.length].focus();
  }
  document.addEventListener("keydown", event => {
    if (busy || closed || modal.open || event.target.matches("input,select") || event.altKey || event.ctrlKey || event.metaKey) return;
    const directions = {ArrowLeft:"left",ArrowRight:"right",ArrowUp:"up",ArrowDown:"down"};
    if (directions[event.key]) {
      event.preventDefault();
      navigate(directions[event.key]);
    } else if (event.key === "Enter" && (event.target === document.body || $("routes").contains(event.target))) {
      event.preventDefault();
      if (!event.repeat) launch();
    }
  });
  let prior = new Set();
  function controller() {
    if (closed) return;
    if (!document.hasFocus()) {
      prior = null;
    } else if (navigator.getGamepads) {
      const pad = Array.from(navigator.getGamepads()).find(p => p?.mapping === "standard");
      const hints = t(pad ? "gamepad" : "keys");
      if ($("keyHelp").textContent !== hints) $("keyHelp").textContent = hints;
      const pressed = new Set();
      pad?.buttons.forEach((button, i) => { if (button.pressed) pressed.add(i); });
      if (pad?.axes[0] > .7) pressed.add(15);
      if (pad?.axes[0] < -.7) pressed.add(14);
      if (pad?.axes[1] > .7) pressed.add(13);
      if (pad?.axes[1] < -.7) pressed.add(12);
      const key = prior && Array.from(pressed).find(i => !prior.has(i));
      prior = pressed;
      if (!busy && key !== undefined) {
        if (modal.open) {
          if (key === 1) modal.close();
          else if (modal.dataset.launch) launchController(key);
          else if (key === 0 && document.activeElement === $("buttons").lastElementChild) form.requestSubmit();
        } else if (key === 0) launch();
        else if (key >= 12 && key <= 15) navigate(["up","down","left","right"][key-12]);
        else {
          const action = model.cycle(stored.state, key);
          if (action) task(() => commit(action));
        }
      }
    }
    requestAnimationFrame(controller);
  }
  if (location.hostname === "127.0.0.1") {
    if (location.hash) {
      sessionStorage.setItem("jfcp", location.hash.slice(1));
      history.replaceState(null, "", location.pathname);
    }
    token = sessionStorage.getItem("jfcp") || "";
  }
  render();
  task(() => initialize());
  requestAnimationFrame(controller);
})();
