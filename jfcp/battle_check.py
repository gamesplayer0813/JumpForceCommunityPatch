"""Run GBC regressions on local Steam assets without starting or controlling the client.

Only dispatch, guard eligibility and the installed Lua callbacks are exercised.
The contact and prior-action inputs below are assumptions, never live observations.
"""

import struct
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from . import battle_probe as probe, battle_watch, gbc, gbc_charge, gbc_stimulus as stim, menu
from .battle_runner import folder
from .combat import Export, members, read_export, require, sha, steam_source
from .files import save_json
from .frame_data import FRAMES, contacts
from .game import REFERENCE_BUILD
from .gbc_coverage import PROFILES, attack_rows
from .guard_flow import (
    BREAK,
    EXPERIMENT,
    GUARD,
    LOWER,
    NOT_JUMP_SMASH,
    NOT_SMASH,
    NO_PARTNER,
    OUTLET_CONDITION,
    PRIOR,
    STOCK,
    TRUE,
    UPPER,
    Graph,
)
from .i18n import tr
from .toolchain import REPAK


def route(graph: Graph, previous: int, *, air: bool = False, partner: bool = False) -> int:
    """Evaluate the packed guard predicates inside the modeled break window."""
    error = tr("trial_invalid")
    facts = {
        LOWER: True,
        UPPER: True,
        NO_PARTNER: not partner,
        PRIOR: previous != 2,
        NOT_SMASH: air,
        NOT_JUMP_SMASH: not air,
    }
    predicates = []
    for index in (47, 48):
        p = graph.port(index)
        require(p[0] == graph.node(1)[1] and graph.node(1)[2] == 123, error)
        predicates.append(tuple(graph.predicate(k) for k in range(p[4], p[4] + p[5])))
    require(tuple(predicates) in (STOCK, EXPERIMENT), error)
    for index, group in enumerate(predicates, start=47):
        if all(facts[test] for test in group):
            return index
    # The fallback is conditional. For this fixture assume the reaction completed.
    port = graph.port(49)
    require(
        port[0] == graph.node(15)[1]
        and graph.node(15)[2] == stim.HOLD_SIGNAL
        and port[5] == 1
        and graph.condition(port[4])[:5] == (OUTLET_CONDITION, 0, 0, 0, 0),
        error,
    )
    return 49


def release_matrix(pak: Path, stock: bytes, candidate: bytes, read) -> dict:
    """Check every direct MAX pair against the original and the packed actor tables.

    A normal opener causes its own guard reaction in the model. The experiment
    instead evaluates the state carried into that first contact. Timing is
    supplied by the fixture, never inferred from a duration in the assets.
    """
    error = tr("trial_invalid")
    a, b = (Graph(members(data)[GUARD].read(data)) for data in (stock, candidate))
    controls = {}
    for kind in ("ground", "air"):
        air = kind == "air"
        results = {}
        # If the first contact was ordinary, the follow-up will see action 2
        # regardless of the incoming state. A partner condition is separate.
        for name, previous, partner in (
            ("still_locked", 2, False),
            ("first_free", 1, False),
            ("partner_condition", 1, True),
        ):
            old = route(a, 2, air=air, partner=partner)
            new = route(b, previous, air=air, partner=partner)
            require((old == 49) == partner and (new == 49) == (partner or previous == 2), error)
            results[name] = {"stock_port": old, "candidate_port": new}
        controls[kind] = results

    covered = []
    gaps = []
    tables = rows_checked = 0
    for owner, profile in FRAMES.items():
        windows = []
        pairs, _ = gbc_charge.inspect_timing(
            read_export(pak, Export(*profile)), owner, windows=windows
        )
        gaps.extend([owner, w["motion"]] for w in windows if not w["pairs"])
        if not pairs:
            continue
        original = read_export(pak, Export(*PROFILES[owner]))
        updated = read(menu.entry(owner + "_action"))
        key = owner + "_attack.prm"
        directory = members(original)
        require(directory == members(updated), error)
        require(
            all(v.read(original) == v.read(updated) for k, v in directory.items() if k != key),
            error,
        )
        before, after = (
            {r[1]: r for r in attack_rows(directory[key].read(data))}
            for data in (original, updated)
        )
        require(
            before.keys() == after.keys()
            and {k for k in before if before[k] != after[k]} == pairs.keys(),
            error,
        )
        for opener, follow in pairs.items():
            old, new, end = before[opener], after[opener], before[follow]
            require(
                (old[25], new[25], end[25]) == (0, 5, 5)
                and not (old[33] | end[33]) & 16
                and all(new[i] == (end[i] if i in (25, 29, 44) else old[i]) for i in range(52)),
                error,
            )
            rows_checked += 1
        tables += 1
        for w in windows:
            if w["pairs"]:
                covered.append(
                    {
                        "owner": owner,
                        "motion": w["motion"],
                        "kind": w["kind"],
                        "decision_advance_asset_ticks": [
                            pair["ticks"][1] - pair["ticks"][0] for pair in w["pairs"]
                        ],
                    }
                )
    require((tables, rows_checked, len(covered), len(gaps)) == (68, 142, 145, 10), error)
    return {
        "source": "packed_tables_and_modeled_ports",
        "tables": tables,
        "changed_rows": rows_checked,
        "controls": controls,
        "paired_timelines": covered,
        "unpaired_timelines": gaps,
        "assumes_previous_action_tracks_lock": True,
    }


def scenario(flow: bytes, attack: bytes, timeline: bytes, case: str) -> tuple[dict, list]:
    """Walk the selected routes of the packed test flow and derive the observer inputs."""
    error = tr("trial_invalid")
    directory = members(flow)

    def graph(name):
        return Graph(directory[name].read(flow))

    idle, rush, smash = (graph(k) for k in (stim.IDLE, stim.RUSH, stim.MAX))
    guard, broken = graph(GUARD), graph(BREAK)
    require(case in stim.CASES and idle.node(4)[2] == (46 if case == "neutral" else 39), error)
    for i in (5, 51, 62):
        port = idle.port(i)
        require(
            port[0] == idle.node(4)[1]
            and port[5] == 2
            and idle.predicate(port[4]) == (stim.ACTOR, 2, (0, 0))
            and idle.predicate(port[4] + 1) == (stim.TIME, 2, (184, 0)),
            error,
        )
    samples = [(0, 1)]
    previous = 1
    if case != "neutral":
        trigger = rush.port(10)
        cond = rush.condition(trigger[4] + 1)
        require(
            rush.port(0)[0] == rush.node(27)[1]
            and rush.node(27)[5] == 10
            and trigger[5] == 2
            and rush.condition(trigger[4])[0] == OUTLET_CONDITION
            and cond[:5] == (gbc_charge.GUARDED, 4, 16, 85, 0)
            and struct.unpack_from("<4i", rush.raw, cond[-1]) == (0, 1, 1, 0)
            and rush.node(8)[2] == 46,
            error,
        )
        samples += [(39, 1), (39, 2)]
        if trigger[0] == rush.node(8)[1]:
            require(case == "pressure", error)
            previous = 2
        else:
            require(
                case == "recovered"
                and trigger[0] == rush.node(26)[1]
                and rush.port(21)[0] == rush.node(10)[1]
                and rush.node(10)[5:7] == (25, 1)
                and rush.port(25)[0] == rush.node(8)[1],
                error,
            )
            samples.append((39, 1))
    require(smash.port(0)[0] == smash.node(18)[1], error)
    motion = [
        struct.unpack_from("<I", cmd, 16)[0]
        for cmd in smash.commands(smash.node(18)[7])
        if cmd[:4] == b"MINA"
    ]
    require(motion == [300303], error)
    spans = list(contacts(timeline))
    require([key for key, _, _ in spans] == [200, 201] and spans[0][2] == spans[1][1], error)
    rows = {row[1]: row for row in attack_rows(attack)}
    end_test = smash.condition(smash.port(13)[4])[0]
    require(end_test in (OUTLET_CONDITION, TRUE), error)
    samples.append((46, previous))
    for key, start, _ in spans:
        reaction = rows[key][25]
        samples.append((46, 2))
        if reaction == 0:
            # A stock opener can create its own guard reaction before the finisher.
            require(key == 200 and end_test == OUTLET_CONDITION, error)
            previous = 2
            continue
        require(reaction == 5 and (key == 200) == (end_test == TRUE), error)
        selected = route(guard, previous)
        if selected == 49:
            samples.append((0, stim.HOLD_SIGNAL))
        else:
            require(
                broken.node(2)[2] == stim.BREAK_SIGNAL
                and all(broken.port(i)[0] == broken.node(2)[1] for i in (3, 16, 18, 20, 22)),
                error,
            )
            samples.extend([(46, 123), (0, stim.BREAK_SIGNAL)])
        return {
            "contact_id": key,
            "asset_tick_60hz": gbc_charge.tick(start),
            "assumed_previous_action": previous,
            "decision_port": selected,
            "early_recovery_on_block": end_test == TRUE,
        }, samples
    raise ValueError(error)


def check(local: Path, game: Path, require_locked: bool = False) -> tuple[Path, dict]:
    """Build all six isolated PAKs, read each back, and execute the exact packed Lua."""
    begin = battle_watch.locked()
    require(not require_locked or begin, tr("trial_lock"))
    pak = steam_source(game, full_hash=True)
    exe = REPAK.checked(local)
    frames = read_export(pak, Export(*FRAMES["chr0000"]))
    timeline = members(frames)["chr0000_0300303_SMS_HT.frmd"].read(frames)
    work = folder(local)
    report = {
        "schema": "jfcp-gbc-check-1",
        "build": REFERENCE_BUILD,
        "started_utc": datetime.now(UTC).isoformat(),
        "source": "asset_simulation",
        "game_started": False,
        "live_bouts": 0,
        "lock_samples": [begin],
        "assumptions": {
            "guarded_contacts": True,
            "partner": False,
            "break_window": True,
            "conditional_exit_ready": True,
            "pressure_previous": 2,
            "recovered_previous": 1,
        },
        "checks": [],
    }
    path = work / "checks.json"
    reference = None
    for variant in stim.VARIANTS:
        for case in stim.CASES:
            is_locked = battle_watch.locked()
            report["lock_samples"].append(is_locked)
            require(not require_locked or is_locked, tr("trial_lock"))
            current = work / f"{variant}-{case}"
            current.mkdir()
            journal = probe.Journal.create(current)
            with probe.packed(local, pak, journal, variant, case, False) as (package, count):

                def read(key):
                    return subprocess.check_output([exe, "get", package.path, key], timeout=30)

                flow = read(gbc.ENTRY)
                require(sha(flow) == stim.FLOW_HASHES[variant, case], tr("trial_invalid"))
                if case == "neutral":
                    if variant == "A":
                        reference = flow
                    else:
                        require(reference is not None, tr("trial_invalid"))
                        report["matrix"] = release_matrix(pak, reference, flow, read)
                actions = (
                    read(menu.entry("chr0000_action"))
                    if variant == "B"
                    else read_export(pak, Export(*PROFILES["chr0000"]))
                )
                attack = members(actions)["chr0000_attack.prm"].read(actions)
                trace, samples = scenario(flow, attack, timeline, case)
                scripts = {
                    menu.entry(k): read(menu.entry(k)) for k in (menu.SCRIPT, probe.AI_BINDER)
                }
                raw = probe.simulate(scripts, journal, samples)
                signal = probe.observe(raw, case)
                expected = stim.expected(variant, case)
                require(
                    signal["returned"]
                    and signal["outcome"] == expected
                    and not journal.read()
                    and probe.observe(probe.simulate(scripts, journal, [], 102), case)["reason"]
                    == "story_gate"
                    and probe.observe(probe.simulate(scripts, journal, [], connected=True), case)[
                        "reason"
                    ]
                    == "story_gate",
                    tr("trial_invalid"),
                )

                # Test the very same Lua file operations and one-use permit on
                # Windows, without confusing a simulated input with a live bout.
                def permit():
                    locked = battle_watch.locked()
                    report["lock_samples"].append(locked)
                    require(not require_locked or locked, tr("trial_lock"))
                    journal.allow()

                try:
                    disk = probe.simulate(scripts, journal, samples, disk_permit=permit)
                    require(disk == raw, tr("trial_journal"))
                finally:
                    journal.revoke()
                report["checks"].append(
                    {
                        "variant": variant,
                        "case": case,
                        "entries": count,
                        "expected": expected,
                        "asset_sha256": sha(flow),
                        "disk_handshake_verified": True,
                        **trace,
                        **signal,
                    }
                )
            journal.path.unlink()
            current.rmdir()
            save_json(path, report)
    report["lock_samples"].append(battle_watch.locked())
    report["all_samples_locked"] = all(report["lock_samples"])
    require(not require_locked or report["all_samples_locked"], tr("trial_lock"))
    report["ended_utc"] = datetime.now(UTC).isoformat()
    report["verified"] = True
    save_json(path, report)
    return path, report
