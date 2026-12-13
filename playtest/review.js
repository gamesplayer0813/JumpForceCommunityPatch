"use strict";

function makeReview({ getRow, onRecord, t }) {
  const $ = id => document.getElementById(id);
  const inputs = {};
  const clips = [];
  const getFps = () => $("fps").valueAsNumber;
  let caseId = null;

  function el(tag, label, parent) {
    const node = document.createElement(tag);
    if (label) node.dataset.i = label;
    parent.append(node);
    return node;
  }
  function translated(node, key) {
    node.setAttribute("data-aria", key);
    node.setAttribute("aria-label", t(key));
  }
  function revoke(clip) {
    if (clip.url) {
      clip.video.pause();
      clip.video.removeAttribute("src");
      clip.video.load();
      URL.revokeObjectURL(clip.url);
      clip.url = "";
    }
    clip.error = false;
    clip.file.value = "";
  }
  function sample() {
    return {
      fps:getFps(), matched:$("matched").checked,
      ...Object.fromEntries(Timing.markers.map(k => [k,inputs[k].valueAsNumber])),
      ...(caseId === "GBC-07" ?
        Object.fromEntries(Timing.overlap.map(k => [k,$(k).valueAsNumber])) : {}),
    };
  }
  function format(result) {
    const delta = (result.delta > 0 ? "+" : "") + result.delta;
    const target = result.expected === "unclear" ? "unclear" : result.expected === "first" ? "locked" : "break";
    return t("gapFrames").replace("{n}", delta) + "  ·  " + t(result.reason || target);
  }
  function draw({ recovery, impact }) {
    const unit = 490 / Math.max(recovery, impact, 1);
    $("lockBand").setAttribute("width", recovery * unit);
    $("freeTick").setAttribute("x1", 12 + recovery * unit);
    $("freeTick").setAttribute("x2", 12 + recovery * unit);
    $("hitPoint").setAttribute("cx", 12 + impact * unit);
    $("freeNumber").textContent = t("firstFree") + " +" + recovery;
    $("hitNumber").textContent = t("contact") + " +" + impact;
    $("timeline").removeAttribute("hidden");
  }
  function refresh() {
    $("recordFrames").disabled = true;
    $("recordFrames").textContent = t("recordFrames");
    $("frameResult").classList.remove("exception");
    $("timeline").setAttribute("hidden", "");
    if (Object.values(inputs).some(x => !x.value)) {
      $("frameResult").textContent = t("needFrames");
      return;
    }
    try {
      const data = sample();
      if (caseId === "GBC-07" && Timing.overlap.some(k => !$(k).value)) {
        $("frameResult").textContent = t("overlapHint");
        return;
      }
      if (clips.some(clip => clip.url && !clip.error && Number.isFinite(clip.video.duration) &&
          clip.names.some(key => data[key] >= Math.ceil(clip.video.duration * data.fps)))) {
        $("frameResult").textContent = t("outsideVideo");
        return;
      }
      const result = Timing.evaluate(caseId, data);
      draw(result);
      $("frameResult").textContent = format(result);
      if (result.reason) {
        $("frameResult").classList.add("exception");
        $("recordFrames").textContent = t("saveUnclear");
      }
      $("recordFrames").disabled = !$("actual").value;
    } catch {
      $("frameResult").textContent = t("invalidTiming");
    }
  }
  function changed() {
    $("matched").checked = false;
    $("actual").value = "";
    $("frameStatus").textContent = "";
    refresh();
  }
  function clearOverlap() {
    for (const key of Timing.overlap) $(key).value = "";
  }
  function makeClip(label, names) {
    const host = el("section", "", $("clips"));
    el("h3", label, host);
    const file = el("input", "", host);
    file.type = "file";
    file.accept = "video/mp4,video/webm,video/ogg,.m4v,.mov,.mkv";
    translated(file, label);
    const video = el("video", "", host);
    video.controls = true;
    video.muted = true;
    video.playsInline = true;
    video.preload = "metadata";
    video.hidden = true;
    translated(video, label);
    const nav = el("div", "", host);
    nav.className = "frame-nav";
    const previous = el("button", "", nav);
    const counter = el("span", "", nav);
    const next = el("button", "", nav);
    previous.textContent = "−1";
    next.textContent = "+1";
    translated(previous, "previousFrame");
    translated(next, "nextFrame");
    const marks = [];
    const clip = {video, file, url:"", error:false, names};
    clips.push(clip);

    function ready() {
      return !!clip.url && !clip.error && !video.seeking && video.readyState >= 1 &&
        Number.isFinite(video.duration) && video.duration > 0 && $("fps").validity.valid;
    }
    function readFrame() {
      return Math.min(Timing.point(video.currentTime, getFps()), Math.ceil(video.duration * getFps()) - 1);
    }
    function update() {
      const ok = ready();
      video.hidden = !clip.url || clip.error;
      nav.hidden = !clip.url;
      counter.textContent = ok ? "#" + readFrame() : clip.error ? t("videoFailed") : "…";
      previous.disabled = !ok || readFrame() <= 0;
      next.disabled = !ok || readFrame() >= Math.ceil(video.duration * getFps()) - 1;
      for (const button of marks) button.disabled = !ok;
    }
    clip.update = update;
    function step(delta) {
      if (!ready()) return;
      video.pause();
      video.currentTime = Timing.seek(readFrame() + delta, getFps(), video.duration);
      update();
    }
    previous.onclick = () => step(-1);
    next.onclick = () => step(1);
    for (const name of names) {
      const row = el("div", "", host);
      row.className = "marker";
      const field = el("label", "", row);
      el("span", name, field);
      const input = el("input", "", field);
      input.type = "number";
      input.min = "0";
      input.max = "100000000";
      input.step = "1";
      input.placeholder = "—";
      inputs[name] = input;
      input.addEventListener("input", () => {
        if (name === "controlBlock" || name === "trialBlock") clearOverlap();
        changed();
      });
      const mark = el("button", "markFrame", row);
      marks.push(mark);
      mark.onclick = () => {
        if (!ready()) return;
        video.pause();
        input.value = readFrame();
        if (name === "controlBlock" || name === "trialBlock") clearOverlap();
        changed();
      };
    }
    file.onchange = () => {
      const selected = file.files?.[0];
      if (!selected) return;
      if (clip.url) URL.revokeObjectURL(clip.url);
      clip.url = URL.createObjectURL(selected);
      clip.error = false;
      video.src = clip.url;
      for (const key of names) inputs[key].value = "";
      clearOverlap();
      changed();
      update();
    };
    for (const event of ["loadedmetadata","durationchange"]) {
      video.addEventListener(event, () => { update(); refresh(); });
    }
    for (const event of ["seeked","seeking","timeupdate","pause"]) {
      video.addEventListener(event, update);
    }
    video.addEventListener("error", () => {
      if (clip.url && video.error) { clip.error = true; update(); refresh(); }
    });
    update();
  }
  makeClip("controlClip", ["controlBlock","firstFree"]);
  makeClip("trialClip", ["trialBlock","contact"]);
  for (const key of Timing.overlap) $(key).oninput = changed;
  $("actual").onchange = refresh;
  $("matched").onchange = refresh;
  $("frameSide").onchange = clearMeasurement;
  $("fps").oninput = () => {
    clearOverlap();
    for (const clip of clips) {
      if (clip.url) for (const key of clip.names) inputs[key].value = "";
      clip.update();
    }
    changed();
  };
  $("recordFrames").onclick = () => {
    if ($("recordFrames").disabled) return;
    const side = $("frameSide").value;
    const row = getRow();
    const data = sample();
    const actual = Timing.record(row, side, $("actual").value, data);
    const result = Timing.evaluate(caseId, data, actual);
    onRecord();
    $("frameStatus").textContent = t(side) + " · #" + row[side].length + " · " +
      t(result.scored === "first" ? "held" : result.scored === "second" ? "broken" : "unclear") +
      (result.verdict === "unclear" ? "" : " · " + t(result.verdict));
    $("actual").value = "";
    $("matched").checked = false;
    refresh();
  };
  function clearMeasurement() {
    for (const clip of clips) { revoke(clip); clip.update(); }
    for (const input of Object.values(inputs)) input.value = "";
    clearOverlap();
    changed();
  }
  function reset() {
    clearMeasurement();
    $("frameSide").value = "reference";
    $("review").open = false;
    caseId = null;
  }
  $("review").addEventListener("toggle", () => {
    if (!$("review").open) for (const clip of clips) if (clip.url) clip.video.pause();
  });
  window.addEventListener("pagehide", () => {
    for (const clip of clips) revoke(clip);
  });
  return {
    reset,
    selected(test) {
      if (caseId !== test.id) reset();
      caseId = test.id;
      $("review").hidden = !Log.isGuard(test) || caseId === "GBC-06";
      $("overlap").hidden = caseId !== "GBC-07";
      for (const clip of clips) clip.update();
      refresh();
    },
    clearStatus() { $("frameStatus").textContent = ""; },
  };
}
