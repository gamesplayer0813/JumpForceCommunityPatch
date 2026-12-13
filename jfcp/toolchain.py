"""Pinned portable tools. Only install() uses the network."""

import json
import platform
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
            raise ValueError(f"Missing or unverified {self.name}. Run python -m jfcp tools.")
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
        print(f"Downloading {tool.name} {tool.version} from its GitHub release ...", flush=True)
        with urllib.request.urlopen(tool.url, timeout=90) as response, archive.open("wb") as output:
            if not response.geturl().startswith("https://"):
                raise ValueError("Refusing non-HTTPS redirect.")
            shutil.copyfileobj(response, output)
        if digest(archive) != tool.download_hash:
            raise ValueError(f"{tool.name} release SHA-256 mismatch.")
        binary = archive
        if tool.url.endswith(".zip"):
            binary = Path(temp) / target.name
            with zipfile.ZipFile(archive) as package:
                binary.write_bytes(package.read(target.name))
        if digest(binary) != tool.exe_hash:
            raise ValueError(f"{tool.name} executable SHA-256 mismatch.")
        binary.replace(target)


def install_tools(local: Path) -> None:
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise ValueError("The pinned portable toolchain requires x64 Windows.")
    for tool in TOOLS:
        install(local, tool)
        tool.checked(local)
        print(f"Verified {tool.name} {tool.version}")


def run(exe: Path, *args: str | Path, cwd: Path, timeout: int = 120) -> str:
    result = subprocess.run(
        [exe, *args],
        cwd=cwd,
        capture_output=True,
        timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if result.returncode:
        reason = result.stderr.decode(errors="replace").strip()
        raise ValueError(f"{exe.name} failed ({result.returncode}): {reason}")
    return result.stdout.decode(encoding="utf-8", errors="replace")


def probe_asset(local: Path, exe: Path, source: Path) -> str:
    """Verify a standalone .uasset using disposable copies, never a retail output path."""
    if any(source.with_suffix(ext).exists() for ext in (".uexp", ".ubulk")):
        raise ValueError("Split assets need separate validation.")
    with TemporaryDirectory(dir=local) as temp:
        work = Path(temp)
        sample = work / source.name
        shutil.copyfile(source, sample)
        exported = work / "sample.json"
        run(exe, "--portable", "tojson", sample, exported, "VER_UE4_19", cwd=work)
        if not exported.is_file():
            raise ValueError("Export failed. Check .NET Desktop Runtime 8 x64.")
        data = json.loads(exported.read_text(encoding="utf-8-sig"))
        if not data.get("Exports"):
            raise ValueError("No exports in the temporary media asset.")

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
        raise ValueError("Round trip differs from the original. Keep this asset read-only.")


def probe(local: Path, game: Path, all_media: bool = False) -> bool:
    exe = UASSET.checked(local)
    paths = [game / SAMPLE]
    if all_media:
        paths = [p for p in files_under(game / CONTENT / "Movies") if p.suffix == ".uasset"]
    if not paths:
        raise ValueError("No loose media assets found.")
    results = {}
    for index, path in enumerate(paths, start=1):
        key = path.relative_to(game).as_posix()
        try:
            results[key] = probe_asset(local, exe, path)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            results[key] = "failed"
            print(f"{key}: {error}", file=sys.stderr)
        if index % 25 == 0:
            print(f"Inspected {index}/{len(paths)} media files ...", flush=True)
    counts = Counter(results.values())
    report = "all-media.json" if all_media else "sample.json"
    save_json(local / "reports" / report, {"UAssetGUI": UASSET.version, "results": results})
    print(
        f"Media round trips ({len(paths)}): direct {counts['direct']}, "
        f"empty table {counts['empty-table']}, failed {counts['failed']}."
    )
    print("These results apply only to the specific loose media files tested.")
    return not counts["failed"]
