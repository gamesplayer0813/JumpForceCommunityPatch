"""Run with python -m jfcp from the repository root."""

import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from . import game, gbc, packing, survey, toolchain
from .files import LOCAL, save_json, slug
from .i18n import select_language, tr
from .menu_lua import STARTS
from .offline import ROUTES, TEXT_CHOICES
from .platforms import require_windows11


class Help(argparse.HelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, tr("usage") + ": " if prefix is None else prefix)


class Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        super().__init__(**kwargs, formatter_class=Help, add_help=False, allow_abbrev=False)
        self._positionals.title = tr("arguments")
        self._optionals.title = tr("options")
        self.add_argument("-h", "--help", action="help", help=tr("help"))
        self.add_argument("--lang", metavar="LANG", help=tr("lang_help"))

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, tr("error", tr("invalid_cli", self.prog)) + "\n")


def language_option(argv):
    """Resolve the display language before argparse creates any help or errors."""
    args = []
    lang = None
    values = iter(argv)
    for arg in values:
        if arg == "--":
            args.extend([arg, *values])
            break
        if arg == "--lang" or arg.startswith("--lang="):
            value = next(values, None) if arg == "--lang" else arg.partition("=")[2]
            if lang is not None or not value or value.startswith("-"):
                raise ValueError(tr("lang_value"))
            lang = value
        else:
            args.append(arg)
    select_language(lang)
    return args


def parser() -> argparse.ArgumentParser:
    cli = Parser(prog="python -m jfcp", description=tr("help_intro"))
    commands = cli.add_subparsers(
        dest="command", prog=cli.prog, required=True, title=tr("commands"), metavar="COMMAND"
    )

    def sub(name):
        summary = tr("help_" + name)
        return commands.add_parser(name, help=summary, description=summary)

    experiment = sub("gbc")
    experiment.add_argument(
        "action", choices=("inspect", "actors", "charge", "build", "install", "remove")
    )
    experiment.add_argument("--load-check", action="store_true", help=tr("help_load"))
    battle = sub("battle")
    battle.add_argument("action", choices=("check", "run", "suite", "report"))
    battle.add_argument("--variant", choices=("A", "B"), help=tr("trial_variant"))
    battle.add_argument(
        "--case", choices=("neutral", "pressure", "recovered"), help=tr("trial_case")
    )
    gate = battle.add_mutually_exclusive_group()
    gate.add_argument("--locked", action="store_true", help=tr("trial_locked"))
    gate.add_argument("--wait-for-lock", action="store_true", help=tr("trial_wait"))
    battle.add_argument("--short-intro", action="store_true", help=tr("offline_intro"))
    battle.add_argument("--timeout", type=int, metavar="SECONDS", help=tr("trial_timeout"))
    sub("asta").add_argument("action", choices=("inspect",))
    offline = sub("offline")
    offline.add_argument("action", choices=("play", "build", "pair", "status", "restore"))
    offline.add_argument("--start", choices=ROUTES, default="home", help=tr("offline_start"))
    offline.add_argument("--text", choices=TEXT_CHOICES, default="steam", help=tr("offline_text"))
    offline.add_argument("--guard", action="store_true", help=tr("offline_guard"))
    offline.add_argument("--tracking", action="store_true", help=tr("offline_tracking"))
    offline.add_argument("--pose", action="store_true", help=tr("offline_pose"))
    offline.add_argument("--short-intro", action="store_true", help=tr("offline_intro"))
    menu = sub("menu")
    menu.add_argument("action", choices=("inspect", "build", "install", "remove", "play", "backup"))
    menu.add_argument("--start", choices=tuple(STARTS), default="home", help=tr("menu_start"))
    intro_help = tr("help_intro_original")
    commands.add_parser("intro", help=intro_help, description=intro_help).add_argument(
        "action", choices=("status", "short", "restore")
    )
    sub("setup").add_argument("--game", type=Path, metavar="PATH", help=tr("help_game"))
    sub("doctor")
    sub("tools")
    sub("smoke")
    sub("survey").add_argument("--exports", action="store_true", help=tr("help_exports"))
    sub("probe").add_argument("--all", action="store_true", help=tr("help_all"))
    for action in ("snapshot", "verify"):
        sub(action).add_argument(
            "name", nargs="?", default="initial", metavar="NAME", help=tr("help_name")
        )
    sub("pack").add_argument("name", metavar="NAME", help=tr("help_stage"))
    text = sub("text")
    text.add_argument(
        "action",
        choices=("audit", "status", "preview", "set", "restore"),
        help=tr("help_text_actions"),
    )
    text.add_argument("language", nargs="?", metavar="LANG", help=tr("help_language"))
    return cli


def show_installation(root: Path, info: dict) -> None:
    version = tr("unknown") if info["build"] == "unknown" else info["build"]
    print(tr("build_label", game.APP_ID, version))
    print(root)
    print(tr("pak_counts", len(game.PACKAGES), info["encrypted"]))
    for warning in info["warnings"]:
        print(tr("warning", warning))
    print(tr("structural"))


def execute(args: argparse.Namespace, local: Path) -> bool:
    require_windows11()
    private_paths = [
        local,
        *(
            local / name
            for name in (
                "tools",
                "reports",
                "snapshots",
                "stage",
                "builds",
                "exports",
                "config.json",
                "game-text",
            )
        ),
    ]
    for tool in toolchain.TOOLS:
        exe = tool.path(local)
        private_paths.extend((exe.parent, exe, exe.parent / "Data"))
    for path in private_paths:
        if path.is_symlink() or (path.exists() and game.is_link(path)):
            raise ValueError(tr("workspace_link", path))
    if args.command == "intro":
        from . import intro

        intro.execute(game.locate(local), args.action)
    elif args.command == "text":
        from . import game_text

        game_text.execute(local, game.locate(local), args.action, args.language)
    elif args.command == "gbc":
        gbc.execute(local, game.locate(local), args.action, args.load_check)
    elif args.command == "battle":
        from . import battle_report, battle_runner

        if args.action == "report":
            if (
                any((args.variant, args.case, args.wait_for_lock, args.locked, args.short_intro))
                or args.timeout is not None
            ):
                raise ValueError(tr("trial_options"))
            success = True
        else:
            success = battle_runner.execute(local, game.locate(local), args)
        print(tr("survey_report", battle_report.write(local)))
        return success
    elif args.command == "asta":
        from . import asta

        asta.execute(local, game.locate(local))
    elif args.command == "offline":
        from . import offline_session

        offline_session.execute(local, game.locate(local), args)
    elif args.command == "menu":
        from . import menu

        menu.execute(local, game.locate(local), args.action, args.start)
    elif args.command == "tools":
        toolchain.install_tools(local)
    elif args.command == "smoke":
        packing.smoke(local)
    elif args.command == "pack":
        print(tr("local_archive", packing.pack(local, args.name)))
    elif args.command == "survey":
        source = local / "exports" if args.exports else game.locate(local) / game.CONTENT
        report = "exports.json" if args.exports else "loose-content.json"
        survey.survey(source, local / "reports" / report)
    else:
        root = game.locate(local, getattr(args, "game", None))
        if args.command in ("snapshot", "verify"):
            dest = local / "snapshots" / f"{slug(args.name)}.json"
            if args.command == "verify":
                return game.verify(root, dest)
            game.snapshot(root, dest)
        elif args.command == "probe":
            return toolchain.probe(local, root, args.all)
        else:
            info = game.inspect_game(root)
            show_installation(root, info)
            if args.command == "setup":
                for folder in ("stage", "builds", "reports", "snapshots", "exports"):
                    (local / folder).mkdir(exist_ok=True, parents=True)
                toolchain.install_tools(local)
                packing.smoke(local)
                save_json(local / "config.json", {"game": str(root)})
                print(tr("configured", local))
            else:
                for tool in toolchain.TOOLS:
                    tool.checked(local)
                    print(tr("tool_verified", tool.name, tool.version))
                print(tr("runtime_hint"))
    return True


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if sys.platform == "win32" and not stream.isatty() and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        argv = language_option(sys.argv[1:])
        args = parser().parse_args(argv)
        return 0 if execute(args, LOCAL) else 1
    except FileNotFoundError as exc:
        reason = tr("missing_file", exc.filename or exc)
    except PermissionError as exc:
        reason = tr("no_access", exc.filename or exc)
    except json.JSONDecodeError:
        reason = tr("bad_json")
    except subprocess.SubprocessError as exc:
        reason = tr("process_failed", exc)
    except (FileExistsError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        reason = str(exc)
    except OSError as exc:
        reason = tr("io_error", exc)
    print(tr("error", reason), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
