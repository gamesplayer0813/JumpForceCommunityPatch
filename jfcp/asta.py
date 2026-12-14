"""Locate Black Meteorite and build an isolated, one-bit offline homing experiment."""

import re
import struct
from dataclasses import dataclass
from pathlib import Path

from .avatar_catalog import AWAKENING, RESIDENT, rows as param_rows, skill_group
from .combat import EXPORTS, Export, members, read_export, require, sha, steam_source
from .files import save_json
from .frame_data import FRAMES, contacts
from .game import CONTENT, REFERENCE_BUILD
from .guard_flow import TIME, Graph
from .i18n import tr
from .menu_data import messages
from .text_tables import PROFILES, RECORDS

FOURTH = re.compile(r"common_(\d+)_atk_special_(\d{4})_4\.flw")
ASTA = 341
CONTROL = 345
RUSH, LOOP = 5202000, 5203000
BRANCH = 0x7DC24A04  # Repeated in the rush family. Its actual runtime meaning is unknown.
ACTIONS = struct.Struct("<4sII")
PARAMS = "common_action_flow_param.prm"
ENTRY = (CONTENT / "Game/common_action.uexp").as_posix()
SKILL = 42003
NAME_ID = 158
HOMING = "isPassedTargetHomingCat"
CANDIDATE_BINDER = "c69ee718007dd2515dca46a953a91e16c28060b6089b5e9ee9a9c4a1e49a9353"
NAME_HASHES = {
    "CN": "064f5f8d66ac289265dec70ca0b03bb8134c3199adb63b5734a1c52f8ae404fe",
    "EN": "56fe1885e092f6a1f0214a137e33f7f33b7f89d2bef5cd95640d25bccc5efae4",
    "JA": "f007ec9156e7afbf8fae9d378693ee4fce27cc3274f2d5bf253b2240fbb916a4",
    "TW": "09da254a3d8cc6dc75b7045b7b7df592dcce9d90f8ba4dbfe30b2f9a937fd063",
}


def commands(graph: Graph, index: int):
    """Decode the offset directory inside one action. Never scan arbitrary byte matches."""
    count = graph.counts[3]
    require(0 <= index < count, tr("asta_layout"))
    location = graph.payload - (count - index) * ACTIONS.size
    tag, start, size = ACTIONS.unpack_from(graph.raw, location)
    require(
        tag == b"DNDF" and size >= 16 and graph.payload <= start <= len(graph.raw) - size,
        tr("asta_layout"),
    )
    data = graph.raw[start : start + size]
    n = struct.unpack_from("<I", data)[0]
    base = 16 + n * 4
    require(base <= size, tr("asta_layout"))
    offsets = [base + offset for offset in struct.unpack_from(f"<{n}I", data, 16)]
    offsets.append(size)
    require(offsets[0] == base, tr("asta_layout"))
    for first, last in zip(offsets, offsets[1:]):
        require(first + 20 <= last <= size, tr("asta_layout"))
        yield data[first:last]


@dataclass(frozen=True)
class Stage:
    node: int
    animation: int
    turns: tuple[bytes, ...]
    ports: tuple[int, ...]
    destinations: tuple[int | None, ...]
    branch_ports: tuple[int, ...]
    timing_arguments: tuple[tuple[int, int], ...]

    def summary(self):
        return {
            "node": self.node,
            "animation": self.animation,
            "turn_count": len(self.turns),
            "outgoing_ports": self.ports,
            "destination_nodes": self.destinations,
            "branch_ports": self.branch_ports,
            "timing_arguments": self.timing_arguments,
        }


def stages(graph: Graph) -> list[Stage]:
    rows = []
    nodes = {graph.node(i)[1]: i for i in range(graph.counts[0])}
    require(len(nodes) == graph.counts[0], tr("asta_layout"))
    for index in range(graph.counts[0]):
        _, _, _, _, _, first, count, start, size = graph.node(index)
        require(
            first + count <= graph.counts[1] and start + size <= graph.counts[3], tr("asta_layout")
        )
        ports = tuple(range(first, first + count))
        for action in range(start, start + size):
            parts = list(commands(graph, action))
            animations = [
                struct.unpack_from("<I", part, 16)[0] for part in parts if part[:4] == b"MINA"
            ]
            turns = tuple(part for part in parts if part[:4] == b"NRUT")
            for animation in animations:
                if animation not in (RUSH, LOOP):
                    continue
                branches, clocks = [], []
                for port in ports:
                    offset, total = graph.port(port)[4:6]
                    require(offset + total <= graph.counts[2], tr("condition_ranges"))
                    for i in range(offset, offset + total):
                        tag, flags, _, _, _, _ = graph.condition(i)
                        if tag == BRANCH and port not in branches:
                            branches.append(port)
                        if tag == TIME and flags == 2:
                            clocks.append(graph.predicate(i)[2])
                destinations = tuple(nodes.get(graph.port(p)[0]) for p in ports)
                rows.append(
                    Stage(
                        index, animation, turns, ports, destinations, tuple(branches), tuple(clocks)
                    )
                )
    return rows


def compare(flows: dict[int, list[Stage]]) -> dict:
    paired = {
        key: rows
        for key, rows in flows.items()
        if {RUSH, LOOP} <= {stage.animation for stage in rows}
    }
    require(ASTA in paired and CONTROL in paired, tr("asta_layout"))
    turns = {stage.animation: stage.turns for stage in paired[ASTA]}
    require(
        len(paired[ASTA]) == 2 and len(turns[RUSH]) == 1 and turns[RUSH] == turns[LOOP],
        tr("asta_layout"),
    )
    matches = []
    for key, rows in paired.items():
        if all(
            any(row.animation == code and row.turns == turns[code] for row in rows)
            for code in (RUSH, LOOP)
        ):
            matches.append(key)
    return {
        "fourth_slot_flows": len(flows),
        "both_stage_ids": len(paired),
        "same_turn_in_both_stages": sorted(matches),
        "branch_opcode": hex(BRANCH),
        "branch_in_approach": sum(
            any(s.animation == RUSH and s.branch_ports for s in rows) for rows in paired.values()
        ),
        "branch_in_loop": sum(
            any(s.animation == LOOP and s.branch_ports for s in rows) for rows in paired.values()
        ),
        "comparison": {
            str(key): [row.summary() for row in sorted(paired[key], key=lambda s: s.animation)]
            for key in (ASTA, CONTROL)
        },
    }


def inspect_shared(data: bytes) -> dict:
    require(sha(data) == EXPORTS["common_action_flow"].sha256, tr("source_graph"))
    flows = {}
    for name, member in members(data).items():
        match = FOURTH.fullmatch(name)
        if not match:
            continue
        key = member.identifier
        require(key == int(match[1]) and key not in flows, tr("asta_layout"))
        if key in (ASTA, CONTROL):
            require(match[2] == {ASTA: "0420", CONTROL: "0430"}[key], tr("asta_layout"))
        flows[key] = stages(Graph(member.read(data)))
    return compare(flows)


def lobby_evidence(data: bytes) -> dict:
    directory = members(data)
    required = {"LobbyCharacter_Asta.stx": 20420, "LobbyCharacter_Dai.stx": 20430}
    require(
        all(
            name in directory and directory[name].identifier == key
            for name, key in required.items()
        ),
        tr("asta_layout"),
    )
    numeric = [
        member.identifier == int(match[1]) + 20000
        for name, member in directory.items()
        if (match := re.fullmatch(r"LobbyCharacter_(\d{4})\.stx", name))
    ]
    require(numeric and all(numeric), tr("asta_layout"))
    return {
        "asta_lobby_id": 20420,
        "control_lobby_id": 20430,
        "numeric_labels_checked": len(numeric),
    }


def homing_bit(definition: bytes) -> int:
    """Resolve the one-bit field from the installed bitfield declaration."""
    require(
        len(definition) >= 56 + 36 * 80
        and definition.startswith(b"PRMDLL")
        and struct.unpack_from("<III", definition, 12) == (36, 56, 80),
        tr("asta_layout"),
    )
    cursor = 0
    matches = []
    key = (HOMING + "\0").encode("utf-16-le")
    for i in range(36):
        pos = 56 + 80 * i
        name = struct.unpack_from("<Q", definition, pos)[0]
        offset, kind = struct.unpack_from("<HH", definition, pos + 20)
        if offset != 28:
            continue
        width = definition[pos + 26]
        require(kind == 7 and width > 0, tr("asta_layout"))
        if definition[name : name + len(key)] == key:
            require(width == 1, tr("asta_layout"))
            matches.append(cursor)
        cursor += width
    require(cursor == 32 and matches == [15], tr("asta_layout"))
    return 1 << matches[0]


def verify_skill(pak: Path) -> None:
    """Cross-check the owner, awakening bit, flow ID and name in every installed table."""
    resident = read_export(pak, RESIDENT)
    directory = members(resident)

    def skill(table, stride):
        data = directory[table].read(resident)
        found = [r for r in param_rows(data, stride) if r[1] == SKILL]
        require(len(found) == 1, tr("asta_layout"))
        return found[0]

    action = skill("ResidentSkillList.prm", 64)
    item = skill("ResidentItemListSkill.prm", 272)
    require(
        action[8] == 420
        and action[9] & AWAKENING
        and skill_group(action[9]) == "ultimate"
        and action[13] == ASTA
        and item[8:10] == (-9756088, NAME_ID),
        tr("asta_layout"),
    )
    for tag, expected in NAME_HASHES.items():
        data = read_export(pak, Export(*RECORDS[tag]["systemtext"]))
        names = members(data)["P-TechniqueName.stx"].read(data)
        value = messages(names, tag).get(NAME_ID, "")
        require(sha(value.encode("utf-8")) == expected, tr("asta_layout"))


def change_switch(table: bytes, mask: int, peers: list[int]) -> tuple[bytes, dict]:
    """Only change pass-target homing for the row tied to both flow 341 and skill 42003."""
    data = list(param_rows(table, 88))
    index = {r[1]: i for i, r in enumerate(data)}
    require(
        len(data) == len(index)
        and mask == 1 << 15
        and {ASTA, CONTROL} <= set(peers) <= index.keys(),
        tr("asta_layout"),
    )
    row = data[index[ASTA]]
    control = data[index[CONTROL]]
    enabled = sorted(n for n in peers if data[index[n]][7] & mask)
    require(
        row[17] == SKILL
        and control[17] == 43003
        and enabled == [ASTA]
        and (row[7] ^ control[7]) == mask,
        tr("asta_layout"),
    )
    position = 64 + 88 * index[ASTA] + 28
    output = bytearray(table)
    struct.pack_into("<I", output, position, row[7] & ~mask)
    return bytes(output), {
        "flow": ASTA,
        "skill": SKILL,
        "owner_id": 420,
        "name_id": NAME_ID,
        "field": HOMING,
        "mask": mask,
        "enabled_before_among_turn_matches": enabled,
        "before": row[7],
        "after": row[7] & ~mask,
        "table_byte": position + 1,
    }


def patch_params(source: bytes, definition: bytes, peers: list[int]) -> tuple[bytes, dict]:
    require(sha(source) == EXPORTS["common_action"].sha256, tr("source_modified"))
    entry = members(source)[PARAMS]
    table, info = change_switch(entry.read(source), homing_bit(definition), peers)
    output = source[: entry.start] + table + source[entry.start + entry.size :]
    offset = entry.start + info["table_byte"]
    require(
        sha(output) == CANDIDATE_BINDER
        and members(output) == members(source)
        and output[:offset] == source[:offset]
        and output[offset + 1 :] == source[offset + 1 :]
        and output[offset] ^ source[offset] == 0x80,
        tr("asta_layout"),
    )
    return output, {**info, "export_byte": offset, "changed_bits": 1, "sha256": sha(output)}


def timing(pak: Path) -> dict:
    """Contact times in the asset, not display-frame measurements during a match."""
    result = {}
    for actor in ("chr0420", "chr0430"):
        data = read_export(pak, Export(*FRAMES[actor]))
        directory = members(data)
        stages = {}
        for phase, name in (
            ("approach", "_5202000_SP_RUSH_HT.frmd"),
            ("loop", "_5203000_SP_RUSH_HT_LP.frmd"),
        ):
            require(actor + name in directory, tr("asta_layout"))
            raw = directory[actor + name].read(data)
            events = list(contacts(raw))
            stages[phase] = {
                "duration_seconds": struct.unpack_from("<f", raw, 20)[0],
                "contacts_seconds": events,
            }
        result[actor] = stages
    return result


def candidate(pak: Path) -> tuple[bytes, dict]:
    shared = inspect_shared(read_export(pak, EXPORTS["common_action_flow"]))
    verify_skill(pak)
    schema = read_export(pak, EXPORTS["common_prmdef"])
    definition = members(schema)["BattleCharacterActionFlowParam.prmdef"].read(schema)
    result, switch = patch_params(
        read_export(pak, EXPORTS["common_action"]), definition, shared["same_turn_in_both_stages"]
    )
    labels = {
        code: lobby_evidence(read_export(pak, Export(*RECORDS[tag]["lobbytext"])))
        for code, (tag, _) in PROFILES.items()
    }
    return result, {
        "steam_build": REFERENCE_BUILD,
        "static_only": True,
        "in_game_move_verified": False,  # The static inspector cannot attest to this PC's play.
        "tracking_improvement_verified": False,
        "listed_for_avatars": True,
        "frame_data": timing(pak),
        "candidate_actor": "chr0420",
        "skill_link_verified": True,
        "homing_experiment": switch,
        "lobby_evidence": labels,
        **shared,
    }


def inspect(pak: Path) -> dict:
    return candidate(pak)[1]


def execute(local: Path, game: Path):
    result = inspect(steam_source(game, full_hash=False))
    path = local / "reports" / "asta-inspect.json"
    save_json(path, result)
    print(
        tr(
            "asta_summary",
            result["fourth_slot_flows"],
            result["both_stage_ids"],
            len(result["same_turn_in_both_stages"]),
        )
    )
    print(tr("survey_report", path))
