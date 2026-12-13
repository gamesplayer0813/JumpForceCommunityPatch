"""Read only the local Steam catalog. A catalog entry does not establish ownership."""

import struct
from pathlib import Path

from .combat import Export, members, read_export, require
from .i18n import tr
from .menu_data import messages
from .text_tables import PROFILES, RECORDS

RESIDENT = Export(
    2094000489, 792534, 6093161, "ffc7a4d2ae5c69bdf462ff5b96c43c00ba0155378d6cd3755be86105715a802c"
)
# ResidentSkillList bit layout in this build's ResidentSkillList.prmdef.
CAN_EQUIP = 1 << 4
AWAKENING = 1 << 1

# (UI parts table, matching item list, position in ResidentAvatarCustomProhibitData)
PARTS = {
    "hair": (0, "Hair", 0),
    "feature": (7, "Decal", None),
    "top": (8, "Tops", 1),
    "bottom": (9, "Bottoms", 2),
    "hands": (10, "Arm", 3),
    "feet": (11, "Foot", 4),
    "inner": (12, "Inner", None),
    "accessory": (13, "Accessory", 5),
}
# Item records may refer to another clothing category. Resolve by sheet hash,
# never by guessing the name from the numeric item ID.
SHEETS = {
    -9756088: "P-TechniqueName",
    846093496: "B-WskillName",
    -454873765: "B-JskillName",
    1561119492: "G-AvatarFeature",
    -1062711690: "G-AvatarTops",
    -1453571736: "G-AvatarBottoms",
    1918501008: "G-AvatarArm",
    -1699618080: "G-AvatarFoot",
    1776696996: "G-AvatarInner",
    -1021045846: "G-AvatarHead",
    1715815003: "G-AvatarAcceFace",
    185420851: "G-AvatarAcceSpine",
}
FIELDS = {
    "moves": {
        "move1": "move",
        "move2": "move",
        "move3": "move",
        "ultimate": "ultimate",
        "modifier1": "modifier",
        "modifier2": "modifier",
        "modifier3": "modifier",
        "j1": "jskill",
        "j2": "jskill",
        "j3": "jskill",
    },
    "looks": {
        "hair": "hair",
        "top": "top",
        "bottom": "bottom",
        "hands": "hands",
        "feet": "feet",
        "inner": "inner",
        "accessory1": "accessory",
        "accessory2": "accessory",
        "feature1": "feature",
        "feature2": "feature",
    },
}


def rows(data: bytes, width: int):
    require(len(data) >= 64 and data[:6] == b"PRMILL", tr("menu_layout"))
    count, start, stride = struct.unpack_from("<III", data, 12)
    end = start + count * stride
    require(start == 64 and stride == width and end <= len(data), tr("menu_layout"))
    return struct.iter_unpack(f"<{width // 4}i", data[start:end])


def skill_group(flags: int) -> str | None:
    if not flags & CAN_EQUIP:
        return None
    return "ultimate" if flags & AWAKENING else "move"


class Catalog:
    """A read-only ID catalog. Retail names are resolved in memory on demand."""

    def __init__(self, pak: Path):
        self.pak = pak
        resident = read_export(pak, RESIDENT)
        directory = members(resident)

        def table(name, width):
            return rows(directory["Resident" + name + ".prm"].read(resident), width)

        def names(suffix):
            return {r[1]: (r[8], r[9]) for r in table("ItemList" + suffix, 272)}

        skill_names = names("Skill")
        self.groups = {
            "move": {},
            "ultimate": {},
            "modifier": names("Ability"),
            "jskill": names("JAbility"),
        }
        for row in table("SkillList", 64):
            if group := skill_group(row[9]):
                self.groups[group][row[1]] = skill_names[row[1]]
        for group, (number, suffix, _) in PARTS.items():
            items = names("AvatarParts" + suffix)
            parts = table(f"UiAvatarCustomPartsData{number:02}", 96)
            self.groups[group] = {
                r[1]: items[r[1]] for r in sorted(parts, key=lambda r: r[4]) if r[1] in items
            }
        self.rules = {
            (a, first, b, second)
            for _, _, _, _, a, first, b, second in table("AvatarCustomProhibitData", 32)
        }
        require(
            len(self.groups["move"]) == 134
            and len(self.groups["ultimate"]) == 22
            and all(self.groups.values()),
            tr("menu_layout"),
        )

    def localized(self, code: str) -> dict:
        tag, _ = PROFILES[code]
        data = read_export(self.pak, Export(*RECORDS[tag]["systemtext"]))
        directory = members(data)
        sheets = {
            key: messages(directory[name + ".stx"].read(data), tag) for key, name in SHEETS.items()
        }
        result = {}
        for group, choices in self.groups.items():
            pairs = []
            for number, (key, text_id) in choices.items():
                value = sheets.get(key, {}).get(text_id, "") if text_id >= 0 else ""
                # The UI always renders the numeric ID for distinct color variants.
                pairs.append([number, " ".join(value.split())])
            result[group] = pairs
        require(
            all(text for group in ("move", "ultimate") for _, text in result[group]),
            tr("menu_layout"),
        )
        return result

    def validate(self, group: str, items: dict):
        require(group in FIELDS and isinstance(items, dict), tr("avatar_invalid"))
        fields = FIELDS[group]
        require(items.keys() <= fields.keys(), tr("avatar_invalid"))
        equipment = []
        used = set()
        for field, value in items.items():
            kind = fields[field]
            require(type(value) is int and value in self.groups[kind], tr("avatar_invalid"))
            if kind in ("move", "jskill", "accessory", "feature"):
                require((kind, value) not in used, tr("avatar_duplicate"))
                used.add((kind, value))
            if kind == "modifier":
                require("move" + field[-1] in items, tr("avatar_modifier"))
            if kind in PARTS and PARTS[kind][2] is not None:
                equipment.append((PARTS[kind][2], value))
        for i, (a, first) in enumerate(equipment):
            for b, second in equipment[i + 1 :]:
                incompatible = (a, first, b, second) in self.rules or (
                    b,
                    second,
                    a,
                    first,
                ) in self.rules
                require(not incompatible, tr("avatar_conflict", first, second))
