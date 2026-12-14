"""Read-only census of guard reaction and guard-stun selector pairs on Steam."""

import json
import re
import struct
from collections import Counter
from pathlib import Path

from .combat import Export, members, read_export, require
from .i18n import tr

PROFILES = json.loads(Path(__file__).with_name("attack_profiles.json").read_text("utf-8"))
ATTACK = struct.Struct("<52i")
BREAK_REACTION = 5


def attack_rows(data: bytes):
    require(len(data) >= 64 and data[:6] == b"PRMILL", tr("attack_schema"))
    count, start, stride = struct.unpack_from("<III", data, 12)
    end = start + count * stride
    require(start == 64 and stride == ATTACK.size and end <= len(data), tr("attack_schema"))
    yield from ATTACK.iter_unpack(data[start:end])


def check_schema(data: bytes) -> None:
    require(len(data) >= 56, tr("attack_schema"))
    count, start, stride = struct.unpack_from("<III", data, 12)
    require((count, start, stride) == (62, 56, 80), tr("attack_schema"))
    keys = {
        "guardType": 100,
        "guardKnockBack": 116,
        "guardEnemyStun": 120,
        "guardPlayerStun": 124,
        "guardStunType": 176,
    }
    for index in range(count):
        pos = start + stride * index
        require(pos + stride <= len(data), tr("attack_schema"))
        name, _, _, offset, _ = struct.unpack_from("<QQIHH", data, pos)
        for key in list(keys):
            field = (key + "\0").encode("utf-16-le")
            if data[name : name + len(field)] == field:
                require(offset == keys.pop(key), tr("attack_schema"))
    require(not keys, tr("attack_schema"))


def summarize(tables: dict[str, bytes]) -> dict:
    """An attack row is not a move, a match, or proof of guard lock at impact."""
    counts = Counter()
    exceptions = []
    for owner, data in tables.items():
        for row in attack_rows(data):
            reaction, selector = row[25], row[44]
            require(reaction in range(6) and selector in (-1, 0), tr("attack_schema"))
            counts[reaction, selector] += 1
            if (reaction == BREAK_REACTION) != (selector == 0):
                exceptions.append(
                    {
                        "table": owner,
                        "row_id": row[1],
                        "guard_type": reaction,
                        "guard_stun_type": selector,
                    }
                )
    return {
        "tables": len(tables),
        "rows": sum(counts.values()),
        "break_with_selector": counts[BREAK_REACTION, 0],
        "break_without_selector": counts[BREAK_REACTION, -1],
        "other_with_selector": sum(
            v for (k, s), v in counts.items() if k != BREAK_REACTION and s == 0
        ),
        "other_without_selector": sum(
            v for (k, s), v in counts.items() if k != BREAK_REACTION and s == -1
        ),
        "exceptions": exceptions,
    }


def survey(pak: Path, schema: bytes, common: bytes) -> dict:
    check_schema(schema)
    require(len(PROFILES) == 73, tr("attack_schema"))
    tables = {}
    for owner, record in PROFILES.items():
        require(re.fullmatch(r"chr\d{4}", owner) is not None, tr("attack_schema"))
        data = read_export(pak, Export(*record))
        directory = members(data)
        key = owner + "_attack.prm"
        require(key in directory, tr("attack_schema"))
        tables[owner] = directory[key].read(data)
    actors = summarize(tables)
    shared = summarize({"common": common})
    require(
        (
            actors["rows"],
            actors["break_with_selector"],
            actors["break_without_selector"],
            actors["other_with_selector"],
        )
        == (5944, 1444, 5, 10)
        and (
            shared["rows"],
            shared["break_with_selector"],
            shared["break_without_selector"],
            shared["other_with_selector"],
        )
        == (1445, 1, 47, 0),
        tr("attack_schema"),
    )
    return {"character_tables": actors, "shared_table": shared}
