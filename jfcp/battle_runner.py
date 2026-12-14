"""Bounded GBC sessions through Steam, with private reports and verified rollback."""

import tempfile
import time
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

from . import battle_probe as probe, battle_watch as watch
from . import gbc_stimulus as stim
from . import deployment, launch, offline_session as session, save_copy
from .combat import require, steam_source
from .files import save_json
from .game import CONTENT, REFERENCE_BUILD, is_link
from .intro import VIDEO
from .i18n import tr


def folder(local: Path) -> Path:
    root = local / "reports" / "gbc-auto"
    for part in (local / "reports", root):
        require(not part.is_symlink(), tr("builds_link"))
        part.mkdir(exist_ok=True, parents=True)
        require(not is_link(part), tr("builds_link"))
    return Path(tempfile.mkdtemp(prefix="run-", dir=root))


def wait_for_game(
    game: Path,
    log: probe.Journal,
    report: dict,
    earliest: int,
    timeout: int,
    clock=time.monotonic,
    delay=time.sleep,
):
    """Stop only the fresh shipping process belonging to this installation.

    A user who unlocks the desktop can take over. Do not close another
    instance or send input to the lock screen, Steam or any game menu.
    """
    start = clock()
    process = None
    entered = finished = None
    instance_start = None
    previous = b""
    close_at = None
    next_files = 0
    next_progress = 0
    gate = report["require_locked"] or report["wait_for_lock"]
    ready_notice = False
    while True:
        elapsed = clock() - start
        locked_now = watch.locked()
        report["lock_samples"] += 1
        report["all_samples_locked"] &= locked_now
        if "permit_s" in report and finished is None:
            report["battle_lock_samples"] += 1
            report["battle_samples_locked"] &= locked_now
            if gate and not locked_now:
                log.revoke()
        if process is None:
            if deployment.running():
                process = watch.instance(game)
                if process:
                    require(process.created >= earliest, tr("trial_session"))
                    instance_start = elapsed
                    report["process_started_s"] = round(elapsed, 2)
                    report["stop"] = "waiting_for_lobby"
                    print(tr("trial_process", locked_now), flush=True)
            if not process and elapsed >= 120:
                report["stop"] = "steam_timeout"
                break
        elif not deployment.running():
            report["stop"] = "game_exited" if close_at is None else report["stop"]
            break
        if process:
            if elapsed >= next_files:
                for name, path in (
                    ("test_pak", session.folder(game) / session.PAK),
                    ("opening_movie", game / CONTENT / "Movies" / VIDEO),
                ):
                    if name not in report["open_files_s"] and watch.using_file(process, path):
                        report["open_files_s"][name] = round(elapsed, 2)
                next_files = elapsed + 8
            try:
                data = log.read()
            except PermissionError:
                # The in-game writer briefly holds the file on Windows.
                data = previous
            require(data.startswith(previous), tr("trial_journal"))
            if data != previous:
                for key in (
                    "SENSOR",
                    "DESK",
                    "INIT",
                    "READY",
                    "START",
                    "RETURN",
                    "STORY",
                    "EXPIRED",
                ):
                    if (
                        b"\n" + key.encode() + b"\n" in b"\n" + data
                        and key not in report["milestones_s"]
                    ):
                        report["milestones_s"][key] = round(elapsed, 2)
                previous = data
                next_progress = 0
            stages = report["milestones_s"]
            if (
                "READY" in stages
                and "permit_s" not in report
                and close_at is None
                and not stages.keys() & {"STORY", "EXPIRED", "START"}
                and elapsed - instance_start < timeout
            ):
                if not ready_notice:
                    print(
                        tr("trial_ready" if report["wait_for_lock"] else "trial_lobby"), flush=True
                    )
                    ready_notice = True
                report["stop"] = "waiting_for_lock" if gate else "arming"
                if (not gate or locked_now) and (
                    not report["require_locked"] or report["all_samples_locked"]
                ):
                    require(watch.instance(game) == process, tr("trial_session"))
                    if gate and not watch.locked():
                        report["all_samples_locked"] = False
                        delay(1)
                        continue
                    log.allow()
                    report["permit_s"] = round(elapsed, 2)
                    report["battle_lock_samples"] = 1
                    report["battle_samples_locked"] = locked_now
                    report["stop"] = "waiting_for_start"
            if "START" in stages and entered is None:
                require("permit_s" in report, tr("trial_journal"))
                entered = elapsed
                report["stop"] = "waiting_for_return"
                log.revoke()
            if stages.keys() & {"RETURN", "STORY", "EXPIRED"} and finished is None:
                finished = elapsed
            reason = None
            if finished is not None and elapsed - finished >= 5:
                reason = "completed" if "RETURN" in stages else "story_gate"
            elif entered is not None and elapsed - entered >= 120:
                reason = "bout_timeout"
            elif entered is None and elapsed - instance_start >= timeout:
                reason = "lock_timeout" if report["stop"] == "waiting_for_lock" else "entry_timeout"
            if reason and close_at is None:
                report["stop"] = reason
                log.revoke()
                if (report["require_locked"] and not report["all_samples_locked"]) or (
                    report["wait_for_lock"] and not locked_now
                ):
                    report["stop"] = "lock_interrupted"
                    break
                report["exit_requested"] = watch.request_exit(game, process)
                close_at = elapsed
            if close_at is not None and elapsed - close_at >= 25:
                break
        if elapsed >= next_progress:
            report["elapsed_s"] = round(elapsed, 2)
            save_json(log.path.parent / "result.json", report)
            next_progress = elapsed + 10
        delay(1)
    report["elapsed_s"] = round(clock() - start, 2)


def run(
    local: Path,
    game: Path,
    variant: str,
    case: str,
    *,
    require_locked: bool,
    wait_for_lock: bool = False,
    short: bool = False,
    timeout: int = 240,
) -> tuple[Path, dict]:
    require(
        45 <= timeout <= 600
        and not (require_locked and wait_for_lock)
        and variant in stim.VARIANTS
        and case in stim.CASES,
        tr("menu_request"),
    )
    before = watch.locked()
    require(before or not require_locked, tr("trial_lock"))
    with session.acquire(local):
        deployment.closed_game()
        require(session.recorded(local, game) is None, tr("offline_pending"))
        require(launch.installed(local, game) is None, tr("menu_other"))
        launch.check_isolated(local, game, None)
        pak = steam_source(game, full_hash=True)
        work = folder(local)
        log = probe.Journal.create(work)
        dest = work / "result.json"
        report = {
            "schema": "jfcp-gbc-trial-1",
            "source": "steam",
            "build": REFERENCE_BUILD,
            "started_utc": datetime.now(UTC).isoformat(),
            "variant": variant,
            "case": case,
            "wait_for_lock": wait_for_lock,
            "short_intro": short,
            "entry_timeout_s": timeout,
            "battle_samples_locked": None,
            "battle_lock_samples": 0,
            "require_locked": require_locked,
            "all_samples_locked": before,
            "lock_samples": 1,
            "milestones_s": {},
            "open_files_s": {},
            "process_started_s": None,
            "exit_requested": False,
            "cleanup_verified": False,
            "stop": "preparing",
            "outcome": None,
            "verdict": "inconclusive",
        }
        save_json(dest, report)
        print(tr("survey_report", dest), flush=True)
        try:
            with probe.packed(local, pak, log, variant, case, short) as (built, count):
                report.update(archive_sha256=built.checksum, entries=count)
                deployment.closed_game()
                save_copy.capture(local, game)
                launch.check_isolated(local, game, None)
                require(not log.read(), tr("trial_journal"))
                require(not require_locked or watch.locked(), tr("trial_lock"))
                session.publish(local, game, built)
                try:
                    report["stop"] = "waiting_for_steam"
                    save_json(dest, report)
                    print(tr("trial_start"), flush=True)
                    earliest = time.time_ns() // 100 + 116444736000000000
                    launch.start_steam()
                    wait_for_game(game, log, report, earliest, timeout)
                finally:
                    with suppress(OSError, ValueError):
                        log.revoke()
                    # Never unlink a mounted file. If graceful close is declined,
                    # keep ownership until the user exits, as for ordinary play.
                    if deployment.running():
                        print(tr("trial_running"), flush=True)
                        with suppress(OSError):
                            save_json(dest, report)
                    while deployment.running():
                        time.sleep(2)
                    time.sleep(5)
                    session._restore(local, game)
                    report["cleanup_verified"] = session.recorded(local, game) is None
                observation = probe.observe(log.read(), case)
                report.update(observation)
                report["expected"] = stim.expected(variant, case)
                report["verdict"] = verdict(report)
        finally:
            report["ended_utc"] = datetime.now(UTC).isoformat()
            save_json(dest, report)
        return dest, report


def verdict(report: dict) -> str:
    if (
        report["source"] != "steam"
        or report["process_started_s"] is None
        or "permit_s" not in report
        or not {"READY", "START", "RETURN"} <= report["milestones_s"].keys()
        or not (
            report["process_started_s"]
            <= report["milestones_s"]["READY"]
            <= report["permit_s"]
            <= report["milestones_s"]["START"]
            <= report["milestones_s"]["RETURN"]
        )
        or not report["returned"]
        or not report["cleanup_verified"]
        or report["outcome"] not in ("held", "broken")
        or (report["require_locked"] and not report["all_samples_locked"])
        or (
            (report["require_locked"] or report["wait_for_lock"])
            and (not report["battle_samples_locked"] or report["battle_lock_samples"] < 2)
        )
    ):
        return "inconclusive"
    return "matched" if report["outcome"] == report["expected"] else "mismatch"


def execute(local: Path, game: Path, args) -> bool:
    require(args.action in ("check", "run", "suite"), tr("trial_options"))
    if args.action == "check":
        from .battle_check import check

        require(
            not any((args.wait_for_lock, args.short_intro, args.case, args.variant))
            and args.timeout is None,
            tr("trial_options"),
        )
        path, report = check(local, game, args.locked)
        print(tr("trial_checks", len(report["checks"])))
        for row in report["checks"]:
            print(
                f"{row['variant']} · {tr('trial_' + row['case'])} · {tr('trial_' + row['outcome'])}"
            )
        print(tr("survey_report", path))
        return True
    if args.action == "run":
        schedule = [(args.variant or "A", args.case or "neutral")]
    else:
        require(args.case is None and args.variant is None, tr("trial_options"))
        schedule = [(side, case) for case in stim.CASES for side in stim.VARIANTS]
    if args.wait_for_lock:
        print(tr("trial_entry"), flush=True)
    all_matched = True
    for variant, case in schedule:
        print(f"{variant} · {tr('trial_' + case)}", flush=True)
        _, result = run(
            local,
            game,
            variant,
            case,
            require_locked=args.locked,
            wait_for_lock=args.wait_for_lock,
            short=args.short_intro,
            timeout=240 if args.timeout is None else args.timeout,
        )
        print(tr("trial_" + result["verdict"]))
        if result["verdict"] == "inconclusive":
            if result.get("reason") == "no_desk_signal":
                print(
                    tr(
                        "trial_entry_hint"
                        if result.get("process_started_s") is not None
                        else "offline_timeout"
                    )
                )
            elif result.get("reason") == "story_gate":
                print(tr("trial_story"))
            return False
        all_matched &= result["verdict"] == "matched"
    return all_matched
