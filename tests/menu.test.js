"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const menu = require("../menu/model.js");
const { menuStrings, menuLanguages } = require("../menu/i18n.js");
const html = fs.readFileSync(path.resolve(__dirname, "../menu/index.html"), "utf8");
const app = fs.readFileSync(path.resolve(__dirname, "../menu/app.js"), "utf8");

test("DOM IDs are unique, including SVG symbols, and all UI elements exist", () => {
  const ids = Array.from(html.matchAll(/\bid="([^"]+)"/g), m => m[1]);
  assert.equal(new Set(ids).size, ids.length);
  for (const match of app.matchAll(/\$\("([^"]+)"\)/g)) assert.ok(ids.includes(match[1]), match[1]);
  for (const m of html.matchAll(/href="#([^"]+)"/g)) assert.ok(ids.includes(m[1]));
  assert.doesNotMatch(app, /innerHTML|document\.write|eval\(/);
});

test("all four UI languages cover the routes, inputs, dialogs and hints", () => {
  assert.deepEqual(menuLanguages, ["en", "zh-CN", "zh-TW", "ja"]);
  const keys = [
    ...Array.from(html.matchAll(/data-(?:t|hint)="([^"]+)"/g), m => m[1]),
    ...Array.from(app.matchAll(/\bt\("([^"]+)"\)/g), m => m[1]),
    ...Object.values(menu.fields).flatMap(fields => Object.values(fields)),
    "systemtext", "lobbytext", "voicetext", "trial_voicetext",
    ...menu.routes, ...menu.routes.map(r => r + "Text"),
  ];
  for (const key of keys) assert.ok(Object.hasOwn(menuStrings, key), key);
  for (const [key, text] of Object.entries(menuStrings)) {
    assert.equal(text.length, 4, key);
    assert.ok(text.every(x => x.trim() && !x.includes("�")), key);
  }
});

test("navigation reaches every pinned route and never offers ranked", () => {
  const checksums = require("../jfcp/menu_checksums.json");
  assert.deepEqual([...menu.routes].sort(), Object.keys(checksums).sort());
  assert.ok(!menu.routes.includes("ranked"));
  assert.equal(menu.navigate(0, "up"), 6);
  assert.equal(menu.navigate(8, "right"), 0);
  assert.equal(menu.navigate(8, "down", 2), 1);
  assert.equal(menu.navigate(0, "left"), 8);
});

test("offline drills isolate experiments even after both manual options were checked", () => {
  const options = {text:"ja", short:true, guard:true, tracking:true};
  for (const [mode, route, guard, tracking] of [
    ["guardRef","gbc-lab",false,false], ["guardTest","gbc-lab",true,false],
    ["astaRef","asta-lab",false,false], ["astaTest","asta-lab",false,true],
  ]) {
    assert.ok(menuStrings[mode] && menuStrings[menu.drills[mode].hint]);
    assert.deepEqual(menu.offlineRequest("offline", mode, options),
      {route, options:{text:"ja", short:true, guard, tracking}});
    assert.throws(() => menu.offlineRequest("online", mode, options));
    assert.throws(() => menu.offlineRequest("story", mode, options));
  }
  assert.throws(() => menu.offlineRequest("offline", "__proto__", options));
  assert.deepEqual(menu.offlineRequest("offline", "counter", options),
    {route:"offline", options:{text:"ja", short:true, guard:true, tracking:true}});
});

const empty = () => ({active: null, slots: []});
const profile = number => ({type:"addSlot", number, name:"Avatar "+number});
const preset = (name, group="moves") => ({
  type:"create", name, group, items:group === "moves" ? {move1:"0", ultimate:"3", j1:""} : {top:"8001"},
});

test("switch, edit, save as and remove preserve other slots and other groups", () => {
  let state = menu.change(empty(), profile(1));
  const old = state;
  state = menu.change(state, preset("Combo"));
  state = menu.change(state, preset("Practice","looks"));
  state = menu.change(state, preset("Alternate"));
  assert.deepEqual(menu.selected(menu.current(state),"moves").items, {move1:0,ultimate:3});
  assert.equal(menu.selected(menu.current(old),"moves"), undefined);
  state = menu.change(state, {type:"select",group:"moves",name:"Combo"});
  state = menu.change(state, profile(6));
  assert.equal(menu.selected(menu.current(state),"moves"), undefined);
  assert.equal(menu.selected(menu.current(state),"looks"), undefined);
  state = menu.change(state, preset("Combo"));
  state = menu.change(state, {type:"switchSlot",number:1});
  assert.equal(menu.selected(menu.current(state),"looks").name, "Practice");
  assert.equal(menu.selected(menu.current(state),"moves").name, "Combo");
  assert.throws(() => menu.change(state, preset("Combo")), /duplicate/);
  state = menu.change(state, {...preset("Edited"),type:"edit"});
  state = menu.change(state, {type:"drop",group:"moves"});
  assert.equal(menu.selected(menu.current(state),"moves").name, "Alternate");
  assert.equal(menu.selected(menu.current(state),"looks").name, "Practice");
  state = menu.change(state, {type:"dropSlot"});
  assert.equal(state.active, 6);
  assert.equal(menu.selected(menu.current(state),"moves").name, "Combo");
  assert.deepEqual(menu.change(state, {type:"dropSlot"}), empty());
});

test("slot collisions, invalid IDs, and names cannot alter data", () => {
  let state = menu.change(empty(), profile(1));
  for (const action of [
    profile(1), profile(7), profile(0), {...profile(2),name:" "},
    {type:"switchSlot",number:3}, {...preset("A"),items:{move1:"3.1"}},
    {...preset("B"),items:{move1:"-1"}}, {...preset("C"),items:{top:"1"}},
    {...preset("D"),group:"__proto__"}, {type:"select",group:"moves",name:"unknown"},
  ]) assert.throws(() => menu.change(state, action));
  for (let n = 2; n <= 6; n++) state = menu.change(state, profile(n));
  assert.deepEqual(menu.freeSlots(state), []);
});

test("controller shortcuts cycle profiles and each independent preset group", () => {
  assert.equal(menu.cycle(empty(), 4), null);
  let state = menu.change(empty(), profile(1));
  for (const key of [2,3,4,5]) assert.equal(menu.cycle(state, key), null);
  for (const action of [preset("A"), preset("B"), preset("Look 1","looks"), preset("Look 2","looks")]) {
    state = menu.change(state, action);
  }
  state = menu.change(state, menu.cycle(state, 2));
  assert.equal(menu.current(state).moves.selected, "A");
  assert.equal(menu.current(state).looks.selected, "Look 2");
  state = menu.change(state, menu.cycle(state, 3));
  assert.equal(menu.current(state).looks.selected, "Look 1");
  state = menu.change(state, profile(6));
  state = menu.change(state, menu.cycle(state, 5));
  assert.equal(state.active, 1);
  assert.equal(menu.current(state).moves.selected, "A");
  state = menu.change(state, menu.cycle(state, 4));
  assert.equal(state.active, 6);
  assert.equal(menu.cycle(state, 0), null);
});

function loadoutState() {
  return [
    profile(1), preset("A"), preset("B"), preset("Red","looks"), preset("Blue","looks"),
    {type:"addLoadout",name:"First",moves:"A",looks:"Red"},
    {type:"addLoadout",name:"Second",moves:"B",looks:"Blue"},
  ].reduce(menu.change,empty());
}

test("switching a loadout selects both groups in one action and remains local to its profile", () => {
  let state = loadoutState();
  const before = structuredClone(state);
  assert.equal(menu.activeLoadout(menu.current(state)).name,"Second");
  state = menu.change(state,menu.cycle(state,7));
  assert.equal(menu.current(state).moves.selected,"A");
  assert.equal(menu.current(state).looks.selected,"Red");
  state = menu.change(state,menu.cycle(state,2));
  assert.equal(menu.activeLoadout(menu.current(state)),undefined);
  assert.equal(menu.cycle(state,7).name,"First");
  assert.equal(menu.cycle(state,6).name,"Second");
  state = menu.change(state,menu.cycle(state,6));
  assert.deepEqual(state,before);
  state = menu.change(state,profile(6));
  assert.equal(menu.cycle(state,7),null);
  assert.throws(() => menu.change(state,{type:"selectLoadout",name:"First"}));
  state = menu.change(state,{type:"switchSlot",number:1});
  assert.deepEqual(menu.current(state),menu.current(before));
});

test("loadout references follow renames, reject duplicates and require confirmed unlink", () => {
  let state = loadoutState();
  const update = {type:"editLoadout",previous:"First",name:"Renamed",moves:"B",looks:"Red"};
  assert.throws(() => menu.change(state,{...update,looks:"Blue"}),/duplicatePair/);
  assert.throws(() => menu.change(state,{...update,name:"Second"}),/duplicate/);
  assert.throws(() => menu.change(state,{...update,moves:"Missing"}),/invalid/);
  const old = state;
  state = menu.change(state,update);
  state = menu.change(state,{...preset("New"),type:"edit"});
  assert.deepEqual(menu.current(state).loadouts.map(p => p.moves),["New","New"]);
  assert.equal(menu.activeLoadout(menu.current(state)).name,"Renamed");
  assert.deepEqual(old,loadoutState());
  assert.throws(() => menu.change(state,{type:"drop",group:"moves"}),/invalid/);
  const drop = menu.change(state,{type:"drop",group:"moves",unlink:true});
  assert.equal(menu.current(drop).loadouts,undefined);
  assert.deepEqual(menu.current(drop).looks,menu.current(state).looks);
  state = menu.change(state,{type:"dropLoadout",name:"Renamed"});
  assert.equal(menu.current(state).moves.selected,"New");
  assert.equal(menu.current(state).looks.selected,"Red");
  assert.equal(menu.current(state).looks.presets.length,2);
  state = menu.change(state,menu.cycle(state,7));
  assert.equal(menu.activeLoadout(menu.current(state)).name,"Second");
  assert.equal(menu.cycle(state,7),null);
});
