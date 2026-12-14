"""Build a verified, private offline session from the player's local Steam data."""

import json
import os
import tempfile
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from . import asta, battle_lab, game_overlay, game_text, gbc, gbc_charge, menu
from .combat import require, sha, steam_source
from .files import digest, save_json
from .game import CONTENT, REFERENCE_BUILD, is_link
from .i18n import ACTIVE, normalize, tr
from .packing import pack_checked
from .text_tables import PROFILES
from .toolchain import REPAK

ROUTES = tuple(route for route in menu.PACKAGES if route != "online") + (
    "original",
    *battle_lab.DRILLS,
)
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
        if self.start in battle_lab.DRILLS:
            require(
                not self.pose and not (self.tracking if self.start == "gbc-lab" else self.guard),
                tr("lab_options"),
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
    lab = battle_lab.DRILLS.get(options.start)
    quick = options.start in menu.PACKAGES
    report = {
        "steam_build": REFERENCE_BUILD,
        "options": asdict(options),
        "steam_language": language,
    }
    entries = {}
    overlay_labels = None
    if quick or lab:
        require(language in PROFILES, tr("menu_language", language or "?"))
    if lab:
        group = "B" if options.guard or options.tracking else "A"
        entries, report["lab"] = battle_lab.payloads(pak, options.start, group)
        if translation:
            overlay_labels = battle_lab.labels(translation, lab, group)
    elif quick:
        original, roles, stats = menu.inspect(pak)
        entries = menu.candidate(pak, original, roles, stats, options.start)
        expected = {menu.entry(key): value for key, value in menu.PINNED_TEXT.items()}
        expected[menu.entry(menu.SCRIPT)] = menu.PACKAGES[options.start].binder
        require(
            {key: sha(value) for key, value in entries.items()} == expected, tr("candidate_unknown")
        )
    if translation:
        translated, stats = game_overlay.overlay(
            pak, translation, quick, lobby_labels=overlay_labels
        )
        # The translated lobby includes the prompt IDs used by this session.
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
    return _package(local, pak, language, options)[0]


def _package(local: Path, pak: Path, language: str | None, options: Options) -> tuple[Build, dict]:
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
    if "lab" in report:
        # Building the candidate must not erase the reference configuration.
        name = f"{options.start}-{report['lab']['group']}.json"
        save_json(local / "reports" / name, report)
    save_json(local / "reports" / "offline-build.json", report)
    return Build(target, checksum, options), report


def compare_reports(a: dict, b: dict) -> dict:
    """Create an empty playtest log only from two matching, freshly checked builds."""
    route = a["options"]["start"]
    error = tr("lab_layout")
    guard = route == "gbc-lab"
    require(
        route in battle_lab.DRILLS
        and a["steam_build"] == b["steam_build"] == REFERENCE_BUILD
        and a["steam_language"] == b["steam_language"]
        and not any(a["options"][k] for k in ("guard", "tracking", "pose"))
        and b["options"] == {**a["options"], "guard": guard, "tracking": not guard}
        and a["lab"]["group"] == "A"
        and b["lab"] == {**a["lab"], "group": "B"}
        and a["archive_sha256"] != b["archive_sha256"],
        error,
    )
    original, trial = a["entries"], b["entries"]
    # The group letter in the invitation is the only change to the common
    # setup. All combat overrides must be additional entries in B.
    prompts = {menu.entry(key) for key in menu.PINNED_TEXT}
    require(
        {menu.entry("resident_param"), menu.entry(menu.SCRIPT)} | prompts <= original.keys()
        and original.keys() < trial.keys()
        and {key for key in original if original[key] != trial[key]} == prompts,
        error,
    )
    extra = trial.keys() - original.keys()
    if guard:
        manifest = "".join(f"{key} {trial[key]}\n" for key in sorted(extra))
        require(sha(manifest.encode()) == gbc_charge.MANIFEST_SHA256, error)
    else:
        require(extra == {asta.ENTRY} and trial[asta.ENTRY] == asta.CANDIDATE_BINDER, error)
    lang = a["options"]["text"]
    return {
        "schema": "jfcp-playtest-1",
        "build": REFERENCE_BUILD,
        "startCase": "GBC-06" if guard else "AST-07",
        "reference": f"{route} A · SHA-256 {a['archive_sha256']}",
        "candidate": f"{route} B · SHA-256 {b['archive_sha256']}",
        "setup": tr(
            "lab_guard_setup" if guard else "lab_idle_setup",
            a["steam_language"] if lang == "steam" else lang,
        ),
        "rows": {},
    }


def pair(local: Path, game: Path, options: Options) -> Path:
    """Build A and B without a Steam launch, deployment, or save access."""
    require(
        options.start in battle_lab.DRILLS and not (options.guard or options.tracking),
        tr("lab_pair_options"),
    )
    pak = steam_source(game, full_hash=True)
    menu.check_language(game)
    language = steam_language(game)
    trial = replace(options, guard=options.start == "gbc-lab", tracking=options.start == "asta-lab")
    _, a = _package(local, pak, language, options)
    _, b = _package(local, pak, language, trial)
    session = compare_reports(a, b)
    content = (json.dumps(session, indent=2, ensure_ascii=False) + "\n").encode()
    name = f"jfcp-session-{options.start}-{ACTIVE.get()}-{sha(content)[:12]}.json"
    dest = local / "reports" / name
    # A tester may have saved observations into an earlier template.
    if dest.exists() or dest.is_symlink():
        require(
            dest.is_file() and not is_link(dest) and digest(dest) == sha(content), tr("lab_edited")
        )
    else:
        with dest.open("xb") as output:
            output.write(content)
    return dest
