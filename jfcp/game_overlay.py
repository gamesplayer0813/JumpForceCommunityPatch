"""Session-only text selection using the player's matching, installed STXT data."""

from pathlib import Path

from . import menu
from .combat import Export, members, read_export, require
from .i18n import tr
from .menu_data import FIRST_ID, SHEET, encode_sheet, messages, replace_members
from .text_tables import GROUPS, PROFILES, RECORDS


def gap_labels(tag: str, group: str, source: bytes, skill_name: str = "") -> dict:
    """Resolve missing gameplay text locally. Leave notices and platform text alone."""
    if tag in ("CN", "TW"):
        traditional = tag == "TW"
        if group == "systemtext":
            parts = {
                "Accessories": "飾品" if traditional else "饰品",
                "Feature": "特徵" if traditional else "特征",
                "Hair": "髮型" if traditional else "发型",
                "Hand": "手部",
            }
            return {
                (f"G-Avatar{suffix}.stx", i): f"{label} {i + 1}"
                for suffix, label in parts.items()
                for i in range(30)
            }
        if group == "lobbytext":
            return {
                ("LobbyCharacter_Goku.stx", 100): (
                    "這裡有不少高手。\n也去問問其他人吧！"
                    if traditional
                    else "这里有不少高手。\n也去问问其他人吧！"
                ),
                ("LobbyCharacter_Goku.stx", 101): (
                    "他們一定能幫上忙。" if traditional else "他们一定能帮上忙。"
                ),
                ("LobbyCharacter_Luffy.stx", 100): (
                    "別忘了，你還有夥伴啊！\n這一仗不用你一個人打。"
                    if traditional
                    else "别忘了，你还有伙伴啊！\n这一仗不用你一个人打。"
                ),
            }
    if tag != "JA" or group not in ("lobbytext", "voicetext"):
        return {}
    directory = members(source)

    def local(name, key):
        require(name in directory, tr("stxt_member"))
        value = messages(directory[name].read(source), tag).get(key)
        require(bool(value), tr("stxt_ids"))
        return value

    if group == "lobbytext":
        # The English prompts repeat these lines elsewhere. Keep the original
        # name placeholder from the matching Japanese dialogue.
        return {
            ("Main_Chap6_2.stx", 10): local("Main_Chap6_2.stx", 0),
            ("Sub_RyoSaeba_1.stx", 4020): local("Sub_RyoSaeba_1.stx", 3000),
            ("Sub_Kenshiro_1.stx", 4010): local("Sub_Kenshiro_1.stx", 3025),
            ("Sub_Kenshiro_1.stx", 4020): local("Main_Chap2_17.stx", 40),
            ("Sub_Kenshiro_1.stx", 4030): local("Sub_Kenshiro_1.stx", 4000),
        }
    require(bool(skill_name), tr("stxt_ids"))
    return {
        ("chr0160.stx", 170): local("chr0160.stx", 166),
        ("chr0130.stx", 171): local("chr0130.stx", 169).rstrip("！")
        + "・"
        + local("chr0130.stx", 170),
        **{("chr0180.stx", i): skill_name + "！" for i in (183, 193, 203)},
    }


def translate_group(
    host: bytes,
    source: bytes,
    tag: str,
    labels: list[str] | None = None,
    *,
    repairs: dict | None = None,
) -> tuple[bytes, dict]:
    """Fit the requested language into the English export without touching its asset header."""
    destination, donor = members(host), members(source)
    require(
        destination.keys() == donor.keys() and (not labels or SHEET in destination),
        tr("stxt_ids"),
    )
    replacements = {}
    originals = {}
    count = fallback = 0
    pending = dict(repairs or {})
    for name, target in destination.items():
        entry = donor[name]
        require(name.endswith(".stx") and entry.identifier == target.identifier, tr("stxt_member"))
        template = target.read(host)
        english = messages(template, "EN")
        translated = messages(entry.read(source), tag)
        require(english.keys() == translated.keys(), tr("stxt_ids"))
        count += len(english)
        values = {}
        for key, value in english.items():
            if (name, key) in pending:
                replacement = pending.pop((name, key))
                require(value and not translated[key] and replacement, tr("stxt_ids"))
                values[key] = replacement
                continue
            if value and not translated[key]:
                fallback += 1
            values[key] = translated[key] or value
        if labels and name == SHEET:
            require(max(values, default=-1) < FIRST_ID, tr("menu_labels"))
            values.update(enumerate(labels, FIRST_ID))
        originals[name] = values
        replacements[name] = encode_sheet(template, values)
    # The Steam companion header records a fixed export length. Use one padding
    # area after a terminated string, outside all indexed messages.
    require(not pending, tr("stxt_ids"))
    room = sum(entry.size for entry in destination.values()) - sum(map(len, replacements.values()))
    require(room >= 0 and room % 2 == 0, tr("menu_room"))
    largest = max(replacements, key=lambda name: len(replacements[name]))
    replacements[largest] += bytes(room)
    out = replace_members(host, replacements)
    for name, entry in members(out).items():
        require(messages(entry.read(out), "EN") == originals[name], tr("menu_readback"))
    return out, {
        "entries": count,
        "english_fallbacks": fallback,
        "labels": len(labels or []),
        "gap_labels": len(repairs or {}),
    }


def overlay(
    pak: Path, language: str, quick_menu: bool, *, lobby_labels: list[str] | None = None
) -> tuple[dict, dict]:
    require(language in PROFILES and language != "en", tr("menu_request"))
    require(not (quick_menu and lobby_labels), tr("menu_request"))
    if quick_menu:
        lobby_labels = menu.labels(language)
    tag, _ = PROFILES[language]
    entries = {}
    report = {}
    skill = ""
    if tag == "JA":
        system = read_export(pak, Export(*RECORDS[tag]["systemtext"]))
        names = members(system)["P-TechniqueName.stx"].read(system)
        skill = messages(names, tag).get(78, "")
    for group, expected in GROUPS.items():
        host = read_export(pak, Export(*RECORDS["EN"][group]))
        source = read_export(pak, Export(*RECORDS[tag][group]))
        require(len(members(host)) == expected, tr("stxt_groups"))
        labels = lobby_labels if group == "lobbytext" else None
        path = menu.entry(group + "_EN")
        entries[path], report[group] = translate_group(
            host, source, tag, labels, repairs=gap_labels(tag, group, source, skill)
        )
    require(sum(v["entries"] for v in report.values()) == 40544, tr("stxt_count"))
    return entries, report
