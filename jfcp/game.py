"""Read-only Steam installation discovery, package checks and local snapshots."""

import os
import re
import stat
import struct
from datetime import UTC, datetime
from pathlib import Path

from .files import digest, read_json, save_json
from .i18n import tr

APP_ID = "816020"
REFERENCE_BUILD = "8523149"
SHIPPING = Path("JUMP_FORCE/Binaries/Win64/JUMP_FORCE-Win64-Shipping.exe")
CONTENT = Path("JUMP_FORCE/Content")
PAKS = CONTENT / "Paks"
SAMPLE = CONTENT / "Movies/SkillAsset/0.uasset"
PACKAGES = {
    f"pakchunk{chunk}-WindowsNoEditor{suffix}.pak"
    for chunk in (0, 1)
    for suffix in ("", "_0_P", "_1_P")
}
V4_FOOTER = struct.Struct("<BIIqq20s")


def steam_libraries():
    """Discover Steam roots from Windows registration and libraryfolders.vdf."""
    roots = [Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Steam"]
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                roots.insert(0, Path(winreg.QueryValueEx(key, "SteamPath")[0]))
        except OSError:
            pass
    for root in dict.fromkeys(roots):
        yield root
        vdf = root / "steamapps/libraryfolders.vdf"
        if vdf.is_file():
            for name in re.findall(r'"path"\s*"([^"]+)"', vdf.read_text(encoding="utf-8")):
                yield Path(name.replace("\\\\", "\\"))


def locate(local: Path, explicit: Path | None = None) -> Path:
    config = local / "config.json"
    if explicit:
        candidates = [explicit]
    elif config.is_file():
        candidates = [Path(read_json(config)["game"])]
    else:
        candidates = [root / "steamapps/common/JUMP FORCE" for root in steam_libraries()]
    matches = {p.resolve() for p in candidates if (p / SHIPPING).is_file()}
    if len(matches) != 1:
        raise ValueError(tr("locate"))
    game = matches.pop()
    here = local.resolve()
    if here.is_relative_to(game) or game.is_relative_to(here):
        raise ValueError(tr("separate"))
    return game


def build_id(game: Path) -> str:
    manifest = game.parent.parent / f"appmanifest_{APP_ID}.acf"
    if not manifest.is_file():
        return "unknown"
    fields = dict(re.findall(r'"([^"]+)"\s*"([^"]*)"', manifest.read_text(encoding="utf-8")))
    if fields.get("appid") != APP_ID or fields.get("installdir") != game.name:
        raise ValueError(tr("manifest"))
    return fields.get("buildid", "unknown")


def encrypted_index(pak: Path) -> bool:
    """Read the V4 footer only. Never open the index or any game payload."""
    size = pak.stat().st_size
    if size < V4_FOOTER.size:
        raise ValueError(tr("short_pak", pak.name))
    with pak.open("rb") as stream:
        stream.seek(-V4_FOOTER.size, os.SEEK_END)
        flag, magic, version, start, length, _ = V4_FOOTER.unpack(stream.read(V4_FOOTER.size))
    if (magic, version) != (0x5A6F12E1, 4) or flag not in (0, 1):
        raise ValueError(tr("pak_format", pak.name))
    if start < 0 or length <= 0 or start + length != size - V4_FOOTER.size:
        raise ValueError(tr("pak_bounds", pak.name))
    return bool(flag)


def inspect_game(game: Path) -> dict:
    build = build_id(game)
    warnings = []
    if build != REFERENCE_BUILD:
        warnings.append(tr("build_changed", REFERENCE_BUILD))
    if not (game / SHIPPING).is_file():
        raise ValueError(tr("missing_game"))
    folder = game / PAKS
    encrypted = 0
    for name in sorted(PACKAGES):
        pak = folder / name
        sig = pak.with_suffix(".sig")
        if not sig.is_file() or not sig.stat().st_size:
            raise ValueError(tr("missing_sig", sig.name))
        encrypted += encrypted_index(pak)
    expected = {folder / name for name in PACKAGES}
    extra = sorted(
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() == ".pak" and p not in expected
    )
    if extra:
        warnings.append(tr("extra_paks", len(extra), ", ".join(extra)))
    launcher = game / "JUMP_FORCE.exe"
    alternate = game / "NoEAC/JUMP_FORCE.noeac.exe"
    if not launcher.is_file():
        warnings.append(tr("missing_launcher"))
    elif alternate.is_file() and digest(launcher) == digest(alternate):
        warnings.append(tr("alt_launcher"))
    return {"build": build, "encrypted": encrypted, "warnings": warnings}


def is_link(path: Path) -> bool:
    attrs = getattr(path.lstat(), "st_file_attributes", 0)
    return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT) or path.is_symlink()


def files_under(root: Path):
    """Walk regular files without following links or junctions."""
    if is_link(root) or not root.is_dir():
        raise ValueError(tr("folder", root))
    for item in sorted(root.iterdir()):
        if is_link(item):
            raise ValueError(tr("linked", item))
        if item.is_dir():
            yield from files_under(item)
        elif item.is_file():
            yield item
        else:
            raise ValueError(tr("entry", item))


def inventory(game: Path) -> dict:
    hashes = {}
    for path in files_under(game):
        before = path.stat()
        if path.suffix.lower() == ".pak":
            print(tr("hashing", path.name), flush=True)
        hashes[path.relative_to(game).as_posix()] = digest(path)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError(tr("snapshot_race", path))
    return hashes


def snapshot(game: Path, dest: Path) -> None:
    if dest.exists():
        raise FileExistsError(tr("snapshot_exists", dest))
    details = inspect_game(game)
    files = inventory(game)
    save_json(
        dest,
        {
            "created_utc": datetime.now(UTC).isoformat(),
            "installation": details,
            "sha256": files,
        },
    )
    print(tr("snapshot_saved", len(files), dest))
    print(tr("snapshot_notice"))


def verify(game: Path, dest: Path) -> bool:
    reference = read_json(dest)
    expected = reference["sha256"]
    actual = inventory(game)
    changes = []
    if build_id(game) != reference["installation"]["build"]:
        changes.append(tr("build_mismatch"))
    for name in sorted(expected.keys() | actual.keys()):
        if name not in actual:
            changes.append(tr("removed", name))
        elif name not in expected:
            changes.append(tr("added", name))
        elif actual[name] != expected[name]:
            changes.append(tr("changed", name))
    print(tr("verification", len(actual), len(changes)))
    for message in changes:
        print(message)
    return not changes
