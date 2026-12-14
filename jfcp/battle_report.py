"""Small local summary. Never copy raw log text, tokens, or machine paths into it."""

import re
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import battle_probe, gbc_stimulus as stim
from .combat import require
from .files import read_json
from .game import REFERENCE_BUILD, is_link
from .i18n import ACTIVE, tr


def date(value: str) -> str:
    stamp = datetime.fromisoformat(value)
    require(stamp.tzinfo is not None, tr("trial_journal"))
    return stamp.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")


def data(path: Path) -> dict:
    require(battle_probe.regular(path) and path.stat().st_size <= 1024 * 1024, tr("trial_journal"))
    return read_json(path)


def simulation(record: dict) -> dict:
    require(
        record["schema"] == "jfcp-gbc-check-1"
        and record["source"] == "asset_simulation"
        and record["verified"] is True
        and record["game_started"] is False
        and record["live_bouts"] == 0
        and len(record["checks"]) == 6
        and isinstance(record["lock_samples"], list)
        and record["lock_samples"]
        and all(type(x) is bool for x in record["lock_samples"]),
        tr("trial_invalid"),
    )
    if "matrix" in record:
        matrix = record["matrix"]
        require(
            (
                matrix["tables"],
                matrix["changed_rows"],
                len(matrix["paired_timelines"]),
                len(matrix["unpaired_timelines"]),
            )
            == (68, 142, 145, 10),
            tr("trial_invalid"),
        )
    found = {}
    for row in record["checks"]:
        key = (row["variant"], row["case"])
        require(
            row["asset_sha256"] == stim.FLOW_HASHES[key]
            and row["returned"] is True
            and row["outcome"] == row["expected"] == stim.expected(*key)
            and key not in found,
            tr("trial_invalid"),
        )
        found[key] = row["outcome"]
    return found


def summarize_live(path: Path, record: dict) -> tuple[list[str], bool]:
    from .battle_runner import verdict

    side, case = record["variant"], record["case"]
    require(
        record["schema"] == "jfcp-gbc-trial-1"
        and record["source"] == "steam"
        and side in stim.VARIANTS
        and case in stim.CASES
        and type(record["lock_samples"]) is int
        and record["lock_samples"] > 0,
        tr("trial_invalid"),
    )
    stages = record["milestones_s"]
    confirmed = False
    outcome = tr("trial_unverified")
    if record["verdict"] in ("matched", "mismatch"):
        # A report with no corroborating stream cannot become a live result.
        journal = path.parent / "events.log"
        if battle_probe.regular(journal) and journal.stat().st_size <= battle_probe.LIMIT:
            raw = journal.read_bytes()
            if battle_probe.HEADER.fullmatch(raw[:40]):
                observed = battle_probe.observe(raw[40:], case)
                confirmed = (
                    observed["events"] == record["events"]
                    and observed["outcome"] == record["outcome"]
                    and observed["returned"]
                    and record["expected"] == stim.expected(side, case)
                    and verdict(record) == record["verdict"]
                )
        if confirmed:
            outcome = tr("trial_" + record["outcome"])
    elif record.get("stop") == "entry_timeout" and "DESK" not in stages:
        outcome = tr("trial_no_desk")
    opened = "test_pak" in record.get("open_files_s", {})
    # Earliest pilot recorded file use in a separate, read-only sample.
    extra = path.parent / "files-open.json"
    if not opened and extra.is_file():
        opened = data(extra).get("test_pak_in_use") is True

    def mark(value):
        return "✓" if value else "—"

    return [
        date(record["started_utc"]),
        side,
        tr("trial_" + case),
        mark(record["all_samples_locked"] is True) + f" ({record['lock_samples']})",
        mark(record["process_started_s"] is not None),
        mark(opened),
        mark("READY" in stages),
        mark("START" in stages),
        outcome,
        mark(record["cleanup_verified"] is True),
    ], confirmed


def render(root: Path) -> str:
    checks, live = [], []
    confirmed = ignored = 0
    for folder in root.glob("run-*"):
        if (
            not folder.is_dir()
            or is_link(folder)
            or not re.fullmatch(r"run-[a-z0-9_-]+", folder.name)
        ):
            continue
        for name in ("checks.json", "result.json"):
            path = folder / name
            if not path.is_file():
                continue
            try:
                record = data(path)
                if record["build"] != REFERENCE_BUILD or "ended_utc" not in record:
                    ignored += 1
                    continue
                if name == "checks.json":
                    found = simulation(record)
                    checks.append((date(record["ended_utc"]), found, record))
                else:
                    line, valid = summarize_live(path, record)
                    live.append(line)
                    confirmed += valid
            except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError):
                ignored += 1
    lines = [
        "# " + tr("trial_report"),
        "",
        f"Steam {REFERENCE_BUILD} · JFCP · gamesplayer0813",
        "",
        "## " + tr("trial_live", confirmed, len(live)),
        "",
        tr("trial_progress_note"),
        "",
    ]
    if live:
        lines += [tr("trial_live_columns"), "|---|---|---|---|---|---|---|---|---|---|"]
        lines += ["| " + " | ".join(row) + " |" for row in sorted(live, reverse=True)]
        lines.append("")
    if ignored:
        lines += [tr("trial_ignored", ignored), ""]
    if checks:
        end, found, record = max(checks, key=lambda x: x[0])
        lines += ["## " + tr("trial_simulation"), "", end + " UTC", "", tr("trial_assumptions"), ""]
        if all(record["lock_samples"]):
            lines += [tr("trial_lock_proof", len(record["lock_samples"])), ""]
        lines += [tr("trial_sim_columns"), "|---|---|---|"]
        for case in stim.CASES:
            values = [tr("trial_" + found[side, case]) for side in stim.VARIANTS]
            lines.append("| " + " | ".join([tr("trial_" + case), *values]) + " |")
        if all(r.get("disk_handshake_verified") is True for r in record["checks"]):
            lines += ["", tr("trial_disk")]
        if "matrix" in record:
            m = record["matrix"]
            lines += [
                "",
                tr(
                    "trial_matrix",
                    m["tables"],
                    m["changed_rows"],
                    len(m["paired_timelines"]),
                    len(m["unpaired_timelines"]),
                ),
            ]
    return "\n".join(lines) + "\n"


def write(local: Path) -> Path:
    root = local / "reports" / "gbc-auto"
    for part in (local / "reports", root):
        require(not part.is_symlink(), tr("builds_link"))
        part.mkdir(exist_ok=True, parents=True)
        require(not is_link(part), tr("builds_link"))
    out = root / f"summary-{ACTIVE.get()}.md"
    require(
        not out.is_symlink() and (not out.exists() or battle_probe.regular(out)), tr("builds_link")
    )
    content = render(root)
    with NamedTemporaryFile(dir=root, delete=False) as stream:
        staged = Path(stream.name)
        stream.write(content.encode("utf-8"))
    try:
        staged.replace(out)
    finally:
        staged.unlink(missing_ok=True)
    return out
