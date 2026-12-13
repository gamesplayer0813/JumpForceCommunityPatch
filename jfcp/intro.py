"""Shorten only the loose opening video. The original stays beside it for rollback."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from . import deployment
from .combat import require, steam_source
from .files import digest
from .game import CONTENT, is_link
from .i18n import tr

VIDEO = "TitleMovie.mp4"
BACKUP = VIDEO + ".jfcp-original"
RETAIL = "474d66a97443756336dcdcf9a4909aafe04b6439002064bae1fe2e4730d12355"
SHORT = "14d0ce870f102fa3f7cec477b070af85f1c3877971a815ddbac5a4b5f9b50889"
ENCODER = "2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3"


def render(out: Path) -> None:
    """Encode twelve silent black frames without reading the game movie."""
    try:
        import imageio_ffmpeg
    except ImportError as exc:
        raise ValueError(tr("intro_encoder")) from exc
    exe = Path(imageio_ffmpeg.__file__).parent / "binaries/ffmpeg-win-x86_64-v7.1.exe"
    require(exe.is_file() and not is_link(exe) and digest(exe) == ENCODER, tr("intro_encoder"))
    args = [
        "-v",
        "error",
        "-nostdin",
        "-n",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=640x360:r=30:d=0.4",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=48000:cl=stereo:d=0.4",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "baseline",
        "-level:v",
        "3.0",
        "-threads",
        "1",
        "-c:a",
        "aac",
        "-b:a",
        "64k",
        "-movflags",
        "+faststart",
        "-fflags",
        "+bitexact",
        "-flags:v",
        "+bitexact",
        "-flags:a",
        "+bitexact",
    ]
    subprocess.run(
        [exe, *args, out],
        check=True,
        timeout=30,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    require(digest(out) == SHORT, tr("intro_encoder"))


def paths(game: Path) -> tuple[Path, Path]:
    folder = game
    for component in (*CONTENT.parts, "Movies"):
        folder /= component
        require(folder.is_dir() and not is_link(folder), tr("intro_conflict"))
    for name in (VIDEO, BACKUP):
        path = folder / name
        require(
            not path.is_symlink()
            and (
                not path.exists()
                or (path.is_file() and not is_link(path) and path.stat().st_nlink == 1)
            ),
            tr("intro_conflict"),
        )
    return folder / VIDEO, folder / BACKUP


def status(game: Path) -> str:
    movie, backup = paths(game)
    if not backup.exists():
        require(movie.exists() and digest(movie) == RETAIL, tr("intro_conflict"))
        return "original"
    require(digest(backup) == RETAIL, tr("intro_conflict"))
    if not movie.exists():
        return "interrupted"
    require(digest(movie) == SHORT, tr("intro_conflict"))
    return "short"


def place(source: Path, target: Path) -> None:
    """Move without replacement, including on non-Windows test runners."""
    if os.name == "nt":
        source.rename(target)
    else:
        os.link(source, target)
        source.unlink()


def update(game: Path, action: str) -> str:
    require(action in ("status", "short", "restore"), tr("intro_conflict"))
    movie, backup = paths(game)
    state = status(game)
    if action == "status" or (action == "restore" and state == "original"):
        return state
    deployment.closed_game()
    if action == "restore":
        # Recovery also works after a break between the two renames.
        if state == "interrupted":
            place(backup, movie)
        else:
            require(status(game) == "short", tr("intro_conflict"))
            backup.replace(movie)
        require(status(game) == "original", tr("intro_conflict"))
        return "original"
    if state == "short":
        return state
    require(state == "original", tr("intro_conflict"))
    with TemporaryDirectory(dir=movie.parent) as temp:
        clip = Path(temp) / "short.mp4"
        render(clip)
        require(digest(clip) == SHORT and status(game) == "original", tr("intro_encoder"))
        deployment.closed_game()
        place(movie, backup)
        try:
            require(digest(backup) == RETAIL, tr("intro_conflict"))
            place(clip, movie)
        finally:
            if not movie.exists() and not movie.is_symlink():
                place(backup, movie)
    require(status(game) == "short", tr("intro_conflict"))
    return "short"


def execute(game: Path, action: str):
    if action != "restore":
        steam_source(game, full_hash=False)
    print(tr("intro_" + update(game, action)))
