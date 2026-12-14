"""Read-only survey of character flow references on a single verified Steam build."""

import hashlib
import json
import os
import struct
from pathlib import Path

from .combat import (
    SOURCE_BYTES,
    SOURCE_SHA256,
    Export,
    Record,
    _plain_record,
    members,
    read_export,
    require,
    sha,
)
from .game import REFERENCE_BUILD
from .gbc_coverage import PROFILES
from .guard_flow import ORIGINAL_FLOW, PRIOR, Graph, rewrite_flow
from .i18n import tr

# Only labels found in the first decompressed block were available when this
# index was prepared. Do not treat an absent profile as proof of inheritance.
INDEX = json.loads(Path(__file__).with_name("actor_flows.json").read_text("utf-8"))

# Independently pinned when the complete archive survey found two local variants.
PRIVATE_GUARD = "92f5447b39583c00c60979350a3ac04a2bbcaaab3f9b9cc5d4db1158bed22b91"
ACTORS = {
    "chr1960": (
        Export(
            1781076345,
            34521,
            191610,
            "2765fa285cbf1fb1a82fddaaed7a43cac18b79ba68b10d6d9aa73feaa0d4031c",
        ),
        "6314646eaa68a042129d580e9940f888e1d36f8e974bd5987a16b73543118c7a",
    ),
    "chr1970": (
        Export(
            1783167353,
            34288,
            188602,
            "16db6929ed1358ad5eaa62bf7a5a3a2a2f80eab053828eb4c5757572060a5208",
        ),
        "7a03dee23e7cb759765bfb66a1668694ddd2c9d4357e14b7528eca824ff03942",
    ),
}


def candidate(pak: Path, owner: str) -> bytes:
    """Only rewrite the two same-layout guard reactions. Leave all other flows intact."""
    require(owner in ACTORS, tr("actor_index"))
    spec, expected = ACTORS[owner]
    source = read_export(pak, spec)
    directory = members(source)
    guard = directory[owner + "_002_guard_hit.flw"]
    raw = guard.read(source)
    require(guard.identifier == 2 and sha(raw) == PRIVATE_GUARD, tr("actor_index"))
    edited, report = rewrite_flow(raw)
    result = source[: guard.start] + edited + source[guard.start + guard.size :]
    require(
        report["changed_bytes"] == 26 and members(result) == directory and sha(result) == expected,
        tr("binder_verify"),
    )
    return result


def records():
    owners = set()
    end = 0
    require(len(INDEX) == 104, tr("actor_index"))
    for owner, offset, compressed, size in INDEX:
        require(
            owner in PROFILES
            and all(type(v) is int for v in (offset, compressed, size))
            and 0 < compressed <= 65536
            and 0 < size <= 262144
            and end <= offset,
            tr("actor_index"),
        )
        end = offset + 57 + 16 * ((size + 65535) // 65536) + compressed
        require(end <= SOURCE_BYTES, tr("actor_index"))
        owners.add(owner)
        yield owner, Record(offset, compressed, size)
    require(len(owners) == 63, tr("actor_index"))


def references(graph: Graph) -> tuple[int, list[dict]]:
    """Show numeric targets. The resolved action namespace is still unknown."""
    targets = set()
    first, count = struct.unpack_from("<HH", graph.raw, 48)
    require(first + count <= graph.counts[1], tr("port_index"))
    outgoing = set(range(first, first + count))
    for i in range(graph.counts[0]):
        mode, uid, target, _, _, start, size, _, _ = graph.node(i)
        if mode in (2, 3) and target == 123:
            targets.add(uid)
        require(start + size <= graph.counts[1], tr("port_index"))
        outgoing.update(range(start, start + size))
    if not targets:
        return 0, []
    hits = []
    # Input sockets point back at their source. Only entry and outgoing
    # ports can supply a forward transition into a target-123 node.
    for index in sorted(outgoing):
        port = graph.port(index)
        if port[0] not in targets:
            continue
        start, count = port[4:6]
        require(start + count <= graph.counts[2], tr("condition_ranges"))
        inverse = False
        for i in range(start, start + count):
            opcode, flags, size, kind, reserved, position = graph.condition(i)
            if (opcode, flags, size, kind, reserved) == (PRIOR[0], PRIOR[1], 4, 1, 0):
                require(graph.payload <= position <= len(graph.raw) - 4, tr("condition_payload"))
                inverse |= struct.unpack_from("<i", graph.raw, position) == PRIOR[2]
        hits.append({"port": index, "prior_guard_exclusion": inverse})
    return len(targets), hits


def summarize(items) -> dict:
    owners = set()
    guard_hits = set()
    findings = []
    unknown = []
    binders = total = parsed = 0
    for owner, offset, data in items:
        directory = members(data)
        binders += 1
        owners.add(owner)
        require(any(k.startswith(owner + "_") for k in directory), tr("actor_index"))
        for name, member in directory.items():
            identity = {"owner": owner, "offset": offset, "id": member.identifier}
            total += 1
            if not name.startswith(owner + "_") or not name.endswith(".flw"):
                unknown.append(identity)
                continue
            guard_hit = name == f"{owner}_002_guard_hit.flw"
            if guard_hit:
                guard_hits.add(owner)
            raw = member.read(data)
            try:
                nodes, ports = references(Graph(raw))
            except ValueError:
                unknown.append(identity)
                continue
            parsed += 1
            if nodes or guard_hit or name == f"{owner}_123_guard_break.flw":
                findings.append(
                    {
                        **identity,
                        "guard_hit_name": guard_hit,
                        "guard_break_name": name == f"{owner}_123_guard_break.flw",
                        "same_as_shared_guard_hit": sha(raw) == ORIGINAL_FLOW,
                        "target_123_nodes": nodes,
                        "target_123_ports": ports,
                    }
                )
    return {
        "steam_build": REFERENCE_BUILD,
        "static_only": True,
        "records": binders,
        "actor_ids": len(owners),
        "attack_ids_without_indexed_flow": sorted(PROFILES.keys() - owners),
        "members": total,
        "parsed": parsed,
        "unclassified": unknown,
        "named_guard_hit_owners": sorted(guard_hits),
        "findings": findings,
    }


def inspect(pak: Path) -> dict:
    """Pin the full archive before following any of the 104 read-only positions."""
    indexed = list(records())
    with pak.open("rb") as stream:
        before = os.fstat(stream.fileno())
        require(before.st_size == SOURCE_BYTES, tr("source_modified"))
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(digest == SOURCE_SHA256, tr("source_modified"))
        result = summarize(
            (owner, entry.offset, _plain_record(stream, entry)) for owner, entry in indexed
        )
        after = os.fstat(stream.fileno())
        require(
            (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns),
            tr("source_modified"),
        )
        require(
            {"chr1960", "chr1970"} <= set(result["named_guard_hit_owners"]),
            tr("actor_index"),
        )
        return result
