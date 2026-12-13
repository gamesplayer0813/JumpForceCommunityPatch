"""Run with python -m jfcp from the repository root."""

import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

from . import game, gbc, packing, survey, toolchain
from .files import LOCAL, save_json, slug


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(
        prog="python -m jfcp",
        description="Prepare and test a local Jump Force Community Patch workspace.",
    )
    commands = cli.add_subparsers(dest="command", required=True)
    experiment = commands.add_parser("gbc", help="Steam-only guard break experiment")
    experiment.add_argument("action", choices=("inspect", "build", "install", "remove"))
    experiment.add_argument(
        "--load-check",
        action="store_true",
        help="build or install an isolated idle-pose diagnostic instead of the GBC candidate",
    )
    setup = commands.add_parser("setup", help="detect Steam, install pinned tools and test packing")
    setup.add_argument("--game", type=Path, help="explicit path to the JUMP FORCE install root")
    commands.add_parser("doctor", help="check the configured installation and tool hashes offline")
    commands.add_parser("tools", help="install or repair the portable Windows tools only")
    commands.add_parser("smoke", help="pack and verify a synthetic V4 archive without the game")
    scan = commands.add_parser("survey", help="classify loose game files without opening PAKs")
    scan.add_argument("--exports", action="store_true", help="inspect .local/exports instead")
    probe = commands.add_parser("probe", help="round-trip a loose media asset on a temporary copy")
    probe.add_argument("--all", action="store_true", help="check all loose media assets")
    for action, desc in (("snapshot", "record"), ("verify", "compare against")):
        sub = commands.add_parser(action, help=f"{desc} a local full-install SHA-256 snapshot")
        sub.add_argument(
            "name", nargs="?", default="initial", help="snapshot name (default: initial)"
        )
    build = commands.add_parser("pack", help="package an isolated .local/stage/NAME directory")
    build.add_argument("name", help="local staging area, e.g. gbc-01")
    return cli


def show_installation(root: Path, info: dict) -> None:
    print(f"JUMP FORCE | Steam {game.APP_ID} | build {info['build']}")
    print(root)
    print(
        f"{len(game.PACKAGES)} V4 packages with .sig files, {info['encrypted']} encrypted indexes."
    )
    for warning in info["warnings"]:
        print(f"Warning: {warning}")
    print("Structural check only. Signatures, game loading and combat behavior are unverified.")


def execute(args: argparse.Namespace, local: Path) -> bool:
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
            )
        ),
    ]
    for tool in toolchain.TOOLS:
        exe = tool.path(local)
        private_paths.extend((exe.parent, exe, exe.parent / "Data"))
    for path in private_paths:
        if path.is_symlink() or (path.exists() and game.is_link(path)):
            raise ValueError(f"Refusing a linked workspace path: {path}")
    if args.command == "gbc":
        gbc.execute(local, game.locate(local), args.action, args.load_check)
    elif args.command == "tools":
        toolchain.install_tools(local)
    elif args.command == "smoke":
        packing.smoke(local)
    elif args.command == "pack":
        print(f"Local archive only: {packing.pack(local, args.name)}")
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
                print(f"Configured {local}. No game files were written.")
            else:
                for tool in toolchain.TOOLS:
                    tool.checked(local)
                    print(f"Verified {tool.name} {tool.version}")
                print(
                    "UAssetGUI requires .NET Desktop Runtime 8 x64. Test with python -m jfcp probe."
                )
    return True


def main() -> int:
    # Windows redirects may use a legacy code page even for Unicode paths.
    for stream in (sys.stdout, sys.stderr):
        if sys.platform == "win32" and not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    args = parser().parse_args()
    try:
        return 0 if execute(args, LOCAL) else 1
    except (OSError, KeyError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
