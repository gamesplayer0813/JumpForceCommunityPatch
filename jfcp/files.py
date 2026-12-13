"""Private workspace paths and file utilities."""

import hashlib
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".local"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save_json(path: Path, data: object) -> None:
    """Replace a complete file only after a successful write."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
        temp.write((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode())
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected an object in {path}")
    return data


def slug(value: str) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", value):
        raise ValueError("Use a short name with lowercase letters, numbers, - or _.")
    if re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", value):
        raise ValueError("Reserved Windows device name.")
    return value
