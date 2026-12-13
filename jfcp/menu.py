"""Steam build 8523149. Inspect the retail lobby and build a private quick menu."""

import json
import struct
from pathlib import Path

from . import deployment, game_text
from .combat import Export, members, read_export, require, sha, steam_source
from .files import save_json
from .game import APP_ID, CONTENT, REFERENCE_BUILD
from .i18n import normalize, tr
from .menu_data import add_labels
from .menu_lua import DESK, STARTS, UNUSED, patch_scripts
from .text_tables import PROFILES, RECORDS, REGISTRY

SCRIPTS = Export(
    1941098857, 745939, 4369804, "bde617e1253078ebf280b2fb9992a9cf467400b640686dc85fe47253bc53677c"
)
NPC = Export(
    1799733609, 66944, 415737, "24e7b225407edf5c53296f56ee93669ead5300d99691f954f5871e2a4d808a20"
)
COUNTERS = Export(
    2182037865, 2047, 13792, "5874082582a1b1e55b7c61fa9514c2b820c569c5bdfc57d32e55937494576782"
)
TYPES = {
    "Offline": [0, 1, 2, 3, 4],
    "Online": [11, 12, 4],
    "Shop": [20, 22, 21, 23],
    "Strengthening": [30, 31],
}
RECEIPT = "menu-install.json"
SCRIPT = "lobbyscript_common"
KEYS = (
    "play",
    "offline",
    "online",
    "more",
    "missions",
    "story",
    "shop",
    "upgrade",
    "avatar",
    "viewer",
    "home",
    "quests",
    "equipment",
    "profile",
    "use_menu",
    "resume",
    "back",
    "sign_in",
    "gate",
)
PINNED_TEXT = {
    "lobbytext_EN": "3cc78935a99fa06a4efbfc56c44472e083a39a013f7fc18bcc6f8ded6af58611",
    "lobbytext_CN": "1c52dba27b54d3212818403b1dbdae308ac0378e3039f8e5ad6b948909153cda",
    "lobbytext_TW": "64d5eeb6d46de3d253817989c35795ca4e9d9b8b7be69a0c7d5e78f3c7d311c6",
    "lobbytext_JA": "4db224adbb219a86f533e102565bebb76c1043a9cc1e62b9d8c1ab8dcb096830",
}
CHECKSUMS = json.loads(Path(__file__).with_name("menu_checksums.json").read_text("utf-8"))
PACKAGES = {
    route: deployment.Package(
        f"JFCP_Menu_{route}_2_P.pak",
        CHECKSUMS[route]["script"],
        CHECKSUMS[route]["pak"],
        tuple(CHECKSUMS[route]["previous"]),
    )
    for route in STARTS
}
PACKAGE = PACKAGES["home"]


def entry(name: str) -> str:
    return (CONTENT / "Game" / (name + ".uexp")).as_posix()


def check_language(game: Path) -> None:
    # Other lobby sheets do not carry the new message IDs.
    steam, override = game_text.preferences(game)
    for code in (steam, override):
        if code:
            require(normalize(code) in PROFILES, tr("menu_language", code))


def labels(code: str) -> list[str]:
    path = Path(__file__).with_name("menu_labels.json")
    table = json.loads(path.read_text("utf-8"))
    require(
        tuple(table) == KEYS and all(row.keys() == PROFILES.keys() for row in table.values()),
        tr("menu_labels"),
    )
    return [table[key][code] for key in KEYS]


def column(data: bytes, width: int, offset: int) -> list[int]:
    require(len(data) >= 64 and data[:6] == b"PRMILL", tr("menu_layout"))
    count, start, stride = struct.unpack_from("<III", data, 12)
    require(
        stride == width and start == 64 and start + count * stride <= len(data),
        tr("menu_layout"),
    )
    return [
        struct.unpack_from("<i", data, start + row * stride + offset)[0] for row in range(count)
    ]


def inspect(pak: Path) -> tuple[bytes, list[int], dict]:
    registry = read_export(pak, REGISTRY)
    for name in (SCRIPT, *PINNED_TEXT):
        require(f"/Game/Game/{name}\0".encode() in registry, tr("menu_layout"))
    npc = read_export(pak, NPC)
    scripts = column(members(npc)["LobbyNpc.prm"].read(npc), 80, 40)
    require(
        scripts.count(11001) == 1 and 9004 not in scripts and 10009004 not in scripts,
        tr("menu_layout"),
    )
    counters = read_export(pak, COUNTERS)
    directory = members(counters)
    for name, rows in TYPES.items():
        table = directory[f"UiLobbyCounterTopTable{name}.prm"].read(counters)
        require(column(table, 48, 16) == rows, tr("menu_layout"))
    original = read_export(pak, SCRIPTS)
    directory = members(original)
    require(len(directory) == 1291 and {DESK, UNUSED} <= directory.keys(), tr("menu_layout"))
    return (
        original,
        scripts,
        {
            "app_id": APP_ID,
            "build": REFERENCE_BUILD,
            "lobby_scripts": len(directory),
            "npc_rows": len(scripts),
            "counter_types": TYPES,
            "entry": DESK,
            "unassigned_test_slot": UNUSED,
            "runtime_verified": False,
        },
    )


def candidate(
    pak: Path, original: bytes, scripts: list[int], report: dict, start: str = "home"
) -> dict[str, bytes]:
    require(sha(original) == SCRIPTS.sha256, tr("menu_layout"))
    report["start"] = start
    payloads = {entry(SCRIPT): patch_scripts(original, scripts, start)}
    report["languages"] = {}
    for code, (tag, _) in PROFILES.items():
        data = read_export(pak, Export(*RECORDS[tag]["lobbytext"]))
        updated, stats = add_labels(data, tag, labels(code))
        report["languages"][code] = stats
        payloads[entry("lobbytext_" + tag)] = updated
    report["entries"] = {name: sha(data) for name, data in payloads.items()}
    return payloads


def build(local: Path, payloads: dict[str, bytes], start: str = "home") -> Path:
    package = PACKAGES[start]
    expected = {entry(name): checksum for name, checksum in PINNED_TEXT.items()}
    expected[entry(SCRIPT)] = package.binder
    return deployment.build(local, package, payloads, expected)


def execute(local: Path, game: Path, action: str, start: str = "home") -> None:
    require(start == "home" or action in ("build", "install"), tr("menu_start_action"))
    if action == "backup":
        from . import save_copy

        steam_source(game, full_hash=False)
        result = save_copy.capture(local, game)
        print(tr("save_copied", local / save_copy.FOLDER / result["sha256"]))
        return
    if action == "play":
        from .station import play

        play(local, game)
        return
    package = PACKAGES[start]
    if action == "remove":
        deployment.closed_game()
        deployment.remove(local, game, PACKAGES, RECEIPT)
        return
    if action == "install":
        deployment.require_unsigned_support(game)
    pak = steam_source(game, full_hash=action != "inspect")
    original, scripts, report = inspect(pak)
    print(
        tr(
            "menu_inventory",
            REFERENCE_BUILD,
            report["lobby_scripts"],
            len(TYPES["Offline"]),
            len(TYPES["Online"]),
        )
    )
    if action == "inspect":
        save_json(local / "reports/menu-inspect.json", report)
        return
    payloads = candidate(pak, original, scripts, report, start)
    for code, row in report["languages"].items():
        print(tr("menu_preserved", code, row["preserved"], row["added"]))
    archive = build(local, payloads, start)
    report.update({"local_build": archive.name, "archive_sha256": package.sha256})
    save_json(local / "reports/menu.json", report)
    print(tr("private_pak", archive))
    print(tr("menu_untested"))
    if action == "install":
        deployment.closed_game()
        check_language(game)
        deployment.install(local, game, archive, start, package, RECEIPT)
