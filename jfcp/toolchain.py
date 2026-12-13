"""Pinned portable tools. Only install() uses the network."""

import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from .files import digest, save_json
from .game import CONTENT, SAMPLE, files_under
from .i18n import tr
from .platforms import require_windows11


@dataclass(frozen=True)
class Tool:
    name: str
    version: str
    url: str
    download_hash: str
    exe_hash: str

    def path(self, local: Path) -> Path:
        return local / "tools" / f"{self.name}-{self.version}" / f"{self.name}.exe"

    def checked(self, local: Path) -> Path:
        exe = self.path(local)
        if not exe.is_file() or digest(exe) != self.exe_hash:
            raise ValueError(tr("tool_missing", self.name))
        return exe


REPAK = Tool(
    "repak",
    "0.2.3",
    "https://github.com/trumank/repak/releases/download/v0.2.3/repak_cli-x86_64-pc-windows-msvc.zip",
    "6720d602144d75df477a99d5bedb6ea780997546afc335901d4937cafeaa73fa",
    "fcd538e5994b9bb833622d425ae346f4e0692f02d4b0025114a559f9b6286022",
)
UASSET_HASH = "b7d75c0893f1a60e565853ae638bc21f2416cd12c2d9d854e297abb87ceb3263"
UASSET = Tool(
    "UAssetGUI",
    "1.1.0",
    "https://github.com/atenfyr/UAssetGUI/releases/download/v1.1.0/UAssetGUI.exe",
    UASSET_HASH,
    UASSET_HASH,
)
TOOLS = (REPAK, UASSET)


def install(local: Path, tool: Tool) -> None:
    target = tool.path(local)
    if target.is_file() and digest(target) == tool.exe_hash:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temp:
        archive = Path(temp) / "download"
        print(tr("tool_download", tool.name, tool.version), flush=True)
        with urllib.request.urlopen(tool.url, timeout=90) as response, archive.open("wb") as output:
            if not response.geturl().startswith("https://"):
                raise ValueError(tr("redirect"))
            shutil.copyfileobj(response, output)
        if digest(archive) != tool.download_hash:
            raise ValueError(tr("release_hash", tool.name))
        binary = archive
        if tool.url.endswith(".zip"):
            binary = Path(temp) / target.name
            with zipfile.ZipFile(archive) as package:
                binary.write_bytes(package.read(target.name))
        if digest(binary) != tool.exe_hash:
            raise ValueError(tr("tool_hash", tool.name))
        binary.replace(target)


def install_tools(local: Path) -> None:
    require_windows11()
    for tool in TOOLS:
        install(local, tool)
        tool.checked(local)
        print(tr("tool_verified", tool.name, tool.version))


def run(exe: Path, *args: str | Path, cwd: Path, timeout: int = 120) -> str:
    # repak 0.2.3 otherwise writes in worker completion order. Pin the order
    # for multi-entry builds without changing the caller's environment.
    packing = exe.name == "repak.exe" and args[:1] == ("pack",)
    result = subprocess.run(
        [exe, *args],
        cwd=cwd,
        env={**os.environ, "RAYON_NUM_THREADS": "1"} if packing else None,
        capture_output=True,
        timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        reason = result.stderr.decode(errors="replace").strip()
        raise ValueError(tr("tool_failure", exe.name, result.returncode, reason))
    return result.stdout.decode(encoding="utf-8", errors="replace")


def probe_asset(local: Path, exe: Path, source: Path) -> str:
    """Verify a standalone .uasset using disposable copies, never a retail output path."""
    if any(source.with_suffix(ext).exists() for ext in (".uexp", ".ubulk")):
        raise ValueError(tr("split_asset"))
    with TemporaryDirectory(dir=local) as temp:
        work = Path(temp)
        sample = work / source.name
        shutil.copyfile(source, sample)
        exported = work / "sample.json"
        run(exe, "--portable", "tojson", sample, exported, "VER_UE4_19", cwd=work)
        if not exported.is_file():
            raise ValueError(tr("runtime"))
        data = json.loads(exported.read_text(encoding="utf-8-sig"))
        if not data.get("Exports"):
            raise ValueError(tr("empty_media"))

        def matches(mode: str) -> bool:
            rebuilt = work / mode / sample.name
            rebuilt.parent.mkdir()
            run(exe, "--portable", "fromjson", exported, rebuilt, cwd=work)
            return set(rebuilt.parent.iterdir()) == {rebuilt} and digest(rebuilt) == digest(sample)

        if matches("direct"):
            return "direct"
        # The reader can lose the distinction between a missing table and a
        # present, zero-length table. Try only this one representational change.
        if "GatherableTextData" in data and data["GatherableTextData"] is None:
            data["GatherableTextData"] = []
            save_json(exported, data)
            if matches("empty-table"):
                return "empty-table"
        raise ValueError(tr("media_changed"))


def probe(local: Path, game: Path, all_media: bool = False) -> bool:
    exe = UASSET.checked(local)
    paths = [game / SAMPLE]
    if all_media:
        paths = [p for p in files_under(game / CONTENT / "Movies") if p.suffix == ".uasset"]
    if not paths:
        raise ValueError(tr("no_media"))
    results = {}
    for index, path in enumerate(paths, start=1):
        key = path.relative_to(game).as_posix()
        try:
            results[key] = probe_asset(local, exe, path)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            results[key] = "failed"
            print(f"{key}: {error}", file=sys.stderr)
        if index % 25 == 0:
            print(tr("media_progress", index, len(paths)), flush=True)
    counts = Counter(results.values())
    report = "all-media.json" if all_media else "sample.json"
    save_json(local / "reports" / report, {"UAssetGUI": UASSET.version, "results": results})
    print(tr("media_counts", len(paths), counts["direct"], counts["empty-table"], counts["failed"]))
    print(tr("media_only"))
    return not counts["failed"]
