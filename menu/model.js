"use strict";
const JFMenu = (() => {
  const routes = ["offline", "online", "home", "missions", "story", "shop", "upgrade", "avatar", "viewer"];
  const drills = {
    guardRef: {route: "gbc-lab", guard: false, tracking: false, hint: "guardLabInfo"},
    guardTest: {route: "gbc-lab", guard: true, tracking: false, hint: "guardLabInfo"},
    astaRef: {route: "asta-lab", guard: false, tracking: false, hint: "astaLabInfo"},
    astaTest: {route: "asta-lab", guard: false, tracking: true, hint: "astaLabInfo"},
  };
  function offlineRequest(route, mode, options) {
    if (mode === "counter") return {route, options};
    check(route === "offline" && Object.hasOwn(drills, mode));
    const drill = drills[mode];
    // Ignore any earlier manual toggles when running a fixed A/B test.
    return {route: drill.route, options: {...options, guard: drill.guard, tracking: drill.tracking}};
  }
  const fields = {
    moves: {
      move1: "move", modifier1: "modifier", move2: "move", modifier2: "modifier",
      move3: "move", modifier3: "modifier", ultimate: "ultimate", j1: "jskill",
      j2: "jskill", j3: "jskill",
    },
    looks: {
      hair: "hair", top: "top", bottom: "bottom", hands: "hands", feet: "feet",
      inner: "inner", accessory1: "accessory", accessory2: "accessory",
      feature1: "feature", feature2: "feature",
    },
  };
  function current(state) {
    return state.slots.find(s => s.number === state.active);
  }
  function selected(slot, group) {
    return slot[group].presets.find(p => p.name === slot[group].selected);
  }
  function activeLoadout(slot) {
    return slot.loadouts?.find(p => p.moves === slot.moves.selected && p.looks === slot.looks.selected);
  }
  function loadoutChange(slot, action, name) {
    check(slot && name);
    const list = slot.loadouts ??= [];
    const existing = list.find(p => p.name === (action.type === "editLoadout" ? action.previous : name));
    if (action.type === "dropLoadout") {
      check(existing);
      list.splice(list.indexOf(existing), 1);
      if (!list.length) delete slot.loadouts;
      return;
    }
    let target = existing;
    if (action.type !== "selectLoadout") {
      const edit = action.type === "editLoadout";
      check(!edit || existing);
      const {moves, looks} = action;
      check(slot.moves.presets.some(p => p.name === moves) && slot.looks.presets.some(p => p.name === looks));
      const others = list.filter(p => !edit || p !== existing);
      if (others.some(p => p.name === name)) throw new Error("duplicate");
      if (others.some(p => p.moves === moves && p.looks === looks)) throw new Error("duplicatePair");
      target = {name, moves, looks};
      if (edit) list[list.indexOf(existing)] = target;
      else list.push(target);
    }
    check(target);
    slot.moves.selected = target.moves;
    slot.looks.selected = target.looks;
  }
  function freeSlots(state) {
    return [1, 2, 3, 4, 5, 6].filter(n => !state.slots.some(s => s.number === n));
  }
  function check(ok) {
    if (!ok) throw new Error("invalid");
  }
  function change(state, action) {
    const next = structuredClone(state);
    const slot = current(next);
    const { type, group, number } = action;
    const name = action.name?.trim();
    if (type === "addSlot") {
      check(name && freeSlots(next).includes(number));
      const collection = () => ({ selected: null, presets: [] });
      next.slots.push({ number, name, moves: collection(), looks: collection() });
      next.slots.sort((a, b) => a.number - b.number);
      next.active = number;
    } else if (type === "switchSlot") {
      check(next.slots.some(s => s.number === number));
      next.active = number;
    } else if (type === "renameSlot") {
      check(slot && name);
      slot.name = name;
    } else if (type === "dropSlot") {
      check(slot);
      next.slots = next.slots.filter(s => s.number !== slot.number);
      next.active = next.slots[0]?.number ?? null;
    } else if (["addLoadout","selectLoadout","editLoadout","dropLoadout"].includes(type)) {
      loadoutChange(slot, action, name);
    } else {
      check(slot && Object.hasOwn(fields, group));
      const collection = slot[group];
      const original = selected(slot, group);
      if (type === "select") {
        check(collection.presets.some(p => p.name === name));
        collection.selected = name;
      } else if (type === "drop") {
        check(original);
        const linked = slot.loadouts?.filter(p => p[group] === original.name) || [];
        if (linked.length) {
          check(action.unlink === true);
          slot.loadouts = slot.loadouts.filter(p => p[group] !== original.name);
          if (!slot.loadouts.length) delete slot.loadouts;
        }
        collection.presets = collection.presets.filter(p => p !== original);
        collection.selected = collection.presets[0]?.name ?? null;
      } else {
        check(name && (type === "create" || (type === "edit" && original)));
        if (collection.presets.some(p => p.name === name && (type !== "edit" || p !== original))) {
          throw new Error("duplicate");
        }
        const preset = {name, items: {}, notes: action.notes?.trim() || ""};
        for (const [key, value] of Object.entries(action.items)) {
          check(Object.hasOwn(fields[group], key));
          if (value === "") continue;
          check(Number.isSafeInteger(Number(value)) && Number(value) >= 0 && String(Number(value)) === String(value));
          preset.items[key] = Number(value);
        }
        if (type === "edit") {
          for (const loadout of slot.loadouts || []) {
            if (loadout[group] === original.name) loadout[group] = name;
          }
          Object.assign(original, preset);
        } else collection.presets.push(preset);
        collection.selected = name;
      }
    }
    return next;
  }
  function navigate(index, direction, width = 3) {
    const delta = { left: -1, right: 1, up: -width, down: width };
    return (index + delta[direction] + routes.length) % routes.length;
  }
  function cycle(state, key) {
    const slot = current(state);
    if (!slot) return null;
    if ((key === 4 || key === 5) && state.slots.length > 1) {
      const count = state.slots.length;
      const number = state.slots[(state.slots.indexOf(slot) + (key === 4 ? -1 : 1) + count) % count].number;
      return {type: "switchSlot", number};
    }
    if ((key === 6 || key === 7) && slot.loadouts?.length) {
      const list = slot.loadouts;
      const currentIndex = list.indexOf(activeLoadout(slot));
      if (list.length === 1 && currentIndex === 0) return null;
      const start = currentIndex < 0 && key === 6 ? 0 : currentIndex;
      const next = list[(start + (key === 6 ? -1 : 1) + list.length) % list.length];
      return {type:"selectLoadout", name:next.name};
    }
    if (key !== 2 && key !== 3) return null;
    const group = key === 2 ? "moves" : "looks";
    const sets = slot[group].presets;
    if (sets.length < 2) return null;
    const next = sets[(sets.indexOf(selected(slot, group)) + 1) % sets.length];
    return {type: "select", group, name:next.name};
  }
  return {routes, drills, offlineRequest, fields, current, selected, activeLoadout, freeSlots, change, navigate, cycle};
})();
if (typeof module !== "undefined") module.exports = JFMenu;
