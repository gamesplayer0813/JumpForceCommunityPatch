"use strict";
const JFMenu = (() => {
  const routes = ["offline", "online", "home", "missions", "story", "shop", "upgrade", "avatar", "viewer"];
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
    } else {
      check(slot && Object.hasOwn(fields, group));
      const collection = slot[group];
      const original = selected(slot, group);
      if (type === "select") {
        check(collection.presets.some(p => p.name === name));
        collection.selected = name;
      } else if (type === "drop") {
        check(original);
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
        if (type === "edit") Object.assign(original, preset);
        else collection.presets.push(preset);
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
    if (key !== 2 && key !== 3) return null;
    const group = key === 2 ? "moves" : "looks";
    const sets = slot[group].presets;
    if (sets.length < 2) return null;
    const next = sets[(sets.indexOf(selected(slot, group)) + 1) % sets.length];
    return {type: "select", group, name:next.name};
  }
  return {routes, fields, current, selected, freeSlots, change, navigate, cycle};
})();
if (typeof module !== "undefined") module.exports = JFMenu;
