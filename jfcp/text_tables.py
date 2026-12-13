"""Validate installed J5 text tables without exporting strings or touching audio."""

import json
import struct
from pathlib import Path

from .combat import Export, members, read_export, require
from .files import save_json
from .game import REFERENCE_BUILD
from .i18n import tr

# Locale -> (J5 STXT language tag, UE localization folder)
PROFILES = {
    "en": ("EN", "en"),
    "zh-CN": ("CN", "zh-Hans"),
    "zh-TW": ("TW", "zh-Hant"),
    "ja": ("JA", "ja"),
}
GROUPS = {"systemtext": 112, "lobbytext": 303, "voicetext": 94, "trial_voicetext": 6}
RECORDS = json.loads(Path(__file__).with_name("text_profile.json").read_text("utf-8"))
REGISTRY = Export(
    2048, 4857173, 41934856, "1b85baaa51375ee5e3d3e1734cc7fb9acef7f940b92b20d237ccf8bef2f845f4"
)


def font_references(registry: bytes, culture: str) -> int:
    """Count exact localized package names. This cannot check individual glyphs."""
    return sum(
        f"/Game/L10N/{culture}/UI/Resource/font/SystemTextFontType{index:02d}_Font\0".encode()
        in registry
        for index in range(2)
    )


def stxt_rows(data: bytes, tag: str) -> dict[int, bool]:
    """Return ID -> nonempty. Never include retail strings in a report."""
    require(
        len(data) >= 32 and data[:8] == b"STXT" + tag.encode("ascii") + b"LL", tr("stxt_header")
    )
    version, first, stride, count, codepage, reserved = struct.unpack_from("<6I", data, 8)
    end = first + stride * count
    require(
        (version, first, stride, codepage, reserved) == (2, 32, 8, 1200, 0)
        and end <= len(data)
        and len(data) % 2 == 0,
        tr("stxt_schema"),
    )
    rows = {}
    for identifier, offset in struct.iter_unpack("<II", data[first:end]):
        require(
            identifier not in rows and end <= offset <= len(data) - 2 and offset % 2 == 0,
            tr("stxt_offset"),
        )
        rows[identifier] = data[offset : offset + 2] != b"\0\0"
    return rows


def read_language(pak: Path, code: str) -> dict[tuple[str, str, int], bool]:
    tag, _ = PROFILES[code]
    info = RECORDS[tag]
    require(set(info) == set(GROUPS), tr("stxt_groups"))
    result = {}
    for group, count in GROUPS.items():
        binder = read_export(pak, Export(*info[group]))
        entries = members(binder)
        require(len(entries) == count, tr("stxt_groups"))
        for name, member in entries.items():
            require(name.endswith(".stx"), tr("stxt_member"))
            for identifier, present in stxt_rows(member.read(binder), tag).items():
                result[group, name, identifier] = present
    require(len(result) == 40544, tr("stxt_count"))
    return result


def summarize(languages: dict) -> dict:
    reference = next(iter(languages.values())).keys()
    require(all(rows.keys() == reference for rows in languages.values()), tr("stxt_ids"))
    populated = {k for k in reference if any(rows[k] for rows in languages.values())}
    counts = {}
    for code, rows in languages.items():
        menu = [v for (_, name, _), v in rows.items() if name == "E-SystemMenu.stx"]
        counts[code] = {
            "culture": PROFILES[code][1],
            "nonempty": sum(rows.values()),
            "empty_where_other_has_text": len(populated) - sum(rows.values()),
            "system_menu_entries": len(menu),
            "system_menu_nonempty": sum(menu),
        }
    return {
        "rows_per_language": len(reference),
        "blank_in_all": len(reference) - len(populated),
        "languages": counts,
    }


def audit(pak: Path, local: Path) -> dict:
    result = summarize({code: read_language(pak, code) for code in PROFILES})
    result.update({"steam_build": REFERENCE_BUILD, "tables_per_language": sum(GROUPS.values())})
    registry = read_export(pak, REGISTRY)
    for row in result["languages"].values():
        row["font_references"] = font_references(registry, row["culture"])
    target = local / "reports/text-audit.json"
    save_json(target, result)
    print(
        tr(
            "text_totals",
            result["tables_per_language"],
            result["rows_per_language"],
            result["blank_in_all"],
        )
    )
    for code, row in result["languages"].items():
        print(
            tr(
                "text_row",
                code,
                row["nonempty"],
                row["empty_where_other_has_text"],
                row["system_menu_nonempty"],
                row["system_menu_entries"],
            ),
            tr("text_fonts", row["font_references"]),
        )
    print(tr("survey_report", target))
    return result
