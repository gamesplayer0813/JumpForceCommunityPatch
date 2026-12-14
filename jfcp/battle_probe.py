"""Private GBC instrumentation and positive evidence from the installed training AI."""

import re
import secrets
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from . import gbc_stimulus as stim, menu, menu_lua, offline
from .combat import Export, members, read_export, require, sha
from .files import digest
from .game import CONTENT, is_link
from .i18n import tr
from .menu_data import replace_members
from .packing import pack_checked
from .text_tables import REGISTRY
from .toolchain import REPAK

AI = Export(
    1798859129, 62840, 297734, "97a39d528942d3a30ef15f9b80a667d099b6a4009571ab7a9d1d1983be21d50e"
)
AI_BINDER = "common_action_characterai"
SENSOR = "3010_Training_Guard.lua"
SPARE = "9000_Sample.lua"
LIMIT = 66000
EVENT = re.compile(r"AI ([1-9][0-9]{0,4}) (-1|0|39|46) (-1|0|1|2|123|174|175)")
HEADER = re.compile(rb"JFCP01 [0-9a-f]{32}\n")


def regular(p: Path) -> bool:
    return p.is_file() and not is_link(p) and p.stat().st_nlink == 1


@dataclass(frozen=True)
class Journal:
    path: Path
    grant: bytes

    @classmethod
    def create(cls, folder: Path):
        require(folder.is_dir() and not is_link(folder), tr("builds_link"))
        path = folder.resolve() / "events.log"
        grant = b"JFCP01 " + secrets.token_hex(16).encode("ascii") + b"\n"
        with path.open("xb") as dest:
            dest.write(grant)
        return cls(path, grant)

    def read(self) -> bytes:
        require(regular(self.path), tr("trial_journal"))
        with self.path.open("rb") as source:
            data = source.read(LIMIT + 1)
        require(len(data) <= LIMIT and data.startswith(self.grant), tr("trial_journal"))
        return data[len(self.grant) :]

    @property
    def permit(self) -> Path:
        return self.path.with_suffix(".log.go")

    def allow(self) -> None:
        records = self.read().splitlines()
        require(
            [r for r in records if r != b"SENSOR"] == [b"DESK", b"INIT", b"READY"],
            tr("trial_journal"),
        )
        with self.permit.open("xb") as dest:
            dest.write(self.grant)

    def revoke(self) -> None:
        if self.permit.exists() or self.permit.is_symlink():
            require(
                regular(self.permit)
                and self.permit.stat().st_size == len(self.grant)
                and self.permit.read_bytes() == self.grant,
                tr("trial_journal"),
            )
            self.permit.unlink()

    def source(self, module: str) -> bytes:
        require(module in ("ai", "lobby") and HEADER.fullmatch(self.grant), tr("trial_journal"))
        path = self.path.as_posix()
        require(
            path.isascii() and not path.startswith("//") and self.path.is_absolute(),
            tr("trial_path"),
        )
        # Encode every path byte as data in a quoted Lua literal.
        escaped = "".join(f"\\{x:03d}" for x in path.encode("ascii")).encode("ascii")
        code = Path(__file__).with_name("trial_signal.lua").read_bytes()
        code = code.replace(b"__JFCP_JOURNAL__", escaped)
        code = code.replace(b"__JFCP_GRANT__", self.grant.rstrip(b"\n") + b"\\n")
        extra = Path(__file__).with_name(f"trial_{module}.lua").read_bytes()
        return (code + b"\n" + extra).replace(b"\r\n", b"\n")


def instruments(pak: Path, log: Journal) -> dict[str, bytes]:
    require(not log.read(), tr("trial_journal"))
    registry = read_export(pak, REGISTRY)
    for name in (AI_BINDER, "resident_param", "common_action_flow"):
        require(f"/Game/Game/{name}\0".encode() in registry, tr("lab_layout"))
    scripts, npcs, _ = menu.inspect(pak)
    desk = menu_lua.wrap_desk(scripts, npcs, log.source("lobby"))
    original = read_export(pak, AI)
    directory = members(original)
    require(
        directory[SENSOR].identifier == 13010 and directory[SPARE].identifier == 19000,
        tr("lab_layout"),
    )
    guard = directory[SENSOR].read(original)
    updated = menu_lua.compile_menu(guard, log.source("ai"))
    # Only the lab's guard AI runs. Retain the installed guard callback.
    padding = menu_lua.vacant_chunk(directory[SPARE].size + len(guard) - len(updated))
    ai = replace_members(original, {SENSOR: updated, SPARE: padding})
    return {
        menu.entry(menu.SCRIPT): desk,
        menu.entry(AI_BINDER): ai,
        menu.entry("resident_param"): stim.arena(pak),
    }


@contextmanager
def packed(local: Path, pak: Path, log: Journal, variant: str, case: str, short: bool):
    """Build under the private run folder. Never reuse a previous run's log or PAK."""
    data = instruments(pak, log)
    combat = stim.combat(pak, variant, case)
    require(not data.keys() & combat.keys(), tr("lab_layout"))
    data.update(combat)
    with tempfile.TemporaryDirectory(dir=log.path.parent) as temporary:
        root = Path(temporary)
        stage = root / "stage"
        archive = root / offline.FILENAME
        for name, blob in data.items():
            target = stage / name
            require(
                target.parent == stage / CONTENT / "Game" and target.suffix == ".uexp",
                tr("lab_layout"),
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(blob)
        pack_checked(REPAK.checked(local), stage, archive, {k: sha(v) for k, v in data.items()})
        options = offline.Options("gbc-lab", guard=variant == "B", short=short)
        yield offline.Build(archive, digest(archive), options), len(data)


def observe(raw: bytes, case: str) -> dict:
    """Score one complete attack at most. Absence of a break is never evidence of a block."""
    require(case in stim.CASES and len(raw) <= LIMIT, tr("trial_journal"))
    report = {"outcome": None, "reason": "no_desk_signal", "events": [], "returned": False}
    phase = "boot"
    last_tick = 0
    rush = initial_block = release = False
    last_attack = None
    outcome = None
    for line in raw.decode("ascii").splitlines():
        if not line or len(line) > 48:
            raise ValueError(tr("trial_journal"))
        event = EVENT.fullmatch(line)
        if line == "SENSOR" and phase != "closed":
            # The AI module and the lobby can load in either order.
            report["sensor_loaded"] = True
        elif event:
            tick, attack, defense = map(int, event.groups())
            require(phase == "battle" and last_tick < tick <= 20000, tr("trial_journal"))
            last_tick = tick
            if not outcome:
                if attack == 39:
                    if case == "neutral" or release or (rush and last_attack != 39):
                        report["reason"] = "unexpected_sequence"
                        return report
                    rush = True
                    if defense == 2:
                        initial_block = True
                if attack == 46:
                    if release and last_attack != 46:
                        report["reason"] = "unexpected_sequence"
                        return report
                    if case != "neutral" and not (rush and initial_block):
                        report["reason"] = "opener_unconfirmed"
                        return report
                    release = True
                report["reason"] = "no_exit_signal" if release else "no_release_signal"
            if defense in (123, stim.BREAK_SIGNAL, stim.HOLD_SIGNAL):
                observed = "held" if defense == stim.HOLD_SIGNAL else "broken"
                if not release or (outcome and outcome != observed):
                    report["reason"] = "ambiguous_signal"
                    return report
                outcome = observed
                report["reason"] = "exit_observed"
            last_attack = attack
        elif line == "DESK" and phase == "boot":
            phase = "desk"
            report["reason"] = "desk_not_initialized"
        elif line == "INIT" and phase == "desk":
            phase = "init"
            report["reason"] = "lobby_not_ready"
        elif line == "READY" and phase == "init":
            phase = "ready"
            report["reason"] = "waiting_for_permit"
        elif line in ("STORY", "EXPIRED") and phase in ("init", "ready"):
            phase = "closed"
            report["reason"] = "story_gate" if line == "STORY" else "permit_expired"
        elif line == "START" and phase == "ready":
            phase = "battle"
            report["reason"] = "no_ai_signal"
        elif line == "RETURN" and phase == "battle":
            phase = "closed"
            report["returned"] = True
        elif line == "SENSOR_ERROR" and phase == "battle":
            report["reason"] = "sensor_error"
            return report
        else:
            raise ValueError(tr("trial_journal"))
        report["events"].append(line)
    report["outcome"] = outcome
    return report


def simulate(
    entries: dict,
    log: Journal,
    samples,
    chapter: int = 103,
    allow_at: int = 20,
    *,
    disk_permit=None,
    connected=False,
) -> bytes:
    """Use synthetic events with the packaged callbacks. Optionally exercise the file protocol."""
    desk, ai = entries[menu.entry(menu.SCRIPT)], entries[menu.entry(AI_BINDER)]
    directory = members(desk)
    lua = menu_lua.runtime()
    result = lua.execute(
        Path(__file__).with_name("trial_check.lua").read_bytes(),
        directory[menu_lua.DESK].read(desk),
        members(ai)[SENSOR].read(ai),
        *(
            directory[key].read(desk)
            for key in (
                "0000_System.lua",
                "1000_ProxyApiWrapper.lua",
                "1006_Network.lua",
                "2000_LuaApi.lua",
            )
        ),
        log.path.as_posix().encode("ascii"),
        log.grant,
        lua.table_from([lua.table_from(row) for row in samples]),
        chapter,
        allow_at,
        disk_permit,
        connected,
    )
    return log.read() if disk_permit else result
