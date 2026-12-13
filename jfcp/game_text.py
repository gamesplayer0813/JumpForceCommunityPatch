"""Prefer the installed UE text resources. No changes to the game, Steam, or voice assets."""

import base64
import binascii
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from .combat import require, sha, steam_source
from .deployment import closed_game
from .files import read_json, save_json
from .game import APP_ID, is_link
from .i18n import normalize, tr
from .text_ini import Settings
from .text_tables import PROFILES, audit, read_language

CONFIG = Path("JUMP_FORCE/Saved/Config/WindowsNoEditor/GameUserSettings.ini")


def steam_languages(game: Path) -> tuple[str | None, str | None]:
    """Steam can keep the previous mounted language after a selection changes."""
    manifest = game.parent.parent / f"appmanifest_{APP_ID}.acf"
    text = manifest.read_text(encoding="utf-8")

    def language(section):
        group = re.search(rf'"{section}"\s*\{{([^{{}}]*)\}}', text, re.I)
        if group:
            entry = re.search(r'"language"\s*"([^"]+)"', group[1], re.I)
            if entry:
                return entry[1]
        return None

    return language("UserConfig"), language("MountedConfig")


def preferences(game: Path) -> tuple[str | None, str | None]:
    selected, mounted = steam_languages(game)
    return selected or mounted, Settings.read(file_data(config_path()) or b"").language


def config_path() -> Path:
    # Prefer the Windows user location, including redirected user profiles.
    root = Path(os.environ["LOCALAPPDATA"])
    standard = Path.home() / "AppData/Local"
    if not (root / CONFIG).exists() and (standard / CONFIG).is_file():
        root = standard
    return root / CONFIG


def file_data(path: Path) -> bytes | None:
    for item in (path, *list(path.parents)[:4]):
        require(not item.is_symlink() and (not item.exists() or not is_link(item)), tr("ini_link"))
    if not path.exists():
        return None
    require(path.is_file() and path.stat().st_size <= 4 * 1024 * 1024, tr("ini_size"))
    return path.read_bytes()


def write_if_unchanged(path: Path, before: bytes | None, after: bytes | None) -> None:
    if after is None:
        require(before is not None and file_data(path) == before, tr("ini_race"))
        path.unlink()
        return
    path.parent.mkdir(exist_ok=True, parents=True)
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(after)
            stream.flush()
            os.fsync(stream.fileno())
        require(file_data(path) == before, tr("ini_race"))
        if before is None and os.name == "nt":
            temp.rename(path)
        else:
            temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def original_data(record: dict, path: Path) -> bytes | None:
    require(
        record.get("path") == str(path)
        and isinstance(record.get("code"), str)
        and record["code"] in PROFILES
        and isinstance(record.get("applied_sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", record["applied_sha256"]) is not None
        and isinstance(record.get("external_edits"), bool),
        tr("ini_record"),
    )
    try:
        data = base64.b64decode(record["original"], validate=True)
    except (KeyError, TypeError, ValueError, binascii.Error) as exc:
        raise ValueError(tr("ini_record")) from exc
    require(sha(data) == record.get("original_sha256"), tr("ini_record"))
    require(
        record.get("existed") is True or (record.get("existed") is False and not data),
        tr("ini_record"),
    )
    return data if record["existed"] else None


def update(path: Path, local: Path, code: str | None, *, preview: bool = False) -> None:
    """Apply or remove our Language key. Never clobber subsequently edited settings."""
    receipt = local / "game-text/restore.json"
    require(
        not receipt.is_symlink() and (not receipt.exists() or not is_link(receipt)), tr("ini_link")
    )
    before = file_data(path)
    current = Settings.read(before or b"")
    previous = read_json(receipt) if receipt.exists() else None
    external_edits = False
    if previous is not None:
        original = original_data(previous, path)
        # Steam 3.02 can regenerate the exact pre-test file on shutdown.
        # In that case restore needs only to retire our receipt.
        if before == original and code is None:
            require(file_data(path) == original, tr("ini_race"))
            receipt.unlink()
            print(tr("ini_restored"))
            return
        require(
            before == original or current.language == PROFILES[previous["code"]][1],
            tr("ini_conflict"),
        )
        # Once anything else changed, never replace the whole file with the old
        # snapshot, even after a subsequent language selection.
        external_edits = before != original and (
            previous.get("external_edits", False)
            or sha(before or b"") != previous["applied_sha256"]
        )
    else:
        original = before
    if code is None:
        require(previous is not None, tr("ini_no_backup"))
        if not external_edits:
            after = original
        else:
            old = Settings.read(original or b"")
            after = current.render(old.language, remove_section=old.section is None)
        write_if_unchanged(path, before, after)
        receipt.unlink()
        print(tr("ini_restored"))
        return

    culture = PROFILES[code][1]
    after = current.render(culture)
    require(Settings.read(after).language == culture, tr("ini_verify"))
    if preview:
        print(tr("ini_preview", path, culture))
        return
    if after == before:
        print(tr("ini_already", culture))
        return
    record = {
        "path": str(path),
        "code": code,
        "existed": original is not None,
        "original": base64.b64encode(original or b"").decode("ascii"),
        "original_sha256": sha(original or b""),
        "applied_sha256": sha(after),
        "external_edits": external_edits,
    }
    save_json(receipt, record)
    try:
        write_if_unchanged(path, before, after)
    except (OSError, ValueError):
        if previous is None:
            receipt.unlink()
        else:
            save_json(receipt, previous)
        raise
    print(tr("ini_changed", culture))


def execute(local: Path, game: Path, action: str, language: str | None) -> None:
    writing = action in ("set", "restore")
    code = normalize(language) if language else None
    if action in ("set", "preview"):
        require(code in PROFILES, tr("text_choose"))
    else:
        require(language is None, tr("text_no_arg"))
    if writing:
        closed_game()
    if action == "restore":
        update(config_path(), local, None)
        return
    pak = steam_source(game, full_hash=False)
    if action == "audit":
        audit(pak, local)
    elif action == "status":
        cfg = config_path()
        preferred, setting = preferences(game)
        print(tr("text_status", preferred or tr("unknown"), setting or tr("not_set")))
        selected, mounted = steam_languages(game)
        if selected and mounted and selected != mounted:
            print(tr("text_mounted", mounted))
        print(tr("ini_location", cfg))
        print(
            tr("ini_backup_yes")
            if (local / "game-text/restore.json").exists()
            else tr("ini_backup_no")
        )
    else:
        read_language(pak, code)
        update(config_path(), local, code, preview=action == "preview")
    print(tr("text_caveat"))
