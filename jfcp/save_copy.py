"""Read-only capture of the current Steam installation's last on-disk save."""

import re
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from .combat import require, sha
from .files import digest, read_json, save_json
from .game import APP_ID, REFERENCE_BUILD, build_id, is_link, steam_libraries
from .i18n import tr

SAVE = "JFSaveData.dat"
FOLDER = "save-backups"
MAX_BYTES = 64 * 1024 * 1024


def regular(path: Path) -> bool:
    return path.is_file() and not is_link(path) and path.stat().st_nlink == 1


def locate_save(game: Path) -> Path:
    """Use only the app's last owner. Never search other accounts for a save."""
    require(build_id(game) == REFERENCE_BUILD, tr("steam_build_required", REFERENCE_BUILD))
    manifest = game.parent.parent / f"appmanifest_{APP_ID}.acf"
    owners = re.findall(r'"LastOwner"\s*"(\d{17})"', manifest.read_text("utf-8"), re.I)
    require(len(owners) == 1, tr("save_missing"))
    account = str(int(owners[0]) & 0xFFFFFFFF)
    candidates = set()
    for root in steam_libraries():
        path = root
        for segment in ("userdata", account, APP_ID, "remote"):
            path = path / segment
            if not path.is_dir() or is_link(path):
                break
        else:
            if regular(path / SAVE):
                candidates.add((path / SAVE).resolve())
    require(len(candidates) == 1, tr("save_missing"))
    return candidates.pop()


def stable_bytes(path: Path) -> bytes:
    require(regular(path), tr("save_missing"))
    before = path.stat()
    require(0 < before.st_size <= MAX_BYTES, tr("save_unstable"))
    with path.open("rb") as source:
        data = source.read(before.st_size + 1)
    time.sleep(0.25)
    after = path.stat()
    require(
        regular(path)
        and (before.st_ino, before.st_size, before.st_mtime_ns)
        == (after.st_ino, after.st_size, after.st_mtime_ns)
        and len(data) == after.st_size
        and sha(data) == digest(path),
        tr("save_unstable"),
    )
    return data


def publish(stage: Path, target: Path) -> None:
    """Allow short-lived Windows sharing locks without replacing an existing snapshot."""
    for attempt in range(3):
        if target.exists() or target.is_symlink():
            # A simultaneous capture may have won. The caller verifies both files.
            return
        try:
            stage.rename(target)
            return
        except FileExistsError:
            return
        except PermissionError:
            if attempt == 2:
                raise
            time.sleep(0.1 * (attempt + 1))


def capture(local: Path, game: Path) -> dict:
    """Keep versions by SHA-256. Existing backups and the Steam copy are never replaced."""
    try:
        source = locate_save(game)
        data = stable_bytes(source)
        hashcode = sha(data)
        root = local / FOLDER
        require(not root.is_symlink(), tr("save_storage"))
        root.mkdir(exist_ok=True)
        require(root.is_dir() and not is_link(root), tr("save_storage"))
        target = root / hashcode
        require(not target.is_symlink(), tr("save_storage"))
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=root) as temp:
                stage = Path(temp) / "snapshot"
                stage.mkdir()
                out = stage / SAVE
                with out.open("xb") as stream:
                    stream.write(data)
                require(digest(out) == hashcode and digest(source) == hashcode, tr("save_unstable"))
                save_json(
                    stage / "manifest.json",
                    {
                        "sha256": hashcode,
                        "bytes": len(data),
                        "app": APP_ID,
                        "build": REFERENCE_BUILD,
                        "first_seen_utc": datetime.now(UTC).isoformat(),
                    },
                )
                publish(stage, target)
        require(target.is_dir() and not is_link(target), tr("save_storage"))
        manifest = target / "manifest.json"
        require(regular(manifest) and regular(target / SAVE), tr("save_storage"))
        record = read_json(manifest)
        require(
            record.get("app") == APP_ID
            and record.get("build") == REFERENCE_BUILD
            and record.get("sha256") == hashcode
            and record.get("bytes") == len(data)
            and digest(target / SAVE) == hashcode,
            tr("save_storage"),
        )
        require(regular(source) and digest(source) == hashcode, tr("save_unstable"))
        return record
    except OSError as exc:
        # Avoid surfacing account IDs or platform-specific paths in the browser.
        raise ValueError(tr("save_storage")) from exc
