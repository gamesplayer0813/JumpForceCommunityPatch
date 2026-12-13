"""Private, on-demand comparison of matching STXT rows in the player's installation."""

from pathlib import Path
from unicodedata import category, normalize

from .combat import Export, members, read_export, require
from .i18n import tr
from .menu_data import messages
from .text_tables import GROUPS, PROFILES, RECORDS

MAX_MATCHES = 8
MAX_QUERY = 96


def folded(value: str) -> str:
    """Match width variants and wrapped lines without changing the displayed text."""
    return "".join(normalize("NFKC", value).casefold().split())


def read_group(pak: Path, code: str, group: str) -> dict[tuple[str, int], str]:
    tag, _ = PROFILES[code]
    data = read_export(pak, Export(*RECORDS[tag][group]))
    tables = members(data)
    require(len(tables) == GROUPS[group], tr("stxt_groups"))
    result = {}
    for name, entry in tables.items():
        require(name.endswith(".stx"), tr("stxt_member"))
        for identifier, value in messages(entry.read(data), tag).items():
            result[name, identifier] = value
    return result


class TextLookup:
    """Keep only one text category in memory. Queries never enter the profile store."""

    def __init__(self, pak: Path):
        self.pak = pak
        self._group = None
        self._rows = []

    def _load(self, group: str):
        if self._group == group:
            return
        versions = [read_group(self.pak, code, group) for code in PROFILES]
        reference = versions[0]
        require(all(table.keys() == reference.keys() for table in versions), tr("stxt_ids"))
        rows = []
        for key in reference:
            values = tuple(table[key] for table in versions)
            if any(values):
                rows.append((key, values, tuple(folded(value) for value in values)))
        self._group, self._rows = group, rows

    def search(self, group: str, query: str) -> dict:
        require(
            isinstance(group, str)
            and group in GROUPS
            and isinstance(query, str)
            and 0 < len(query) <= MAX_QUERY
            and all(category(c) not in ("Cc", "Cs") for c in query),
            tr("menu_request"),
        )
        term = folded(query)
        require(bool(term), tr("menu_request"))
        self._load(group)
        # Prefer exact matches, then prefixes, then shorter text containing the term.
        # The table name and ID break ties and prevent mixing unrelated subtitles.
        found = []
        for key, values, terms in self._rows:
            rank = min(
                (
                    (value != term, not value.startswith(term), len(value))
                    for value in terms
                    if term in value
                ),
                default=None,
            )
            if rank is not None:
                found.append((rank, key, values))
        found.sort()
        return {
            "count": len(found),
            "matches": [
                {
                    "sheet": sheet[:-4],
                    "id": identifier,
                    "text": dict(zip(PROFILES, values, strict=True)),
                }
                for _, (sheet, identifier), values in found[:MAX_MATCHES]
            ],
        }
