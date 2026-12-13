"""Optional visual load test. This never contains the guard-break experiment."""

import struct

from .combat import EXPORTS, members, require, sha
from .guard_flow import Graph

STAND = "common_000_stand.flw"
CHECK_BINDER = "374f4e3ee0c0e45ca7789b5b5536d025193546adbb37ef87ad48bd15f51874ea"


def pose_check(raw: bytes) -> bytes:
    """Point three shared idle loop references at the existing guard pose."""
    graph = Graph(raw)
    output = bytearray(raw)
    for index in (0, 6, 7):
        require(index < graph.counts[3], "Missing idle action.")
        record = graph.payload - (graph.counts[3] - index) * 12
        tag, start, size = struct.unpack_from("<4sII", raw, record)
        require(
            tag == b"DNDF" and size == 168 and graph.payload <= start <= len(raw) - size,
            "Unexpected idle action layout.",
        )
        require(
            raw[start + 24 : start + 28] == b"MINA"
            and struct.unpack_from("<I", raw, start + 40)[0] == 100100,
            "Unknown idle animation reference.",
        )
        struct.pack_into("<I", output, start + 40, 100300)
    require(sum(a != b for a, b in zip(raw, output, strict=True)) == 3, "Idle test size mismatch.")
    return bytes(output)


def check_binder(source: bytes) -> tuple[bytes, dict]:
    require(sha(source) == EXPORTS["common_action_flow"].sha256, "Unexpected load-check source.")
    directory = members(source)
    stand = directory[STAND]
    changed = pose_check(stand.read(source))
    result = source[: stand.start] + changed + source[stand.start + stand.size :]
    require(
        sha(result) == CHECK_BINDER and members(result) == directory,
        "Unexpected load-check output.",
    )
    return result, {
        "member": STAND,
        "changed_bytes": 3,
        "other_members_unchanged": len(directory) - 1,
        "source_sha256": sha(source),
        "candidate_sha256": sha(result),
        "purpose": "Observe idle pose only. This package contains no GBC edit.",
    }
