"""Build local-only V4 packages and verify every entry against the inputs."""

from pathlib import Path
from tempfile import TemporaryDirectory

from .files import digest, save_json, slug
from .game import CONTENT, encrypted_index, files_under, is_link
from .i18n import tr
from .toolchain import REPAK, run


def staged_hashes(root: Path) -> dict[str, str]:
    entries = {}
    seen = set()
    for source in files_under(root):
        relative = source.relative_to(root)
        path = relative.as_posix()
        if not relative.is_relative_to(CONTENT) or source.suffix not in {
            ".uasset",
            ".uexp",
            ".ubulk",
        }:
            raise ValueError(tr("cooked", CONTENT.as_posix(), path))
        if source.suffix != ".uasset" and not source.with_suffix(".uasset").is_file():
            raise ValueError(tr("sidecar", path))
        if path.casefold() in seen or not source.stat().st_size:
            raise ValueError(tr("duplicate_entry", path))
        seen.add(path.casefold())
        entries[path] = digest(source)
    if not entries:
        raise ValueError(tr("stage_empty", root / CONTENT))
    return entries


def pack_checked(exe: Path, source: Path, dest: Path, expected: dict[str, str]) -> None:
    run(exe, "pack", "--version", "V4", "--mount-point", "../../../", source, dest, cwd=dest.parent)
    if encrypted_index(dest):
        raise ValueError(tr("encrypted_output"))
    lines = run(exe, "hash-list", dest, cwd=dest.parent).splitlines()
    actual = {}
    for line in lines:
        checksum, path = line.split(" ", 1)
        actual[path] = checksum
    if len(lines) != len(expected) or expected != actual:
        raise ValueError(tr("readback"))


def smoke(local: Path) -> None:
    exe = REPAK.checked(local)
    with TemporaryDirectory(dir=local) as temp:
        work = Path(temp)
        source = work / "stage"
        marker = source / CONTENT / "JFCP/round trip.txt"
        marker.parent.mkdir(parents=True)
        marker.write_bytes(b"JFCP local packaging check\n")
        expected = {marker.relative_to(source).as_posix(): digest(marker)}
        pack_checked(exe, source, work / "smoke.pak", expected)
    print(tr("smoke_ok"))


def pack(local: Path, name: str) -> Path:
    name = slug(name)
    exe = REPAK.checked(local)
    stage = local / "stage"
    root = stage / name
    builds = local / "builds"
    if is_link(stage):
        raise ValueError(tr("stage_link"))
    entries = staged_hashes(root)
    builds.mkdir(exist_ok=True)
    if is_link(builds):
        raise ValueError(tr("builds_link"))
    with TemporaryDirectory(dir=builds) as temp:
        output = Path(temp) / "checked.pak"
        pack_checked(exe, root, output, entries)
        checksum = digest(output)
        target = builds / f"JFCP_{name}_{checksum[:12]}_P.pak"
        if target.exists():
            if is_link(target) or digest(target) != checksum:
                raise ValueError(tr("overwrite", target))
        else:
            output.replace(target)
        save_json(
            target.with_suffix(".json"),
            {
                "pak": target.name,
                "sha256": checksum,
                "version": "V4",
                "mount": "../../../",
                "repak": REPAK.version,
                "entries": entries,
            },
        )
    return target
