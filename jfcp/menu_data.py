"""Build a fixed-length local override, preserving all existing STXT messages."""

import struct

from .combat import members, require
from .i18n import tr
from .text_tables import stxt_rows

SHEET = "Main_Subtext.stx"
SHEET_ID = 30010
FIRST_ID = 80


def replace_members(data: bytes, changes: dict[str, bytes]) -> bytes:
    """Keep names, identifiers, links, timestamps, export length and trailer intact."""
    directory = members(data)
    require(bool(changes) and changes.keys() <= directory.keys(), tr("menu_layout"))
    origin = next(iter(directory.values())).start
    result = bytearray(data[:origin])
    for index, (name, entry) in enumerate(directory.items()):
        payload = changes[name] if name in changes else entry.read(data)
        require(bool(payload), tr("menu_layout"))
        row = 68 + 56 * index
        struct.pack_into("<QQ", result, row + 8, len(payload), len(payload))
        struct.pack_into("<Q", result, row + 48, len(result) - origin)
        result += payload
    result += data[-4:]
    require(len(result) == len(data), tr("menu_room"))
    updated = members(result)
    for name, entry in directory.items():
        after = updated[name]
        require(
            entry.identifier == after.identifier
            and after.read(result) == changes.get(name, entry.read(data)),
            tr("menu_layout"),
        )
    return bytes(result)


def messages(data: bytes, tag: str) -> dict[int, str]:
    """Decode strictly and stop at an aligned terminator, including shared tails."""
    keys = stxt_rows(data, tag)
    result = {}
    for key, start in struct.iter_unpack("<II", data[32 : 32 + 8 * len(keys)]):
        end = data.find(b"\0\0", start)
        while end >= 0 and end & 1:
            end = data.find(b"\0\0", end + 1)
        require(end >= start and not end % 2, tr("menu_layout"))
        result[key] = data[start:end].decode("utf-16-le")
    return result


def encode_sheet(header: bytes, rows: dict[int, str]) -> bytes:
    """Reuse a longer string's terminating substring via another aligned offset."""
    # Reverse sort makes every suffix immediately follow its first longer match.
    pool = bytearray()
    offsets = {}
    base = 32 + 8 * len(rows)
    previous = None
    for text in sorted(set(rows.values()), key=lambda s: s[::-1], reverse=True):
        raw = text.encode("utf-16-le") + b"\0\0"
        if previous is not None and previous.endswith(text):
            position = offsets[previous] + len(previous.encode("utf-16-le")) + 2 - len(raw)
        else:
            position = base + len(pool)
            pool += raw
        offsets[text] = position
        previous = text
    table = bytearray(header[:32])
    struct.pack_into("<I", table, 20, len(rows))
    for key, text in rows.items():
        table += struct.pack("<II", key, offsets[text])
    return bytes(table + pool)


def add_labels(data: bytes, tag: str, labels: list[str]) -> tuple[bytes, dict]:
    """Append new IDs, reclaiming only enough duplicate storage to fit the header."""
    entries = members(data)
    require(SHEET in entries and entries[SHEET].identifier == SHEET_ID, tr("menu_layout"))
    require(labels and all(label and "\0" not in label for label in labels), tr("menu_labels"))
    old = entries[SHEET].read(data)
    rows = messages(old, tag)
    require(max(rows, default=-1) < FIRST_ID, tr("menu_labels"))
    rows.update(enumerate(labels, FIRST_ID))
    expanded = encode_sheet(old, rows)
    needed = len(expanded) - len(old)
    require(needed > 0, tr("menu_labels"))
    candidates = []
    total = len(rows) - len(labels)
    for name, entry in entries.items():
        if name == SHEET:
            continue
        original = entry.read(data)
        source = messages(original, tag)
        total += len(source)
        packed = encode_sheet(original, source)
        gain = len(original) - len(packed)
        if gain > 0:
            candidates.append((gain, name, packed))

    changes = {}
    remaining = needed
    for gain, name, packed in sorted(candidates, reverse=True):
        changes[name] = packed
        remaining -= gain
        if remaining <= 0:
            break
    require(remaining <= 0, tr("menu_room"))
    changes[SHEET] = expanded + bytes(-remaining)
    result = replace_members(data, changes)
    after = members(result)
    for name in changes:
        expected = rows if name == SHEET else messages(entries[name].read(data), tag)
        require(messages(after[name].read(result), tag) == expected, tr("menu_readback"))
    return result, {
        "preserved": total,
        "added": len(labels),
        "shared_tail_sheets": len(changes) - 1,
        "bytes_needed": needed,
        "bytes_available": sum(item[0] for item in candidates),
    }
