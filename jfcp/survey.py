"""Triage loose assets by file type and literal markers, without unpacking anything."""

from collections import Counter
from pathlib import Path

from .files import save_json
from .game import files_under
from .i18n import tr

# Container hints only. A marker does not establish format validity or gameplay behavior.
MEMBERS = (".prm", ".prmdef", ".frmd", ".asb", ".apb")
BLOCK = 1024 * 1024


def markers(path: Path, needles: tuple[bytes, ...]) -> set[bytes]:
    """Search in bounded blocks, including markers split across a block boundary."""
    missing = set(needles)
    overlap = max(map(len, needles)) - 1
    tail = b""
    with path.open("rb") as stream:
        while missing and (block := stream.read(BLOCK)):
            data = tail + block
            missing = {item for item in missing if item not in data}
            tail = data[-overlap:]
    return set(needles) - missing


def classify(path: Path) -> dict | None:
    ext = path.suffix.lower()
    if ext == ".uasset":
        found = markers(
            path, (b"FileMediaSource", b".mp4", b"MediaAssets", b"MediaTexture", b"MediaPlayer")
        )
        if {b"FileMediaSource", b".mp4"} <= found:
            return {"kind": "MP4 reference"}
        if {b"MediaAssets", b"MediaTexture"} <= found:
            return {"kind": "media texture marker"}
        if {b"MediaAssets", b"MediaPlayer"} <= found:
            return {"kind": "media player marker"}
        return {"kind": "uasset"}
    if ext == ".uexp":
        tags = tuple(name.encode("ascii") + b"\0" for name in MEMBERS)
        found = markers(path, (b"BNDFLL", *tags))
        return {
            "kind": "BNDFLL marker" if b"BNDFLL" in found else "uexp",
            "has_uasset": path.with_suffix(".uasset").is_file(),
            "extension_hints": [
                name for name, tag in zip(MEMBERS, tags, strict=True) if tag in found
            ],
        }
    if ext in MEMBERS:
        return {"kind": ext}
    return None


def survey(root: Path, report: Path) -> dict:
    """Store relative paths and marker flags only. Never copy raw content to the report."""
    entries = {}
    for path in files_under(root):
        details = classify(path)
        if details is not None:
            entries[path.relative_to(root).as_posix()] = details
    counts = dict(sorted(Counter(item["kind"] for item in entries.values()).items()))
    save_json(report, {"counts": counts, "entries": entries})
    print(tr("loose_count", len(entries)))
    labels = {
        "MP4 reference": tr("mp4"),
        "media texture marker": tr("texture"),
        "media player marker": tr("player"),
        "BNDFLL marker": tr("binder_marker"),
    }
    for kind, count in counts.items():
        print(f"  {labels.get(kind, kind)}: {count}")
    print(tr("survey_report", report))
    print(tr("survey_limit"))
    return counts
