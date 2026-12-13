"""Launch the installed game without installing an unsigned package."""

import os
from pathlib import Path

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
    """A route selects a guide only. Never install an override on Steam 3.02."""
    require(isinstance(route, str) and route in menu.PACKAGES, tr("menu_request"))
    require(expected is None and installed(local, game) is None, tr("menu_other"))
    deployment.closed_game()
    steam_source(game, full_hash=False)
    check_isolated(local, game, None)
    start_steam()
