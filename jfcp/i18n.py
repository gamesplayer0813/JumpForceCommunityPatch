"""UI language only. Changing it never changes the game's settings."""

import json
import locale
import os
import sys
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

LANGUAGES = ("en", "zh-CN", "zh-TW", "ja")
ACTIVE = ContextVar("jfcp_language", default="en")


def normalize(value: str) -> str | None:
    tag = value.strip().replace("_", "-").lower().split(".")[0]
    if tag in {"zh-tw", "zh-hk", "zh-mo", "tchinese", "zh-cht"} or tag.startswith("zh-hant"):
        return "zh-TW"
    if tag in {"zh", "zh-cn", "zh-sg", "schinese", "zh-chs"} or tag.startswith("zh-hans"):
        return "zh-CN"
    if tag in {"ja", "jp", "ja-jp", "japanese"}:
        return "ja"
    if tag in {"en", "english"} or tag.startswith("en-"):
        return "en"
    return None


def system_language() -> str:
    if sys.platform == "win32":
        import ctypes

        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        name = locale.windows_locale.get(lang_id, "")
        if tag := normalize(name):
            return tag
    return normalize(locale.getlocale()[0] or "") or "en"


def select_language(value: str | None = None) -> str:
    requested = value if value is not None else os.environ.get("JFCP_LANG", "auto")
    selected = system_language() if requested.lower() == "auto" else normalize(requested)
    if selected is None:
        raise ValueError(tr("invalid_language", requested))
    ACTIVE.set(selected)
    return selected


@lru_cache(maxsize=4)
def catalog(code: str) -> dict[str, str]:
    if code not in LANGUAGES:
        raise ValueError("Unknown locale")
    return json.loads((Path(__file__).with_name("locales") / f"{code}.json").read_text("utf-8"))


def tr(key: str, *args: object) -> str:
    return catalog(ACTIVE.get())[key].format(*args)
