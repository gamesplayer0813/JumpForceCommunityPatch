"""Local Steam-only GBC experiment. Generated archives must stay private."""

import struct
from collections import Counter
from pathlib import Path

from . import deployment, gbc_coverage
from .combat import EXPORTS, SOURCE, members, read_export, require, steam_source
from .deployment import Package, closed_game
from .files import save_json
from .game import APP_ID, CONTENT, REFERENCE_BUILD
from .guard_flow import BREAK, CANDIDATE_BINDER, GUARD, Graph, patch_binder
from .i18n import tr
from .load_check import CHECK_BINDER, check_binder

ENTRY = (CONTENT / "Game/common_action_flow.uexp").as_posix()
RECEIPT = "gbc-install.json"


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
    """Cross-check the shared action graph and the pinned character attack tables."""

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
    report["attack_coverage"] = gbc_coverage.survey(pak, schema, attacks)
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
    return deployment.build(local, package, {ENTRY: candidate}, {ENTRY: package.binder})


def destination(game: Path, kind: str = "gbc") -> Path:
    return deployment.destination(game, PACKAGES_BY_KIND[kind])


def install(local: Path, game: Path, source: Path, kind: str = "gbc") -> None:
    deployment.install(local, game, source, kind, PACKAGES_BY_KIND[kind], RECEIPT)


def remove(local: Path, game: Path) -> None:
    deployment.remove(local, game, PACKAGES_BY_KIND, RECEIPT)


def execute(local: Path, game: Path, action: str, load_check: bool = False) -> None:
    require(not load_check or action in ("build", "install"), tr("load_option"))
    if action == "remove":
        closed_game()
        remove(local, game)
        return
    if action == "install":
        deployment.require_unsigned_support(game)
    if action == "charge":
        from . import gbc_charge

        _, report = gbc_charge.candidate(steam_source(game, full_hash=False))
        target = local / "reports" / "gbc-charge.json"
        save_json(target, report)
        coverage = report["release_coverage"]
        print(
            tr(
                "charge_summary",
                report["max_timelines_checked"],
                report["actor_tables"],
                report["opener_rows"],
                ", ".join(report["without_verified_pair"]),
                coverage["paired_timelines"],
                len(coverage["unpaired_timelines"]),
                coverage["initial_roster_ids_with_pairs"],
            )
        )
        print(tr("survey_report", target))
        return
    if action == "build" and not load_check:
        print(tr("charge_legacy"))
    if action == "actors":
        from . import gbc_actors

        pak = steam_source(game, full_hash=False)
        print(tr("checking_archive"), flush=True)
        report = gbc_actors.inspect(pak)
        target = local / "reports" / "gbc-actors.json"
        save_json(target, report)
        print(
            tr(
                "actor_summary",
                report["records"],
                report["actor_ids"],
                report["parsed"],
                report["members"],
                ", ".join(report["named_guard_hit_owners"]),
            )
        )
        print(tr("survey_report", target))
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
        actors = report["attack_coverage"]["character_tables"]
        print(
            tr(
                "gbc_coverage",
                actors["tables"],
                actors["rows"],
                actors["break_without_selector"],
                actors["other_with_selector"],
            )
        )
        print(tr("guard_route", GUARD, BREAK))
        print(
            tr(
                "model_counts",
                report["changed_bytes"],
                report["model_changed"],
                report["model_cases"],
            )
        )
        comparison = report["independent_lock_model"]
        print(
            tr(
                "gbc_mismatch",
                comparison["cases"],
                len(comparison["missed_protection"]),
                len(comparison["false_protection"]),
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
