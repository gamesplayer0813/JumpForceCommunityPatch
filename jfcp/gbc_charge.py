"""Test-only first-contact handling for the Steam build's two-stage MAX smashes.

The normal opener is a guard hit. The following contact is the actual break.
Checking only the latter confuses the move's own opener with existing pressure.
Keep both original timelines, and take the stock recovery branch on a block.
"""

import math
import re
import struct
from pathlib import Path

from . import gbc, gbc_actors, gbc_coverage, gbc_recovery
from .avatar_catalog import RESIDENT, rows
from .combat import Export, members, read_export, require, sha
from .frame_data import FRAMES, contacts
from .guard_flow import CANDIDATE_BINDER, CONDITION, OUTLET_CONDITION, TRUE, Graph
from .i18n import tr
from .menu import entry
from .menu_data import replace_members
from .text_tables import REGISTRY

SPECIAL = Export(
    1695644025, 5123, 27877, "853087e1c6e7d76db02a58907b1cd4ad3382905c95fcba823a50592b07c2e7d1"
)
GROUND = "_046_atk_smash.flw"
AIR = "_096_atk_jump_smash.flw"
GUARDED = 0x7DC24A04
HIT = 0xD555680E
# Only the MAX releases and their alternate motions. Just releases, partial
# charges, chase moves and other attacks may have different properties.
MAX = re.compile(r"030(?:03[01]3_SMS_HT|55[01]3_SMS_AIR_HT)\.frmd")
# These are attack IDs within a specific actor, never global row numbers.
STANDARD = {200: 201, 450: 451}
SPECIAL_PAIRS = {
    "chr0250": {200: 205, 201: 206, 202: 207, 450: 455, 451: 456, 452: 457},
    "chr0350": {200: 201, 450: 201},
    "chr0400": {200: 201, 1400057: 451},
    "chr1030": {**STANDARD, 202: 203},
    "chr1150": {200: 202, 201: 203, 450: 451},
}
# All 73 attack tables have a frame binder. Two lack these motions altogether.
# Other binders include MAX motions with no direct opener/finisher contact pair.
NO_MAX = {"chr2120", "chr2350"}
NO_PAIR = {"chr0480", "chr1180", "chr2400"} | NO_MAX
UNPAIRED_ALTERNATES = {
    ("chr0080", 300313),
    ("chr0080", 305513),
    ("chr0150", 300313),
    ("chr0160", 300313),
}
MANIFEST_SHA256 = "9e7e0da4659203fa3ff81b43e4648b48311e3089034ac6a72f0d2382746c3323"


def tick(seconds: float) -> int:
    """The release assets use a 60 Hz time base. These are not simulation frames."""
    value = seconds * 60
    require(math.isfinite(value) and abs(value - round(value)) < 0.001, tr("charge_layout"))
    return round(value)


def inspect_timing(data: bytes, owner: str, *, windows: list | None = None) -> tuple[dict, int]:
    """Require adjacent segments and reject references outside the reviewed motions."""
    error = tr("charge_layout")
    expected = {} if owner in NO_PAIR else SPECIAL_PAIRS.get(owner, STANDARD)
    seen = {}
    motions = set()
    for name, member in members(data).items():
        require(name.startswith(owner + "_") and name.endswith(".frmd"), error)
        timeline = member.read(data)
        spans = list(contacts(timeline))
        ids = {key for key, _, _ in spans}
        suffix = name[len(owner) + 1 :]
        if not MAX.fullmatch(suffix):
            require(not ids.intersection(expected), error)
            continue
        animation = int(suffix[:7])
        motions.add(animation)
        duration = struct.unpack_from("<f", timeline, 20)[0]
        require(math.isfinite(duration) and duration > 0, error)
        require(all(0 <= start < end <= duration for _, start, end in spans), error)
        intervals = []
        for first, last in expected.items():
            if first not in ids:
                continue
            require(last in ids, error)
            opening = [(s, e) for key, s, e in spans if key == first]
            follow = [(s, e) for key, s, e in spans if key == last]
            times = opening + follow
            require(all(a[1] == b[0] for a, b in zip(times, times[1:])), error)
            start, split, end = tick(opening[0][0]), tick(follow[0][0]), tick(follow[-1][1])
            require(0 <= start < split < end <= tick(duration), error)
            intervals.append({"opener": first, "follow": last, "ticks": [start, split, end]})
            seen[first] = last
        # One valid variant must not conceal an unreviewed gap on another variant.
        gap = owner in NO_PAIR or (owner, animation) in UNPAIRED_ALTERNATES
        require(bool(intervals) != gap, error)
        require(ids.intersection(expected.values()) == {p["follow"] for p in intervals}, error)
        if windows is not None:
            windows.append(
                {
                    "owner": owner,
                    "motion": animation,
                    "kind": "air" if "_AIR_" in suffix else "ground",
                    "duration_ticks": tick(duration),
                    "pairs": intervals,
                    "other_contact_ids": sorted(ids - expected.keys() - set(expected.values())),
                }
            )
    require(
        seen == expected and (not motions if owner in NO_MAX else {300303, 305503} <= motions),
        error,
    )
    return seen, len(motions)


def release_coverage(pak: Path, windows: list[dict], actors: dict) -> dict:
    """Keep asset observations, attack-table changes and roster IDs separate."""
    resident = read_export(pak, RESIDENT)
    directory = members(resident)
    initial = directory["ResidentInitialPossessedCharacter.prm"].read(resident)
    base_ids = {f"chr{r[4]:04d}" for r in rows(initial, 24) if r[1] == r[4]}
    paired = [w for w in windows if w["pairs"]]
    gaps = [w for w in windows if not w["pairs"]]
    ground = sum(w["kind"] == "ground" for w in paired)
    require(
        len(base_ids) == 43
        and base_ids <= actors.keys()
        and (ground, len(paired) - ground, len(gaps)) == (73, 72, 10)
        and {(w["owner"], w["motion"]) for w in gaps if w["owner"] in actors}
        == UNPAIRED_ALTERNATES,
        tr("charge_layout"),
    )
    return {
        "static_only": True,
        "time_base_hz": 60,
        "frame_binders": len(FRAMES),
        "initial_roster_ids_with_pairs": len(base_ids),
        "paired_timelines": len(paired),
        "ground_paired": ground,
        "air_paired": len(paired) - ground,
        "without_max_timeline": sorted(NO_MAX),
        "unpaired_timelines": [[w["owner"], w["motion"]] for w in gaps],
        "windows": windows,
    }


def move_contact(data: bytes, pairs: dict[int, int]) -> bytes:
    """Use the matched final guard response on the opener. No damage or hit fields."""
    error = tr("charge_layout")
    rows = list(gbc_coverage.attack_rows(data))
    index = {row[1]: i for i, row in enumerate(rows)}
    require(
        len(index) == len(rows) and pairs and not set(pairs).intersection(pairs.values()), error
    )
    result = bytearray(data)
    for first, last in pairs.items():
        require(first in index and last in index, error)
        opener, end = rows[index[first]], rows[index[last]]
        require(
            opener[25] == 0
            and not opener[33] & 16
            and opener[29] in (0, 14, 94)
            and opener[44] in (-1, 0)
            and (end[25], end[29], end[44]) == (5, 94, 0),
            error,
        )
        start = 64 + index[first] * gbc_coverage.ATTACK.size
        for field in (25, 29, 44):
            struct.pack_into("<i", result, start + field * 4, end[field])
    return bytes(result)


def recovery(raw: bytes, *, air: bool, special: bool = False) -> bytes:
    """Finish the MAX hit on guard. Preserve the natural end, hit and miss destinations."""
    graph = Graph(raw)
    result = bytearray(raw)
    error = tr("charge_layout")
    if air:
        # On air MAX both end+hit and end lead to the same node and have no
        # actions. Reuse the redundant test for guard, keeping the natural end.
        hit, end = graph.port(9), graph.port(10)
        require(
            hit[:4] == end[:4]
            and hit[4:] == (0, 2, 0, 0)
            and end[4:] == (2, 1, 0, 0)
            and graph.condition(2)[:5] == (OUTLET_CONDITION, 0, 0, 0, 0),
            error,
        )
    for port in (9,) if air else (12, 89) if special else (12, 13, 90):
        test, count = graph.port(port)[4:6]
        code, flags, size, kind, reserved, offset = graph.condition(test + 1)
        require(
            count == (3 if not air and not special and port == 12 else 2)
            and graph.condition(test)[:5] == (OUTLET_CONDITION, 0, 0, 0, 0)
            and (flags, size, kind, reserved) == (4, 16, 85, 0)
            and graph.payload <= offset <= len(raw) - 16
            and code == (HIT if air else GUARDED)
            and struct.unpack_from("<4i", raw, offset) == (0, int(not air), 1, 0),
            error,
        )
        address = graph.conditions + test * CONDITION.size
        struct.pack_into("<I", result, address, TRUE)
        if air:
            struct.pack_into("<I", result, address + CONDITION.size, GUARDED)
            struct.pack_into("<i", result, offset + 4, 1)
    return bytes(result)


def charge_flows(data: bytes, owner: str) -> bytes:
    directory = members(data)
    changes = {}
    for suffix in (GROUND, AIR) if owner in ("common", "chr1070") else (AIR,):
        name = owner + suffix
        require(name in directory, tr("charge_layout"))
        changes[name] = recovery(
            directory[name].read(data), air=suffix == AIR, special=owner == "chr1070"
        )
    return replace_members(data, changes)


def candidate(pak: Path) -> tuple[dict[str, bytes], dict]:
    """Produce a complete set or fail. No way to select an arbitrary file or character."""
    shared, audit = gbc.inspect(pak)
    require(sha(shared) == CANDIDATE_BINDER, tr("binder_verify"))
    entries = {gbc.ENTRY: charge_flows(shared, "common")}
    for owner in gbc_actors.ACTORS:
        local = gbc_actors.candidate(pak, owner)
        entries[entry(owner + "_action_flow")] = charge_flows(local, owner)
    entries[entry("chr1070_action_flow")] = charge_flows(read_export(pak, SPECIAL), "chr1070")
    require(gbc_coverage.PROFILES.keys() == FRAMES.keys(), tr("charge_layout"))
    actors = {}
    windows = []
    controls = []
    for owner, info in FRAMES.items():
        frames = read_export(pak, Export(*info))
        pairs, _ = inspect_timing(frames, owner, windows=windows)
        if not pairs:
            continue
        original = read_export(pak, Export(*gbc_coverage.PROFILES[owner]))
        key = owner + "_attack.prm"
        table = members(original)[key].read(original)
        if gbc_recovery.ground_control(frames, owner, table, pairs):
            controls.append(owner)
        changed = move_contact(table, pairs)
        entries[entry(owner + "_action")] = replace_members(original, {key: changed})
        actors[owner] = pairs
    registry = read_export(pak, REGISTRY)
    for path in entries:
        require(f"/Game/Game/{Path(path).stem}\0".encode() in registry, tr("charge_layout"))
    total = sum(len(group) for group in actors.values())
    require(
        (len(entries), len(actors), len(windows), total) == (72, 68, 155, 142), tr("charge_layout")
    )
    manifest = "".join(f"{name} {sha(data)}\n" for name, data in sorted(entries.items()))
    require(sha(manifest.encode()) == MANIFEST_SHA256, tr("binder_verify"))
    return entries, {
        "manifest_sha256": MANIFEST_SHA256,
        "previous_action_proxy": True,
        "guard_reactions": ["common", *gbc_actors.ACTORS],
        "shared_reaction_changed_bytes": audit["changed_bytes"],
        "max_timelines_checked": len(windows),
        "release_coverage": release_coverage(pak, windows, actors),
        "ground_control_tables": controls,
        "recovery_controls": gbc_recovery.inspect(pak, entries),
        "actor_tables": len(actors),
        "opener_rows": total,
        "paired_rows": actors,
        "without_verified_pair": sorted(gbc_coverage.PROFILES.keys() - actors.keys()),
    }
