"""User-initiated Steam launches. Only a known, receipt-backed menu can be exchanged."""

import os
import shutil
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from . import deployment, gbc, menu
from .combat import require, steam_source
from .files import digest, read_json
from .game import APP_ID, PACKAGES, PAKS, is_link
from .i18n import tr


def installed(local: Path, game: Path) -> str | None:
    receipt = local / menu.RECEIPT
    require(not receipt.is_symlink(), tr("wrong_receipt"))
    if not receipt.exists():
        return None
    require(receipt.is_file() and not is_link(receipt), tr("wrong_receipt"))
    record = read_json(receipt)
    start = record.get("kind")
    require(isinstance(start, str) and start in menu.PACKAGES, tr("unknown_receipt"))
    package = menu.PACKAGES[start]
    require(
        record.get("game") == str(game) and package.recognizes(record.get("sha256")),
        tr("wrong_receipt"),
    )
    target = deployment.destination(game, package)
    require(target.is_file() and digest(target) == record["sha256"], tr("altered"))
    return start


def check_isolated(local: Path, game: Path, before: str | None):
    require(not (local / gbc.RECEIPT).exists(), tr("menu_other"))
    expected = deployment.destination(game, menu.PACKAGES[before]) if before else None
    for item in (game / PAKS).rglob("*"):
        if not item.is_file() or item.suffix.lower() != ".pak":
            continue
        require(
            item == expected or (item.parent == game / PAKS and item.name in PACKAGES),
            tr("extras"),
        )


def start_steam():
    # Use the registered Steam handler. Do not choose an executable, edit
    # launch options or interfere with login, cloud sync or anti-cheat.
    try:
        os.startfile(f"steam://run/{APP_ID}")
    except OSError as exc:
        raise ValueError(tr("menu_steam")) from exc


def launch(local: Path, game: Path, route: str, expected: str | None):
    """The client explicitly confirms both the current package and the new route."""
    require(isinstance(route, str) and route in menu.PACKAGES, tr("menu_request"))
    deployment.closed_game()
    before = installed(local, game)
    require(before == expected, tr("wrong_receipt"))
    check_isolated(local, game, before)
    pak = steam_source(game, full_hash=True)
    menu.check_language(game)
    package = menu.PACKAGES[route]
    if before != route or digest(deployment.destination(game, package)) != package.sha256:
        original, ids, report = menu.inspect(pak)
        source = menu.build(local, menu.candidate(pak, original, ids, report, route), route)
        # A build can take several seconds. Check state again before changing files.
        deployment.closed_game()
        require(installed(local, game) == before, tr("wrong_receipt"))
        check_isolated(local, game, before)
        with TemporaryDirectory(dir=local) as temp:
            if before:
                old = menu.PACKAGES[before]
                backup = Path(temp) / old.filename
                shutil.copyfile(deployment.destination(game, old), backup)
                checksum = digest(backup)
                require(old.recognizes(checksum), tr("altered"))
                old = replace(old, sha256=checksum)
                deployment.remove(local, game, menu.PACKAGES, menu.RECEIPT)
            try:
                deployment.install(local, game, source, route, package, menu.RECEIPT)
            except (OSError, ValueError):
                if before:
                    deployment.install(local, game, backup, before, old, menu.RECEIPT)
                raise
    require(installed(local, game) == route, tr("wrong_receipt"))
    # Keep the recorded install if the Steam URL handler fails so it remains
    # removable, even on a delayed or ambiguous handoff to the client.
    start_steam()
