"""Read attack contact intervals from verified local frame timelines."""

import json
import math
import struct
from pathlib import Path

from .combat import require
from .i18n import tr

FRAMES = json.loads(Path(__file__).with_name("charge_profiles.json").read_text("utf-8"))


def contacts(data: bytes):
    """Yield attack IDs and time spans. The FRMD data is read only."""
    error = tr("charge_layout")
    require(len(data) >= 28 and data[:8] == b"FRMDLB\x01\0", error)

    def pointers(base, count, header):
        start = base + header
        limit = start + count * 4
        require(limit <= len(data), error)
        for (rel,) in struct.iter_unpack("<I", data[start:limit]):
            address = base + rel
            require(limit <= address <= len(data) - 8, error)
            yield address

    for block in pointers(0, struct.unpack_from("<I", data, 24)[0], 28):
        tag, size = struct.unpack_from("<4sI", data, block)
        if tag != b"HTCL":
            continue
        for offset in pointers(block, size, 8):
            require(offset + 28 <= len(data), error)
            code, start, end, key = struct.unpack_from("<4sffi", data, offset)
            require(code == b"LNCH" and math.isfinite(start) and math.isfinite(end), error)
            yield key, start, end
