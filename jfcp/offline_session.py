"""Stage one verified local mod pair and remove it when Steam finishes the session."""

import contextvars
import errno
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from . import battle_lab, deployment, intro, launch, offline, save_copy
from .combat import require
from .files import digest, read_json
from .game import CONTENT, PAKS, REFERENCE_BUILD, is_link
from .i18n import tr

RECEIPT = "offline-session.json"
LOCK = "offline-session.lock"
MOD_FOLDER = "JFCP_Session"
PAK = offline.FILENAME
COMPANION = Path(PAK).with_suffix(".sig").name
# Unverum-style local companion layout. This is not a publisher signature for
# our archive. Never modify the original or distribute either local file.
SOURCE = "pakchunk0-WindowsNoEditor.sig"
SOURCE_HASH = "a6a06581dc4e9f12f339c6c65b8717c6a3881330018c4794b5f664f47cc8612d"


def folder(game: Path) -> Path:
    path = game
    for segment in (*PAKS.parts, "~mods", MOD_FOLDER):
        path /= segment
        require(
            not path.is_symlink() and (not path.exists() or (path.is_dir() and not is_link(path))),
            tr("game_link"),
        )
    return path


def ordinary(path: Path) -> bool:
    return path.is_file() and not is_link(path) and path.stat().st_nlink == 1


def acquire(local: Path):
    """Keep one OS lock through Steam startup, gameplay and cleanup, even across tabs."""
    local.mkdir(parents=True, exist_ok=True)
    path = local / LOCK
    require(not path.is_symlink() and (not path.exists() or ordinary(path)), tr("wrong_receipt"))
    handle = path.open("a+b", buffering=0)
    try:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            # Test fixtures also run on Linux.
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        handle.close()
        if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            raise BlockingIOError(tr("offline_busy")) from exc
        raise
    return handle


def occupied(local: Path) -> bool:
    if not (local / LOCK).exists():
        return False
    try:
        with acquire(local):
            return False
    except BlockingIOError:
        return True


def recorded(local: Path, game: Path) -> dict | None:
    receipt = local / RECEIPT
    require(not receipt.is_symlink(), tr("wrong_receipt"))
    if not receipt.exists():
        require(not folder(game).exists(), tr("offline_unowned"))
        return None
    require(ordinary(receipt), tr("wrong_receipt"))
    data = read_json(receipt)
    require(
        data.get("game") == str(game)
        and data.get("build") == REFERENCE_BUILD
        and isinstance(data.get("sha256"), str)
        and re.fullmatch(r"[a-f0-9]{64}", data["sha256"])
        and type(data.get("parent_created")) is bool
        and type(data.get("restore_intro")) is bool
        and data.get("companion") == SOURCE_HASH,
        tr("wrong_receipt"),
    )
    return data


def reserve(local: Path, data: dict) -> None:
    """Create a complete receipt before publishing the pair. No replacement."""
    with tempfile.TemporaryDirectory(dir=local) as temp:
        staged = Path(temp) / RECEIPT
        staged.write_text(json.dumps(data), encoding="utf-8")
        receipt = local / RECEIPT
        if os.name == "nt":
            staged.rename(receipt)
        else:
            os.link(staged, receipt)


def restore(local: Path, game: Path) -> bool:
    with acquire(local):
        return _restore(local, game)


def _restore(local: Path, game: Path) -> bool:
    """Recover even if interrupted after only one file was removed."""
    deployment.closed_game()
    data = recorded(local, game)
    if data is None:
        return False
    directory = folder(game)
    known = {PAK: data["sha256"], COMPANION: SOURCE_HASH}
    if directory.exists():
        for item in directory.iterdir():
            require(
                item.name in known and ordinary(item) and digest(item) == known[item.name],
                tr("altered"),
            )
        deployment.closed_game()
        for name in known:
            target = directory / name
            if target.exists():
                require(ordinary(target) and digest(target) == known[name], tr("altered"))
                target.unlink()
        directory.rmdir()
    if data["parent_created"] and directory.parent.exists() and not any(directory.parent.iterdir()):
        directory.parent.rmdir()
    if data["restore_intro"]:
        intro.update(game, "restore")
    (local / RECEIPT).unlink()
    return True


def publish(local: Path, game: Path, built: offline.Build) -> None:
    deployment.closed_game()
    require(recorded(local, game) is None, tr("offline_pending"))
    directory = folder(game)
    companion = game / PAKS / SOURCE
    require(ordinary(companion) and digest(companion) == SOURCE_HASH, tr("offline_companion"))
    require(ordinary(built.path) and digest(built.path) == built.checksum, tr("archive_hash"))
    movie = intro.status(game) if built.options.short else None
    require(movie != "interrupted", tr("intro_conflict"))
    shorten = movie == "original"
    data = {
        "game": str(game),
        "build": REFERENCE_BUILD,
        "sha256": built.checksum,
        "companion": SOURCE_HASH,
        "parent_created": not directory.parent.exists(),
        "restore_intro": shorten,
    }
    # Stage outside Paks, on the same filesystem. UE never sees a half-written pair.
    with tempfile.TemporaryDirectory(dir=game / CONTENT) as temp:
        stage = Path(temp) / MOD_FOLDER
        stage.mkdir()
        for src, name, expected in (
            (companion, COMPANION, SOURCE_HASH),
            (built.path, PAK, built.checksum),
        ):
            shutil.copyfile(src, stage / name)
            require(digest(stage / name) == expected, tr("stage_mismatch"))
        reserve(local, data)
        try:
            if shorten:
                intro.update(game, "short")
            deployment.closed_game()
            directory.parent.mkdir(exist_ok=True)
            require(not folder(game).exists(), tr("offline_unowned"))
            stage.rename(directory)
        except BaseException:
            if not directory.exists():
                _restore(local, game)
            raise


def prepare(local: Path, game: Path, options: offline.Options) -> offline.Build:
    deployment.closed_game()
    require(recorded(local, game) is None, tr("offline_pending"))
    require(launch.installed(local, game) is None, tr("menu_other"))
    launch.check_isolated(local, game, None)
    build = offline.build(local, game, options)
    deployment.closed_game()
    save_copy.capture(local, game)
    launch.check_isolated(local, game, None)
    publish(local, game, build)
    return build


def wait_until_exit(active, delay=time.sleep, timeout=120):
    """Allow a Steam bootstrap process to hand over to the actual game."""
    for _ in range(timeout):
        if active():
            break
        delay(1)
    else:
        raise ValueError(tr("offline_timeout"))
    while True:
        while active():
            delay(2)
        delay(5)
        if not active():
            return


class Session:
    """Server requests remain short. The watcher retains ownership after the tab closes."""

    def __init__(self, local: Path, game: Path):
        self.local, self.game = local, game
        self.state = "idle"
        self.error = ""
        self.worker = None

    def status(self):
        if self.state in ("starting", "active", "restoring"):
            return {"state": self.state}
        if occupied(self.local):
            return {"state": "active"}
        if recorded(self.local, self.game):
            return {"state": "recover", "error": self.error}
        return {"state": self.state, "error": self.error}

    def start(self, options: offline.Options, background=False):
        require(self.state not in ("starting", "active", "restoring"), tr("offline_pending"))
        lease = acquire(self.local)
        self.error = ""
        self.state = "starting"
        prepared = False
        try:
            prepare(self.local, self.game, options)
            prepared = True
            launch.start_steam()
            if background:
                context = contextvars.copy_context()
                self.worker = threading.Thread(
                    target=context.run, args=(self._background, lease), daemon=False
                )
                self.worker.start()
                return
        except BaseException:
            self.state = "failed"
            with lease:
                if prepared:
                    _restore(self.local, self.game)
            raise
        self._watch(lease)

    def _background(self, lease):
        try:
            self._watch(lease)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            self.error = str(exc)
            self.state = "failed"

    def _watch(self, lease):
        def active():
            running = deployment.running()
            if running:
                self.state = "active"
            return running

        with lease:
            try:
                try:
                    wait_until_exit(active)
                finally:
                    self.state = "restoring"
                    _restore(self.local, self.game)
            except BaseException:
                self.state = "failed"
                raise
        self.state = "finished"


def execute(local: Path, game: Path, args):
    if args.action == "restore":
        restore(local, game)
        print(tr("offline_restored"))
        return
    if args.action == "status":
        if occupied(local):
            print(tr("offline_busy"))
            return
        print(tr("offline_pending" if recorded(local, game) else "offline_clear"))
        return
    options = offline.Options(
        args.start, args.text, args.guard, args.tracking, args.pose, args.short_intro
    )
    if args.action == "pair":
        print(tr("lab_saved", offline.pair(local, game, options)))
        return
    if drill := battle_lab.DRILLS.get(options.start):
        group = "B" if options.guard or options.tracking else "A"
        print(tr(drill.prompt, group), flush=True)
    if args.action == "build":
        result = offline.build(local, game, options)
        print(tr("private_pak", result.path))
        return
    print(tr("offline_notice"), flush=True)
    Session(local, game).start(options)
    print(tr("offline_restored"))
