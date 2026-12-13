"""Local CAC profiles. The Steam save is never opened or replaced."""

import json
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path

from .avatar_catalog import FIELDS, Catalog
from .combat import require
from .game import is_link
from .i18n import tr

SLOT_NUMBERS = range(1, 7)
EMPTY = {"active": None, "slots": []}
LIMIT = 2 * 1024 * 1024


def check(condition):
    require(condition, tr("avatar_invalid"))


def text(value: str, length: int, *, optional=False):
    check(isinstance(value, str) and len(value) <= length)
    check(all(unicodedata.category(c) not in ("Cc", "Cs") for c in value))
    check(value.strip() == value and (optional or bool(value)))


def validate_loadouts(loadouts, available: dict[str, set[str]]) -> None:
    """Each loadout refers to two presets in the same slot, never to item data."""
    check(isinstance(loadouts, list))
    names = set()
    pairs = set()
    for loadout in loadouts:
        check(isinstance(loadout, dict) and set(loadout) == {"name", *FIELDS})
        text(loadout["name"], 40)
        for group in FIELDS:
            text(loadout[group], 40)
            check(loadout[group] in available[group])
        pair = (loadout["moves"], loadout["looks"])
        check(loadout["name"] not in names and pair not in pairs)
        pairs.add(pair)
        names.add(loadout["name"])


def validate(state: dict, catalog: Catalog) -> None:
    check(isinstance(state, dict) and set(state) == {"active", "slots"})
    slots = state["slots"]
    check(isinstance(slots, list) and len(slots) <= len(SLOT_NUMBERS))
    numbers = set()
    for slot in slots:
        check(isinstance(slot, dict) and set(slot) - {"loadouts"} == {"number", "name", *FIELDS})
        n = slot["number"]
        check(type(n) is int and n in SLOT_NUMBERS and n not in numbers)
        numbers.add(n)
        text(slot["name"], 40)
        available = {}
        for group in FIELDS:
            collection = slot[group]
            check(isinstance(collection, dict) and set(collection) == {"selected", "presets"})
            check(isinstance(collection["presets"], list))
            names = set()
            for preset in collection["presets"]:
                check(isinstance(preset, dict) and set(preset) == {"name", "items", "notes"})
                text(preset["name"], 40)
                text(preset["notes"], 200, optional=True)
                check(preset["name"] not in names)
                names.add(preset["name"])
                catalog.validate(group, preset["items"])
            selected = collection["selected"]
            if names:
                check(isinstance(selected, str) and selected in names)
            else:
                check(selected is None)
            available[group] = names
        validate_loadouts(slot.get("loadouts", []), available)
    active = state["active"]
    check((type(active) is int and active in numbers) if numbers else active is None)


class Library:
    """Keep one undo snapshot. A stale tab can't overwrite newer selections."""

    def __init__(self, local: Path, catalog: Catalog):
        self.path = local / "avatars.sqlite3"
        self.catalog = catalog

    def read(self):
        return self._transaction(None, None, False)

    def save(self, revision: int, state: dict):
        check(type(revision) is int and revision >= 0)
        validate(state, self.catalog)
        return self._transaction(revision, state, False)

    def undo(self, revision: int):
        check(type(revision) is int and revision >= 0)
        return self._transaction(revision, None, True)

    def _transaction(self, revision, replacement, undo):
        for suffix in ("", "-journal", "-wal", "-shm"):
            path = self.path.with_name(self.path.name + suffix)
            require(
                not path.is_symlink()
                and (
                    not path.exists()
                    or (path.is_file() and not is_link(path) and path.stat().st_nlink == 1)
                ),
                tr("avatar_storage"),
            )
        try:
            with closing(sqlite3.connect(self.path, isolation_level=None)) as conn:
                conn.execute("PRAGMA trusted_schema=OFF")
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS library (id INTEGER PRIMARY KEY CHECK(id=1), "
                    "revision INTEGER NOT NULL, current TEXT NOT NULL, previous TEXT)"
                )
                record = conn.execute(
                    "SELECT revision,current,previous FROM library WHERE id=1"
                ).fetchone()
                version, current, previous = record or (0, json.dumps(EMPTY), None)
                if revision is not None:
                    require(revision == version, tr("avatar_race"))
                    if undo:
                        require(previous is not None, tr("avatar_undo"))
                        incoming = previous
                    else:
                        incoming = json.dumps(
                            replacement, ensure_ascii=False, separators=(",", ":")
                        )
                    check(len(incoming.encode("utf-8")) <= LIMIT)
                    previous, current = current, incoming
                    version += 1
                    conn.execute(
                        "INSERT OR REPLACE INTO library VALUES (1,?,?,?)",
                        (version, current, previous),
                    )
                state = json.loads(current)
                validate(state, self.catalog)
                conn.execute("COMMIT")
                return {"revision": version, "state": state, "canUndo": previous is not None}
        except (sqlite3.Error, json.JSONDecodeError) as exc:
            raise ValueError(tr("avatar_storage")) from exc
