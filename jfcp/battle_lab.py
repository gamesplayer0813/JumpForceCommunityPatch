"""Repeatable, player-controlled offline fights on the pinned Steam installation."""

import struct
from dataclasses import dataclass
from pathlib import Path

from . import menu, menu_lua
from .avatar_catalog import RESIDENT, rows
from .combat import EXPORTS, Export, members, read_export, require, sha
from .i18n import catalog, tr
from .menu_data import add_labels, replace_members
from .text_tables import PROFILES, RECORDS, REGISTRY

MASTER = "ResidentBattleMasterData.prm"
SETTINGS = "ResidentBattleCharacterSetting.prm"
ROSTER = "ResidentInitialPossessedCharacter.prm"
GROUPS = "ResidentBuffSetGroup.prm"
SETS = "ResidentBuffSet.prm"
UNITS = "ResidentBuffUnit.prm"
PRACTICE_GROUP = 700300
PRACTICE_UNIT = 700800
SCRIPT_SHA = "596d49b0c59d3ae41aed69902998fc290d271b8191549cc31bcd181b34f832a7"
TEST_ID = 2
# Setting 1000 is used in stock fights. Setting 1110 is for the same CPU
# character and occurs in none of the original six participant columns.
CPU_SETTING = 1110


@dataclass(frozen=True)
class Drill:
    team: tuple[int, ...]
    level: int
    ai: int
    prompt: str
    checksum: str


DRILLS = {
    "gbc-lab": Drill(
        (0, 40, 150),
        1,
        3010,
        "lab_guard",
        "ffcffda89ffc98609e56c5639b00ad6a993b44c69915fdb230c4f793cdc03fd0",
    ),
    "asta-lab": Drill(
        (420,),
        100,
        3000,
        "lab_idle",
        "523b8eb713daf0bc7474e93e6ca541344b9e3fe515fb72fc9b2967527c3e0886",
    ),
}


def check_ai(definitions: bytes, ai: int) -> None:
    """The player and character each have a separate training AI selector."""
    error = tr("lab_layout")
    directory = members(definitions)
    mode = {3010: "Guard", 3000: "Idle"}[ai]
    for name, prefix in (("AIPlayerAiId", "PLAYER"), ("AiCharacterAiId", "CHR")):
        table = directory[name + ".enumdef"].read(definitions)
        require(len(table) >= 48 and table[:6] == b"PRMELL", error)
        n, start, stride = struct.unpack_from("<3I", table, 12)
        stop = start + n * stride
        require(start == 48 and stride == 24 and stop <= len(table), error)
        matches = [pos for key, pos, _ in struct.iter_unpack("<3Q", table[start:stop]) if key == ai]
        label = f"{prefix}_AI_ID_Training_{mode}\0".encode("utf-16-le")
        require(
            len(matches) == 1 and matches[0] >= stop and table.startswith(label, matches[0]), error
        )


def configure(master: bytes, settings: bytes, roster: bytes, drill: Drill) -> tuple[bytes, bytes]:
    """Use only base characters. Keep the stock map, single round and skipped results."""
    error = tr("lab_layout")
    battles, actors = list(rows(master, 128)), list(rows(settings, 32))
    initial = {r[4] for r in rows(roster, 24) if r[1] == r[4]}
    require({*drill.team, 10} <= initial, error)
    require(
        len(battles) > TEST_ID
        and [r[1] for r in battles].count(TEST_ID) == 1
        and all(CPU_SETTING not in r[11:17] for r in battles),
        error,
    )
    test = battles[TEST_ID]
    require(
        test[:2] == (TEST_ID, TEST_ID)
        and test[4:9] == (1, 60, 1, 1, -1)
        and struct.pack("<ii", *test[9:11]) == bytes((4, 255, 255, 1, 255, 255, 0, 0))
        and test[11:19] == (430, -1, -1, 46060, -1, -1, -1, 700200)
        and test[19:25] == (-1,) * 6
        and test[25:] == (50, 15, 100, 100, 10, 2000, -1),
        error,
    )
    cpu = [i for i, r in enumerate(actors) if r[1] == CPU_SETTING]
    require(len(cpu) == 1 and actors[cpu[0]][4:] == (10, 100140, 2000, 10), error)
    battle = bytearray(master)
    opponent = bytearray(settings)
    base = 64 + TEST_ID * 128
    struct.pack_into("<i", battle, base + 20, 150)
    for slot, actor in enumerate(drill.team):
        battle[base + 36 + slot] = 4  # Use the character ID directly.
        struct.pack_into("<i", battle, base + 44 + slot * 4, actor)
    struct.pack_into("<i", battle, base + 56, CPU_SETTING)
    struct.pack_into("<i", battle, base + 72, -1)  # Remove the test enemy buff.
    struct.pack_into("<i", battle, base + 100, drill.level)
    struct.pack_into("<4i", battle, base + 108, 0, 0, 1, drill.ai)  # No EXP or gold.
    struct.pack_into("<i", opponent, 64 + cpu[0] * 32 + 24, drill.ai)
    return bytes(battle), bytes(opponent)


def practice_gauge(master: bytes, groups: bytes, sets: bytes, units: bytes) -> tuple[bytes, bytes]:
    """Request one AP fill for Asta against an idle opponent. Never change global gauges."""
    error = tr("lab_layout")
    battles = list(rows(master, 128))
    require(
        len(battles) > TEST_ID
        and battles[TEST_ID][1] == TEST_ID
        and battles[TEST_ID][11:15] == (420, -1, -1, CPU_SETTING)
        and battles[TEST_ID][17:25] == (-1,) * 8
        and all(PRACTICE_GROUP not in r[17:25] for r in battles),
        error,
    )
    # Reuse a single unreferenced group. Refuse to touch a unit used by another set.
    links = [r[4:] for r in rows(groups, 24) if PRACTICE_GROUP in r[4:]]
    require(links == [(PRACTICE_GROUP, PRACTICE_GROUP)], error)
    linked = [r for r in rows(sets, 40) if r[1] == PRACTICE_GROUP or PRACTICE_UNIT in r[4:]]
    require(
        len(linked) == 1
        and linked[0][1] == PRACTICE_GROUP
        and linked[0][4:] == (PRACTICE_UNIT, -1, -1, 1, -1, 0),
        error,
    )
    table = list(rows(units, 168))
    index = [i for i, row in enumerate(table) if row[1] == PRACTICE_UNIT]
    require(len(index) == 1 and table[index[0]][4:11] == (-1, 2, 0, -1, 13, 0, 20), error)
    # An existing passive (800008) uses target 45, gain 100 and expires on
    # activation (2). Keep the always-on trigger (0) so no damage is required.
    require(any(r[1] == 800008 and r[5:11] == (2, 2, 2, 45, 0, 100) for r in table), error)
    battle, unit = bytearray(master), bytearray(units)
    struct.pack_into("<i", battle, 64 + 128 * TEST_ID + 68, PRACTICE_GROUP)
    struct.pack_into("<4i", unit, 64 + 168 * index[0] + 28, 2, 45, 0, 100)
    return bytes(battle), bytes(unit)


def labels(code: str, drill: Drill, group: str) -> list[str]:
    strings = catalog(code)
    return [strings[drill.prompt].format(group), strings["lab_start"], strings["lab_leave"]]


def payloads(pak: Path, route: str, group: str) -> tuple[dict[str, bytes], dict]:
    drill = DRILLS[route]
    source = read_export(pak, RESIDENT)
    directory = members(source)
    require(b"/Game/Game/resident_param\0" in read_export(pak, REGISTRY), tr("lab_layout"))
    check_ai(read_export(pak, EXPORTS["common_prmdef"]), drill.ai)
    master, actors = configure(
        *(directory[name].read(source) for name in (MASTER, SETTINGS, ROSTER)), drill
    )
    changes = {MASTER: master, SETTINGS: actors}
    if route == "asta-lab":
        changes[MASTER], changes[UNITS] = practice_gauge(
            master, *(directory[key].read(source) for key in (GROUPS, SETS, UNITS))
        )
    resident = replace_members(source, changes)
    script, npc, _ = menu.inspect(pak)
    code = Path(__file__).with_name("battle_lab.lua").read_bytes().replace(b"\r\n", b"\n")
    wrapped = menu_lua.wrap_desk(script, npc, code)
    require(sha(resident) == drill.checksum and sha(wrapped) == SCRIPT_SHA, tr("lab_layout"))
    entries = {menu.entry(menu.SCRIPT): wrapped, menu.entry("resident_param"): resident}
    for language, (tag, _) in PROFILES.items():
        lobby = read_export(pak, Export(*RECORDS[tag]["lobbytext"]))
        text, _ = add_labels(lobby, tag, labels(language, drill, group))
        entries[menu.entry("lobbytext_" + tag)] = text
    return entries, {
        "group": group,
        "battle_id": TEST_ID,
        "team": list(drill.team),
        "opponent": 10,
        "training_ai": drill.ai,
        "map": 1,
        "area": 1,
        "level": drill.level,
        "round_seconds": 150,
        "reward_exp": 0,
        "reward_gold": 0,
        "one_shot_awakening_requested": route == "asta-lab",
        "scripted_inputs": False,
        "runtime_verified": False,
    }
