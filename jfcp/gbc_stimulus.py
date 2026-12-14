"""Deterministic local-only GBC stimuli for a guard-only CPU. Never part of normal play."""

import struct
from dataclasses import replace
from pathlib import Path

from . import battle_lab, gbc, gbc_charge
from .avatar_catalog import RESIDENT
from .combat import EXPORTS, members, read_export, require, sha
from .guard_flow import BREAK, CONDITION, GUARD, NODE, OUTLET, OUTLET_CONDITION, PORT, TIME, Graph
from .i18n import tr
from .menu_data import replace_members

CASES = ("neutral", "pressure", "recovered")
VARIANTS = ("A", "B")
IDLE = "common_000_stand.flw"
RUSH = "common_039_atk_1.flw"
MAX = "common_046_atk_smash.flw"
ACTOR = 0x671DC36A
FIGHT_SHA = "0f8958128924864f6089061c268d413381fa40632a1b9f1209e61e53d4e2a1df"
BREAK_SIGNAL = 174
HOLD_SIGNAL = 175
# Hashes of the complete shared flow export after instrumentation. The
# ordinary offline candidate and its own manifest remain independent.
FLOW_HASHES = {
    ("A", "neutral"): "5613a91c2d41e22d814a5cf4636cb0ccd068de46438772a21ae1876b2d4df91c",
    ("A", "pressure"): "8ba37ed5091dc0bfbc49bc7e251c325994c8fa5019b3e011cdc3cc4ae1672c4d",
    ("A", "recovered"): "500526c7f5c8d02cf201e35a2b95552bf85657b32bdf29acd15ce280d7858e97",
    ("B", "neutral"): "f0d490c1315c0ef67411ceae1b9a1f126deb050e0d97ec2e9abf61fd17fd32e7",
    ("B", "pressure"): "9bfdeaed8368a9e68ce24dc78323988a0c8309217c1bf0af98b876d212c01b38",
    ("B", "recovered"): "7673864793e0f2b8c2d84ae2ded71d637a43ac3a6e7845f7bd7276a721066833",
}


def expected(variant: str, case: str) -> str:
    require(variant in VARIANTS and case in CASES, tr("menu_request"))
    return "held" if (variant, case) == ("B", "pressure") else "broken"


def arena(pak: Path) -> bytes:
    source = read_export(pak, RESIDENT)
    d = members(source)
    battle_lab.check_ai(read_export(pak, EXPORTS["common_prmdef"]), 3010)
    drill = replace(battle_lab.DRILLS["gbc-lab"], team=(0,))
    master, actors = battle_lab.configure(
        *(d[k].read(source) for k in (battle_lab.MASTER, battle_lab.SETTINGS, battle_lab.ROSTER)),
        drill,
    )
    master = bytearray(master)
    struct.pack_into("<i", master, 64 + battle_lab.TEST_ID * 128 + 20, 25)
    data = replace_members(source, {battle_lab.MASTER: bytes(master), battle_lab.SETTINGS: actors})
    require(sha(data) == FIGHT_SHA, tr("lab_layout"))
    return data


def redirect_unused(g: Graph, result: bytearray, node: int, expected: int, target: int) -> int:
    """Only reuse a node with no port pointing to it."""
    kind, uid, old = g.node(node)[:3]
    require(
        kind == 2 and old == expected and all(g.port(i)[0] != uid for i in range(g.counts[1])),
        tr("guard_routes"),
    )
    struct.pack_into("<I", result, 60 + node * NODE.size + 8, target)
    return uid


def start(g: Graph, case: str) -> bytes:
    """From idle, only the designated attacker starts the scripted sequence."""
    result = bytearray(g.raw)
    target = redirect_unused(g, result, 4, 129, 46 if case == "neutral" else 39)
    for port in (5, 51, 62):
        first, count = g.port(port)[4:6]
        one, two = g.condition(first), g.condition(first + 1)
        pos = one[-1]
        require(
            count == 2
            and one[:5] == (0x7D1BAE71, 128, 0, 0, 0)
            and two[:5] == (0xBC4A8950, 4, 16, 85, 0)
            and pos == two[-1]
            and g.payload <= pos <= len(g.raw) - 16
            and g.condition(first + 2)[-1] == pos + 16,
            tr("charge_layout"),
        )
        struct.pack_into("<II", result, g.ports + PORT.size * port, target, 0)
        for j, tag in enumerate((ACTOR, TIME)):
            CONDITION.pack_into(
                result, g.conditions + (first + j) * CONDITION.size, tag, 2, 8, 5, 0, pos + 8 * j
            )
        struct.pack_into("<4i", result, pos, 0, 0, 184, 0)
    return bytes(result)


def follow(g: Graph, delayed: bool) -> bytes:
    """Only a confirmed first block leads to MAX, immediately or after both recovery clips."""
    out = bytearray(g.raw)
    require(
        g.node(8)[0:3:2] == (2, 46)
        and g.node(27)[5] == 10
        and g.port(10)[4:6] == (10, 2)
        and g.port(13)[4:6] == (19, 1)
        and g.port(21)[0] == g.node(10)[1]
        and g.port(25)[4:6] == (37, 1)
        and g.condition(37)[0] == OUTLET_CONDITION,
        tr("charge_layout"),
    )
    release, recovery = g.node(8)[1], g.node(26)[1]
    struct.pack_into("<II", out, g.ports, g.node(27)[1], 0)
    pos = g.condition(10)[-1]
    require(g.payload <= pos <= g.condition(17)[-1] - 16 <= len(out) - 16, tr("charge_layout"))
    struct.pack_into(
        "<IIHH", out, g.ports + PORT.size * 10, recovery if delayed else release, 0, 0, 0
    )
    CONDITION.pack_into(out, g.conditions + 10 * CONDITION.size, OUTLET_CONDITION, 0, 0, 0, 0, pos)
    CONDITION.pack_into(
        out, g.conditions + 11 * CONDITION.size, gbc_charge.GUARDED, 4, 16, 85, 0, pos
    )
    struct.pack_into("<4i", out, pos, 0, 1, 1, 0)
    # Do not let an unconfirmed opener fall through to the delayed chain.
    struct.pack_into("<HH", out, g.ports + 11 * PORT.size + 12, 19, 1)
    struct.pack_into("<II", out, g.ports + 11 * PORT.size, OUTLET if delayed else recovery, 0)
    if delayed:
        struct.pack_into("<II", out, g.ports + 25 * PORT.size, release, 0)
        struct.pack_into("<HH", out, 60 + NODE.size * 10 + 16, 25, 1)
    return bytes(out)


def outcomes(guard: Graph, broken: Graph) -> dict[str, bytes]:
    """Emit two distinct post-decision actions. No decision conditions are changed."""
    guard.guard_routes()
    result = bytearray(guard.raw)
    signal = redirect_unused(guard, result, 15, 98, HOLD_SIGNAL)
    struct.pack_into("<I", result, guard.ports + 49 * PORT.size, signal)
    changed = bytearray(broken.raw)
    signal = redirect_unused(broken, changed, 2, 104, BREAK_SIGNAL)
    for i in (3, 16, 18, 20, 22):
        port = broken.port(i)
        require(
            port[0] == OUTLET and broken.condition(port[4])[0] == OUTLET_CONDITION, tr("guard_exit")
        )
        struct.pack_into("<I", changed, broken.ports + i * PORT.size, signal)
    return {GUARD: bytes(result), BREAK: bytes(changed)}


def instrument(source: bytes, case: str) -> bytes:
    require(case in CASES, tr("menu_request"))
    directory = members(source)

    def graph(name):
        return Graph(directory[name].read(source))

    smash = graph(MAX)
    require(smash.node(18)[1] == 862523872 and smash.port(0)[5] == 0, tr("charge_layout"))
    charge = bytearray(smash.raw)
    struct.pack_into("<II", charge, smash.ports, smash.node(18)[1], 0)
    changes = {IDLE: start(graph(IDLE), case), MAX: bytes(charge)}
    if case != "neutral":
        changes[RUSH] = follow(graph(RUSH), case == "recovered")
    changes.update(outcomes(graph(GUARD), graph(BREAK)))
    return replace_members(source, changes)


def combat(pak: Path, variant: str, case: str) -> dict[str, bytes]:
    require(variant in VARIANTS and case in CASES, tr("menu_request"))
    if variant == "B":
        entries, _ = gbc_charge.candidate(pak)
    else:
        entries = {gbc.ENTRY: read_export(pak, EXPORTS["common_action_flow"])}
    entries[gbc.ENTRY] = instrument(entries[gbc.ENTRY], case)
    require(sha(entries[gbc.ENTRY]) == FLOW_HASHES[variant, case], tr("binder_verify"))
    return entries
