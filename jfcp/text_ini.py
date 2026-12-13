"""Narrow, reversible changes to UE4's per-user display language."""

import codecs
import re
from dataclasses import dataclass

from .i18n import tr

HEADER = re.compile(r"^\s*\[([^]]+)\]\s*(?:[;#].*)?$")
KEY = re.compile(r"^([ \t]*language[ \t]*=[ \t]*)([^;#\r\n]*?)([ \t]*(?:[;#].*)?)$", re.I)


@dataclass
class Settings:
    lines: list[str]
    encoding: str
    bom: bytes
    newline: str
    section: int | None = None
    index: int | None = None

    @classmethod
    def read(cls, raw: bytes):
        bom, encoding = b"", "utf-8"
        for mark, name in (
            (codecs.BOM_UTF8, "utf-8"),
            (codecs.BOM_UTF16_LE, "utf-16-le"),
            (codecs.BOM_UTF16_BE, "utf-16-be"),
        ):
            if raw.startswith(mark):
                bom, encoding = mark, name
                break
        try:
            text = raw[len(bom) :].decode(encoding)
        except UnicodeError as exc:
            raise ValueError(tr("ini_encoding")) from exc
        if "\0" in text:
            raise ValueError(tr("ini_encoding"))
        newline = re.search(r"\r\n|\r|\n", text)
        settings = cls(
            text.splitlines(keepends=True), encoding, bom, newline[0] if newline else "\r\n"
        )
        inside = False
        for index, line in enumerate(settings.lines):
            value = line.rstrip("\r\n")
            if match := HEADER.fullmatch(value):
                inside = match[1].strip().casefold() == "internationalization"
                if inside:
                    if settings.section is not None:
                        raise ValueError(tr("ini_duplicate"))
                    settings.section = index
            elif inside and KEY.fullmatch(value):
                if settings.index is not None:
                    raise ValueError(tr("ini_duplicate"))
                settings.index = index
            elif inside and re.match(r"^\s*[-+.!]language\s*=", value, re.I):
                raise ValueError(tr("ini_duplicate"))
        return settings

    @property
    def language(self) -> str | None:
        if self.index is None:
            return None
        return KEY.fullmatch(self.lines[self.index].rstrip("\r\n"))[2]

    def render(self, language: str | None, *, remove_section: bool = False) -> bytes:
        """Replace the key only, preserving comments, audio groups and game preferences."""
        lines = self.lines.copy()
        if self.index is not None:
            original = lines[self.index]
            if language is None:
                del lines[self.index]
                if remove_section and self.section is not None:
                    after = lines[self.section + 1 :]
                    if not after or HEADER.fullmatch(after[0].rstrip("\r\n")):
                        del lines[self.section]
            else:
                body = original.rstrip("\r\n")
                match = KEY.fullmatch(body)
                lines[self.index] = match[1] + language + match[3] + original[len(body) :]
        elif language is not None:
            if self.section is None:
                if lines and not lines[-1].endswith(("\r", "\n")):
                    lines[-1] += self.newline
                lines.append("[Internationalization]" + self.newline)
                position = len(lines)
            else:
                position = self.section + 1
                if not lines[self.section].endswith(("\r", "\n")):
                    lines[self.section] += self.newline
            lines.insert(position, "Language=" + language + self.newline)
        return self.bom + "".join(lines).encode(self.encoding)
