"""Build a verified, private offline session from the player's local Steam data."""

import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from . import asta, game_overlay, game_text, gbc, gbc_charge, menu
from .combat import require, sha, steam_source
from .files import digest, save_json
from .game import CONTENT, REFERENCE_BUILD, is_link
from .i18n import normalize, tr
from .packing import pack_checked
from .text_tables import PROFILES
from .toolchain import REPAK

ROUTES = tuple(route for route in menu.PACKAGES if route != "online") + ("original",)
TEXT_CHOICES = ("steam", *PROFILES)
FILENAME = "JFCP_Play_9_P.pak"


@dataclass(frozen=True)
class Options:
    start: str = "home"
    text: str = "steam"
    guard: bool = False
    tracking: bool = False
    pose: bool = False
    short: bool = False

    def __post_init__(self):
        require(
            self.start in ROUTES
            and self.text in TEXT_CHOICES
            and all(
                type(value) is bool for value in (self.guard, self.tracking, self.pose, self.short)
            )
            and not (self.pose and (self.guard or self.tracking)),
            tr("menu_request"),
        )

    @classmethod
    def from_request(cls, route, values):
        require(
            isinstance(values, dict) and values.keys() <= {"text", "guard", "tracking", "short"},
            tr("menu_request"),
        )
        return cls(start=route, **values)


@dataclass(frozen=True)
class Build:
    path: Path
    checksum: str
    options: Options


def steam_language(game: Path) -> str | None:
    selected, mounted = game_text.steam_languages(game)
    return normalize(selected or mounted or "")


def plan_text(language: str | None, options: Options) -> str | None:
    if options.text == "steam" or options.text == language:
        return None
    require(language == "en", tr("offline_english"))
    return options.text


def payloads(pak: Path, language: str | None, options: Options) -> tuple[dict, dict]:
    translation = plan_text(language, options)
    quick = options.start != "original"
    report = {
        "steam_build": REFERENCE_BUILD,
        "options": asdict(options),
        "steam_language": language,
    }
    entries = {}
    if quick:
        require(language in PROFILES, tr("menu_language", language or "?"))
        original, roles, stats = menu.inspect(pak)
        entries = menu.candidate(pak, original, roles, stats, options.start)
        expected = {menu.entry(key): value for key, value in menu.PINNED_TEXT.items()}
        expected[menu.entry(menu.SCRIPT)] = menu.PACKAGES[options.start].binder
        require(
            {key: sha(value) for key, value in entries.items()} == expected, tr("candidate_unknown")
        )
    if translation:
        translated, stats = game_overlay.overlay(pak, translation, quick)
        # The translated lobby already includes the 19 menu labels in the chosen language.
        entries.update(translated)
        report["translation"] = stats
    if options.pose:
        entries[gbc.ENTRY], audit = gbc.inspect(pak, True)
        report["pose"] = {"shared": audit["changed_bytes"]}
    if options.guard:
        changed, report["guard"] = gbc_charge.candidate(pak)
        require(not entries.keys() & changed.keys(), tr("charge_layout"))
        entries.update(changed)
    if options.tracking:
        entries[asta.ENTRY], stats = asta.candidate(pak)
        report["tracking"] = stats["homing_experiment"]
    require(bool(entries), tr("offline_empty"))
    report["entries"] = {key: sha(value) for key, value in entries.items()}
    return entries, report


def build(local: Path, game: Path, options: Options) -> Build:
    """The UI cannot provide a package path, content or hash."""
    pak = steam_source(game, full_hash=True)
    language = steam_language(game)
    if options.start != "original":
        menu.check_language(game)
    output, report = payloads(pak, language, options)
    exe = REPAK.checked(local)
    folder = local / "builds"
    require(not folder.is_symlink(), tr("builds_link"))
    folder.mkdir(parents=True, exist_ok=True)
    require(not is_link(folder), tr("builds_link"))
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        stage = Path(temp) / "stage"
        archive = Path(temp) / FILENAME
        for key, content in output.items():
            path = stage / key
            require(
                path.parent == stage / CONTENT / "Game" and path.suffix == ".uexp",
                tr("menu_layout"),
            )
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as dest:
                dest.write(content)
        pack_checked(exe, stage, archive, report["entries"])
        checksum = digest(archive)
        cache = folder / ("session-" + checksum[:20])
        require(not cache.is_symlink(), tr("builds_link"))
        cache.mkdir(exist_ok=True)
        require(not is_link(cache), tr("builds_link"))
        target = cache / FILENAME
        require(not target.is_symlink(), tr("linked_mod"))
        if not target.exists():
            if os.name == "nt":
                archive.rename(target)
            else:
                os.link(archive, target)
        require(
            target.is_file() and not is_link(target) and digest(target) == checksum,
            tr("archive_hash"),
        )
    report["archive_sha256"] = checksum
    save_json(local / "reports" / "offline-build.json", report)
    return Build(target, checksum, options)
