"""Shared, receipt-based installation and rollback of private Steam experiments."""

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from .combat import require, sha
from .files import digest, read_json, save_json
from .game import CONTENT, PACKAGES, PAKS, is_link
from .i18n import tr
from .packing import pack_checked
from .platforms import require_windows11
from .toolchain import REPAK


@dataclass(frozen=True)
class Package:
    filename: str
    binder: str
    sha256: str
    previous: tuple[str, ...] = ()

    def recognizes(self, checksum: str) -> bool:
        return checksum == self.sha256 or checksum in self.previous


def build(
    local: Path, package: Package, payloads: dict[str, bytes], expected: dict[str, str]
) -> Path:
    """Pack only declared split exports against the installed original headers."""
    require(
        payloads and {path: sha(data) for path, data in payloads.items()} == expected,
        tr("candidate_unknown"),
    )
    exe = REPAK.checked(local)
    builds = local / "builds"
    builds.mkdir(exist_ok=True, parents=True)
    require(not is_link(builds), tr("builds_link"))
    # Version the private cache for multi-file packages. The game always
    # sees the same route filename, so different builds cannot stack.
    if len(expected) > 1:
        builds = builds / package.sha256[:16]
        builds.mkdir(exist_ok=True)
        require(not is_link(builds), tr("builds_link"))
    target = builds / package.filename
    with TemporaryDirectory(dir=builds) as temp:
        stage = Path(temp) / "stage"
        for name, data in payloads.items():
            path = Path(name)
            require(
                path.parent == CONTENT / "Game" and path.suffix == ".uexp",
                tr("candidate_unknown"),
            )
            item = stage / path
            item.parent.mkdir(parents=True, exist_ok=True)
            item.write_bytes(data)
        output = Path(temp) / package.filename
        pack_checked(exe, stage, output, expected)
        require(digest(output) == package.sha256, tr("archive_hash"))
        require(not target.is_symlink(), tr("linked_build"))
        if target.exists():
            require(not is_link(target) and digest(target) == package.sha256, tr("build_unknown"))
        elif os.name == "nt":
            output.rename(target)
        else:
            os.link(output, target)
    return target


def destination(game: Path, package: Package) -> Path:
    root = game
    for name in (*PAKS.parts, "~mods"):
        root /= name
        require(
            not root.is_symlink() and (not root.exists() or (root.is_dir() and not is_link(root))),
            tr("game_link"),
        )
    target = root / package.filename
    require(
        not target.is_symlink() and (not target.exists() or not is_link(target)),
        tr("linked_mod"),
    )
    return target


def running() -> bool:
    require_windows11()
    tool = Path(os.environ["SYSTEMROOT"]) / "System32/tasklist.exe"
    tasks = subprocess.run([tool, "/FO", "CSV", "/NH"], check=True, capture_output=True, timeout=15)
    return b"jump_force" in tasks.stdout.lower()


def closed_game() -> None:
    require(not running(), tr("close_game"))


def require_unsigned_support(game: Path) -> None:
    """Block unsigned PAKs on the signed retail client, including missing companions."""
    from .game import SHIPPING

    signed = any((game / PAKS / name).with_suffix(".sig").exists() for name in PACKAGES)
    require(not signed and not (game / SHIPPING).exists(), tr("signed_steam"))


def install(
    local: Path, game: Path, source: Path, kind: str, package: Package, receipt_name: str
) -> None:
    """Never overwrite an existing package, even one with the same name."""
    require_unsigned_support(game)
    target = destination(game, package)
    receipt = local / receipt_name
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


def remove(local: Path, game: Path, packages: dict[str, Package], receipt_name: str) -> None:
    """Remove only a recorded local experiment. No input-supplied paths are used."""
    receipt = local / receipt_name
    require(receipt.is_file() and not is_link(receipt), tr("no_receipt"))
    record = read_json(receipt)
    kind = record.get("kind")
    require(isinstance(kind, str) and kind in packages, tr("unknown_receipt"))
    package = packages[kind]
    target = destination(game, package)
    require(
        record.get("game") == str(game) and package.recognizes(record.get("sha256")),
        tr("wrong_receipt"),
    )
    if target.exists():
        require(digest(target) == record["sha256"], tr("altered"))
        target.unlink()
    if (
        record.get("created_dir") is True
        and target.parent.exists()
        and not any(target.parent.iterdir())
    ):
        target.parent.rmdir()
    receipt.unlink()
    print(tr("uninstalled"))
