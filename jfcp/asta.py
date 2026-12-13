"""Read-only comparison of the candidate Black Meteorite rush and nearby controls."""

import re
import struct
from dataclasses import dataclass
from pathlib import Path

from .combat import EXPORTS, Export, members, read_export, require, sha, steam_source
from .files import save_json
from .game import REFERENCE_BUILD
from .guard_flow import TIME, Graph
from .i18n import tr
from .text_tables import PROFILES, RECORDS

FOURTH = re.compile(r"common_(\d+)_atk_special_(\d{4})_4\.flw")
ASTA = 341
CONTROL = 345
RUSH, LOOP = 5202000, 5203000
BRANCH = 0x7DC24A04  # Repeated in the rush family. Its actual runtime meaning is unknown.
ACTIONS = struct.Struct("<4sII")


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


def inspect(pak: Path) -> dict:
    shared = inspect_shared(read_export(pak, EXPORTS["common_action_flow"]))
    labels = {
        code: lobby_evidence(read_export(pak, Export(*RECORDS[tag]["lobbytext"])))
        for code, (tag, _) in PROFILES.items()
    }
    return {
        "steam_build": REFERENCE_BUILD,
        "static_only": True,
        "in_game_move_verified": False,
        "candidate_actor": "chr0420",
        "lobby_evidence": labels,
        **shared,
    }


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
