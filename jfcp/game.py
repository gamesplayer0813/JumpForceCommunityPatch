"""Read-only Steam installation discovery, package checks and local snapshots."""

import os
import re
import stat
import struct
from datetime import UTC, datetime
from pathlib import Path

from .files import digest, read_json, save_json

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
        raise ValueError('Cannot identify one installation. Run setup --game "path to JUMP FORCE".')
    game = matches.pop()
    here = local.resolve()
    if here.is_relative_to(game) or game.is_relative_to(here):
        raise ValueError("Keep the workspace and the game installation separate.")
    return game


def build_id(game: Path) -> str:
    manifest = game.parent.parent / f"appmanifest_{APP_ID}.acf"
    if not manifest.is_file():
        return "unknown"
    fields = dict(re.findall(r'"([^"]+)"\s*"([^"]*)"', manifest.read_text(encoding="utf-8")))
    if fields.get("appid") != APP_ID or fields.get("installdir") != game.name:
        raise ValueError("The Steam app manifest does not match this installation.")
    return fields.get("buildid", "unknown")


def encrypted_index(pak: Path) -> bool:
    """Read the V4 footer only. Never open the index or any game payload."""
    size = pak.stat().st_size
    if size < V4_FOOTER.size:
        raise ValueError(f"Truncated package: {pak.name}")
    with pak.open("rb") as stream:
        stream.seek(-V4_FOOTER.size, os.SEEK_END)
        flag, magic, version, start, length, _ = V4_FOOTER.unpack(stream.read(V4_FOOTER.size))
    if (magic, version) != (0x5A6F12E1, 4) or flag not in (0, 1):
        raise ValueError(f"Expected a UE V4 package: {pak.name}")
    if start < 0 or length <= 0 or start + length != size - V4_FOOTER.size:
        raise ValueError(f"Invalid index bounds: {pak.name}")
    return bool(flag)


def inspect_game(game: Path) -> dict:
    build = build_id(game)
    warnings = []
    if build != REFERENCE_BUILD:
        warnings.append(f"Build differs from reference {REFERENCE_BUILD}. Retest compatibility.")
    if not (game / SHIPPING).is_file():
        raise ValueError("Missing shipping executable.")
    folder = game / PAKS
    encrypted = 0
    for name in sorted(PACKAGES):
        pak = folder / name
        sig = pak.with_suffix(".sig")
        if not sig.is_file() or not sig.stat().st_size:
            raise ValueError(f"Missing or empty signature file: {sig.name}")
        encrypted += encrypted_index(pak)
    expected = {folder / name for name in PACKAGES}
    extra = sorted(
        p.relative_to(folder).as_posix()
        for p in folder.rglob("*")
        if p.is_file() and p.suffix.lower() == ".pak" and p not in expected
    )
    if extra:
        warnings.append(f"Additional packages ({len(extra)}): {', '.join(extra)}")
    launcher = game / "JUMP_FORCE.exe"
    alternate = game / "NoEAC/JUMP_FORCE.noeac.exe"
    if not launcher.is_file():
        warnings.append("No root launcher detected.")
    elif alternate.is_file() and digest(launcher) == digest(alternate):
        warnings.append("Root launcher matches a local alternate launcher. Treat as modified.")
    return {"build": build, "encrypted": encrypted, "warnings": warnings}


def is_link(path: Path) -> bool:
    attrs = getattr(path.lstat(), "st_file_attributes", 0)
    return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT) or path.is_symlink()


def files_under(root: Path):
    """Walk regular files without following links or junctions."""
    if is_link(root) or not root.is_dir():
        raise ValueError(f"Expected a regular directory: {root}")
    for item in sorted(root.iterdir()):
        if is_link(item):
            raise ValueError(f"Refusing to follow a link: {item}")
        if item.is_dir():
            yield from files_under(item)
        elif item.is_file():
            yield item
        else:
            raise ValueError(f"Unexpected filesystem entry: {item}")


def inventory(game: Path) -> dict:
    hashes = {}
    for path in files_under(game):
        before = path.stat()
        if path.suffix.lower() == ".pak":
            print(f"Hashing {path.name} ...", flush=True)
        hashes[path.relative_to(game).as_posix()] = digest(path)
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError(f"File changed during snapshot: {path}")
    return hashes


def snapshot(game: Path, dest: Path) -> None:
    if dest.exists():
        raise FileExistsError(f"Snapshot already exists at {dest}. Use a new name.")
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
    print(f"Saved local SHA-256 snapshot of {len(files)} files to {dest}")
    print("This records the current state. It does not certify a stock install or back up files.")


def verify(game: Path, dest: Path) -> bool:
    reference = read_json(dest)
    expected = reference["sha256"]
    actual = inventory(game)
    changes = []
    if build_id(game) != reference["installation"]["build"]:
        changes.append("Steam build changed")
    for name in sorted(expected.keys() | actual.keys()):
        if name not in actual:
            changes.append(f"removed: {name}")
        elif name not in expected:
            changes.append(f"added: {name}")
        elif actual[name] != expected[name]:
            changes.append(f"changed: {name}")
    print(f"Checked {len(actual)} files. Differences: {len(changes)}")
    for message in changes:
        print(message)
    return not changes
