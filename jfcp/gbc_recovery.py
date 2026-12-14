"""Read-only GBC-08 controls. A common motion ID does not establish equal recovery."""

import struct
from pathlib import Path

from .combat import EXPORTS, members, read_export, require
from .frame_data import contacts
from .gbc_actors import ACTORS
from .gbc_coverage import attack_rows
from .guard_flow import EXPERIMENT, OUTLET, STOCK, TIME, TRUE, Graph
from .i18n import tr
from .menu import entry


def ground_control(frames: bytes, owner: str, attacks: bytes, pairs: dict[int, int]) -> bool:
    """Select a narrow control with the same first HTCL span and local hitbox fields.

    This does not equate the two releases' pushback, hitstop, speed or total duration.
    """
    if pairs.get(200) != 201:
        return False
    table = {r[1]: r for r in attack_rows(attacks)}
    if not {180, 190, 200, 201} <= table.keys():
        return False
    for key in (180, 190):
        row = table[key]
        if row[25] != 2 or row[33] & 16 or row[4:21] != table[200][4:21]:
            return False
    directory = members(frames)
    names = [f"{owner}_{motion:07d}_SMS_HT.frmd" for motion in range(300300, 300304)]
    if not set(names) <= directory.keys():
        return False
    *controls, release = [list(contacts(directory[k].read(frames))) for k in names]
    if len(release) != 2 or [x[0] for x in release] != [200, 201]:
        return False
    _, start, end = release[0]
    return 0 <= start < end == release[1][1] < release[1][2] and controls == [
        [(k, start, end)] for k in (180, 180, 190)
    ]


def compare(graph: Graph) -> dict:
    """Compare direct outgoing transitions, without guessing what native code permits."""
    error = tr("guard_exit")
    nodes = [graph.node(i) for i in range(graph.counts[0])]
    by_id = {node[1]: node for node in nodes}
    require(len(nodes) == len(by_id), error)
    # The ordinary type-2 reaction goes through a special-case check first.
    # Port 69 is its unconditional default. Entry 5 goes straight to node 11.
    require(
        graph.port(2)[0] == nodes[16][1]
        and nodes[16][5:7] == (67, 3)
        and graph.port(69)[0] == nodes[7][1]
        and graph.port(69)[5] == 1
        and graph.condition(graph.port(69)[4])[:5] == (TRUE, 0, 0, 0, 0)
        and graph.port(5)[0] == nodes[11][1],
        error,
    )
    exits = graph.matching_exits()

    def describe(index):
        mode, _, _, _, _, start, count, action, size = nodes[index]
        require(mode == 0 and size == 1, error)
        motion = [part for part in graph.commands(action) if part[:4] == b"MINA"]
        require(len(motion) == 1 and len(motion[0]) == 120, error)
        destinations = []
        for port in range(start, start + count):
            uid = graph.port(port)[0]
            if uid == OUTLET:
                require(port in exits, error)
                destinations.append(None)
            else:
                require(uid in by_id and by_id[uid][0] in (2, 3), error)
                destinations.append(by_id[uid][2])
        return motion[0], {"node": index, "first_port": start, "direct_targets": destinations}

    medium, ordinary = describe(7)
    breaking, charged = describe(11)
    different = [i for i in range(16, 120, 4) if medium[i : i + 4] != breaking[i : i + 4]]
    require(
        struct.unpack_from("<I", medium, 16)[0] == 100500
        and different == [40, 72]
        and ordinary["first_port"] == 26
        and ordinary["direct_targets"] == [99, 104, 14, 14, 1, None]
        and charged["first_port"] == 47
        and charged["direct_targets"] == [123, 123, None],
        error,
    )
    for port in (28, 29):
        first, count = graph.port(port)[4:6]
        require(count == 3 and graph.predicate(first + 2) == (TIME, 2, (40, 0)), error)
    return {
        "motion": 100500,
        "different_animation_word_offsets": different,
        "ordinary": ordinary,
        "charged": charged,
        "ordinary_step_ports": [28, 29],
        "step_condition_arguments": [40, 0],
        "actual_response_time_known": False,
    }


def inspect(pak: Path, entries: dict[str, bytes]) -> dict:
    result = {}
    sources = {
        "common": EXPORTS["common_action_flow"],
        **{k: spec for k, (spec, _) in ACTORS.items()},
    }
    for owner, spec in sources.items():
        key = owner + "_002_guard_hit.flw"
        old, new = read_export(pak, spec), entries[entry(owner + "_action_flow")]
        before, after = (Graph(members(data)[key].read(data)) for data in (old, new))
        require(
            before.guard_routes() == STOCK and after.guard_routes() == EXPERIMENT,
            tr("guard_routes"),
        )
        control = compare(before)
        require(compare(after) == control, tr("guard_exit"))
        result[owner] = control
    return result
