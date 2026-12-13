"""Local Steam-only GBC experiment. Generated archives must stay private."""

import os
import shutil
import struct
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from .combat import EXPORTS, SOURCE, members, read_export, require, sha, steam_source
from .files import digest, read_json, save_json
from .game import APP_ID, CONTENT, PACKAGES, PAKS, REFERENCE_BUILD, is_link
from .guard_flow import BREAK, CANDIDATE_BINDER, GUARD, Graph, patch_binder
from .i18n import tr
from .load_check import CHECK_BINDER, check_binder
from .packing import pack_checked
from .platforms import require_windows11
from .toolchain import REPAK

ENTRY = (CONTENT / "Game/common_action_flow.uexp").as_posix()
RECEIPT = "gbc-install.json"


@dataclass(frozen=True)
class Package:
    filename: str
    binder: str
    sha256: str


PACKAGES_BY_KIND = {
    "gbc": Package(
        "JFCP_GBC_2_P.pak",
        CANDIDATE_BINDER,
        "c35e8253c7951a458790be36fe12224aff8032829f2ee2199f3a878977dbb277",
    ),
    "load-check": Package(
        "JFCP_LoadCheck_2_P.pak",
        CHECK_BINDER,
        "9c5bda366569d92c91cab066125c8e06a3b3fc7af9cc4eb6d760c024b832b767",
    ),
}


def inspect(pak: Path, load_check: bool = False) -> tuple[bytes, dict]:
    """Read five pinned exports, cross-check the guard table with the action graph."""

    def part(name, key):
        binder = read_export(pak, EXPORTS[name])
        return members(binder)[key].read(binder)

    attacks = part("common_action", "common_attack.prm")
    schema = part("common_prmdef", "BattleCharacterAttack.prmdef")
    guards = part("common_battle", "BattleGuardType.prm")
    debug = part("common_action_flow_debug", GUARD.replace(".flw", ".fld"))
    original = read_export(pak, EXPORTS["common_action_flow"])
    directory = members(original)
    graph = Graph(directory[GUARD].read(original))
    require(debug[32:48] == graph.raw[32:48], tr("fld_counts"))
    for i in range(graph.counts[0]):
        require(
            struct.unpack_from("<I", debug, 64 + i * 28)[0] == graph.node(i)[1],
            tr("fld_nodes"),
        )
    rows, begin, stride = struct.unpack_from("<III", attacks, 12)
    _, definitions, width = struct.unpack_from("<III", schema, 12)
    name, _, _, field, _ = struct.unpack_from("<QQIHH", schema, definitions + 21 * width)
    require(
        schema[name : name + 20].decode("utf-16-le") == "guardType\0" and field == 100,
        tr("attack_schema"),
    )
    types, guard_start, guard_width = struct.unpack_from("<III", guards, 12)
    require(
        types == 6 and struct.unpack_from("<H", graph.raw, 50)[0] == types,
        tr("guard_count"),
    )
    guard_id, event = struct.unpack_from("<I8xI", guards, guard_start + 5 * guard_width + 4)
    require(guard_id == 5, tr("guard_reaction"))
    totals = Counter(
        struct.unpack_from("<i", attacks, begin + i * stride + field)[0] for i in range(rows)
    )
    incoming = []
    for label, item in directory.items():
        view = Graph(item.read(original))
        for i in range(view.counts[0]):
            mode, _, target = view.node(i)[:3]
            if mode in (2, 3) and target == directory[BREAK].identifier:
                incoming.append(label)
    require(incoming == [GUARD], tr("guard_path"))
    candidate, report = check_binder(original) if load_check else patch_binder(original)
    report.update(
        {
            "app_id": APP_ID,
            "build": REFERENCE_BUILD,
            "archive": SOURCE,
            "scope": tr("experiment_scope"),
            "common_attack_rows": rows,
            "guard_type_counts": dict(sorted(totals.items())),
            "guard_break_event": event,
            "shared_flows": len(directory),
            "direct_references_to_123": incoming,
            "path": ENTRY,
            "route_ports": [47, 48],
            "unchanged_exit": 49,
        }
    )
    return candidate, report


def build(local: Path, candidate: bytes, kind: str = "gbc") -> Path:
    """Package a single, known same-length .uexp override against the installed header."""
    package = PACKAGES_BY_KIND[kind]
    require(sha(candidate) == package.binder, tr("candidate_unknown"))
    exe = REPAK.checked(local)
    builds = local / "builds"
    builds.mkdir(exist_ok=True, parents=True)
    target = builds / package.filename
    with TemporaryDirectory(dir=builds) as temp:
        stage = Path(temp) / "stage"
        item = stage / ENTRY
        item.parent.mkdir(parents=True)
        item.write_bytes(candidate)
        output = Path(temp) / package.filename
        pack_checked(exe, stage, output, {ENTRY: package.binder})
        require(digest(output) == package.sha256, tr("archive_hash"))
        if target.exists():
            require(
                not is_link(target) and digest(target) == package.sha256,
                tr("build_unknown"),
            )
        else:
            require(not target.is_symlink(), tr("linked_build"))
            output.replace(target)
    return target


def destination(game: Path, kind: str = "gbc") -> Path:
    root = game
    for name in (*PAKS.parts, "~mods"):
        root /= name
        require(
            not root.is_symlink() and (not root.exists() or (root.is_dir() and not is_link(root))),
            tr("game_link"),
        )
    target = root / PACKAGES_BY_KIND[kind].filename
    require(
        not target.is_symlink() and (not target.exists() or not is_link(target)),
        tr("linked_mod"),
    )
    return target


def closed_game() -> None:
    require_windows11()
    tool = Path(os.environ["SYSTEMROOT"]) / "System32/tasklist.exe"
    tasks = subprocess.run([tool, "/FO", "CSV", "/NH"], check=True, capture_output=True, timeout=15)
    require(b"jump_force" not in tasks.stdout.lower(), tr("close_game"))


def install(local: Path, game: Path, source: Path, kind: str = "gbc") -> None:
    """Never overwrite an existing package, even one with the same name."""
    package = PACKAGES_BY_KIND[kind]
    target = destination(game, kind)
    receipt = local / RECEIPT
    require(not receipt.exists() and not receipt.is_symlink(), tr("already_installed"))
    require(
        not target.exists() and not is_link(source) and digest(source) == package.sha256,
        tr("target_mismatch"),
    )
    extras = [
        p
        for p in (game / PAKS).rglob("*")
        if p.is_file()
        and p.suffix.lower() == ".pak"
        and (p.parent != game / PAKS or p.name not in PACKAGES)
    ]
    require(not extras, tr("extras"))
    created = not target.parent.exists()
    if created:
        target.parent.mkdir()
    temp = None
    try:
        with (
            source.open("rb") as src,
            NamedTemporaryFile(
                dir=target.parent, prefix=".jfcp-", suffix=".tmp", delete=False
            ) as dest,
        ):
            temp = Path(dest.name)
            shutil.copyfileobj(src, dest)
        require(digest(temp) == package.sha256, tr("stage_mismatch"))
        # Record the exact rollback path before the package becomes visible to UE.
        save_json(
            receipt,
            {"game": str(game), "kind": kind, "sha256": package.sha256, "created_dir": created},
        )
        try:
            if os.name == "nt":
                temp.rename(target)  # Windows rename fails if the destination exists.
            else:
                os.link(temp, target)  # Equivalent no-clobber behavior for fixture tests.
        except OSError:
            receipt.unlink()
            raise
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
        if created and not any(target.parent.iterdir()):
            target.parent.rmdir()
    print(tr("installed", target.relative_to(game)))


def remove(local: Path, game: Path) -> None:
    """Remove only a recorded local experiment. No input-supplied paths are used."""
    receipt = local / RECEIPT
    require(receipt.is_file() and not is_link(receipt), tr("no_receipt"))
    record = read_json(receipt)
    kind = record.get("kind")
    require(isinstance(kind, str) and kind in PACKAGES_BY_KIND, tr("unknown_receipt"))
    target = destination(game, kind)
    package = PACKAGES_BY_KIND[kind]
    require(
        record.get("game") == str(game) and record.get("sha256") == package.sha256,
        tr("wrong_receipt"),
    )
    if target.exists():
        require(digest(target) == package.sha256, tr("altered"))
        target.unlink()
    if (
        record.get("created_dir") is True
        and target.parent.exists()
        and not any(target.parent.iterdir())
    ):
        target.parent.rmdir()
    receipt.unlink()
    print(tr("uninstalled"))


def execute(local: Path, game: Path, action: str, load_check: bool = False) -> None:
    require(not load_check or action in ("build", "install"), tr("load_option"))
    if action == "remove":
        closed_game()
        remove(local, game)
        return
    pak = steam_source(game, full_hash=action != "inspect")
    kind = "load-check" if load_check else "gbc"
    candidate, report = inspect(pak, load_check)
    print(
        tr(
            "gbc_counts",
            REFERENCE_BUILD,
            report["shared_flows"],
            report["common_attack_rows"],
            report["guard_type_counts"][5],
        )
    )
    if load_check:
        print(tr("load_warning"))
    else:
        print(tr("guard_route", GUARD, BREAK))
        print(
            tr(
                "model_counts",
                report["changed_bytes"],
                report["model_changed"],
                report["model_cases"],
            )
        )
        print(tr("proxy_warning"))
    if action != "inspect":
        archive = build(local, candidate, kind)
        report.update(
            {"local_build": archive.name, "archive_sha256": PACKAGES_BY_KIND[kind].sha256}
        )
        print(tr("private_pak", archive))
    report_name = "gbc-inspect" if action == "inspect" else kind
    save_json(local / "reports" / f"{report_name}.json", report)
    if action == "install":
        closed_game()
        install(local, game, archive, kind)
