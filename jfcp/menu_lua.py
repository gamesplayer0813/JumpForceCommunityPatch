"""Compile JFCP source and retain the Steam desk registration as a nested function."""

import struct
from pathlib import Path

from .combat import members, require, sha
from .i18n import tr
from .menu_data import replace_members

DESK = "11001_OfflineBattle01.lua"
UNUSED = "9004_TestNpc.lua"
DESK_SHA = "58e0272c8b4c7f0a67cf0dd733700f799ea4263bcbc2a12306527a5d945838f0"
UNUSED_SHA = "63531194a7a1403fe5f25a66fb0e739009df8ad34f3c723b046b5ac218717c05"
# Lua 5.3, little endian, 4-byte instructions, 8-byte size_t, integer and number.
LUA_HEADER = bytes.fromhex("1b4c7561530019930d0a1a0a04080408087856000000000000000000000028774001")


def runtime():
    try:
        import lupa
        from lupa.lua53 import LuaRuntime
    except ImportError as exc:
        raise ValueError(tr("menu_lua")) from exc
    require(lupa.__version__ == "2.8", tr("menu_lua"))
    return LuaRuntime(encoding=None, register_eval=False, register_builtins=False)


def compile_menu(registration: bytes, source: bytes) -> bytes:
    """Nest a stripped chunk without evaluating any installed game code in the builder."""
    lua = runtime()
    dump = lua.eval(b"function(f) return string.dump(f, true) end")
    # Generate a placeholder with exactly one inherited _ENV. Its body will
    # be replaced with the installed registrar, retaining both stock callbacks.
    marker = dump(lua.eval(b"function() return NpcScripts end"))[34:]
    prefix = b"local function register() return NpcScripts end\nregister()\n"
    chunk = dump(lua.compile(prefix + source, mode="t"))
    require(
        registration.startswith(LUA_HEADER)
        and chunk.startswith(LUA_HEADER)
        and chunk.count(marker) == 1
        and registration[34] == 0,
        tr("menu_abi"),
    )
    # The root prototype has no source name or lines. Locate its only upvalue
    # after the code and constant table. Copy no executable paths or file names.
    proto = bytearray(registration[34:])
    pos = 16 + struct.unpack_from("<I", proto, 12)[0] * 4
    count = struct.unpack_from("<I", proto, pos)[0]
    pos += 4
    for _ in range(count):
        kind = proto[pos]
        pos += 1
        if kind == 4 and 0 < proto[pos] < 255:  # short string, size includes length byte
            pos += proto[pos]
        elif kind == 19:  # integer
            pos += 8
        else:
            raise ValueError(tr("menu_abi"))
    require(proto[pos : pos + 6] == b"\x01\0\0\0\x01\0", tr("menu_abi"))
    # Both the parent and child use _ENV as upvalue zero. A nested function
    # inherits that upvalue instead of binding the parent's register zero.
    proto[pos + 4] = 0
    return chunk.replace(marker, bytes(proto), 1)


def vacant_chunk(length: int) -> bytes:
    """Leave a valid inert chunk in the unused test slot, with no trailing garbage."""
    lua = runtime()
    compile_bytes = lua.eval(
        b'function(s) return string.dump(assert(load(s,"@jfcp","t")),true) end'
    )

    def padded(size):
        return compile_bytes(b'local unused = "' + b" " * size + b'"')

    overhead = len(padded(256)) - 256
    require(length >= overhead + 256, tr("menu_room"))
    result = padded(length - overhead)
    require(len(result) == length, tr("menu_room"))
    return result


STARTS = {
    "home": b"nil",
    "offline": b"81",
    "online": b"82",
    "missions": b"84",
    "story": b"85",
    "shop": b"86",
    "upgrade": b"87",
    "avatar": b"88",
    "viewer": b"89",
}


def patch_scripts(data: bytes, npc_scripts: list[int], start: str = "home") -> bytes:
    source = Path(__file__).with_name("menu.lua").read_bytes().replace(b"\r\n", b"\n")
    marker = b"local startup = nil -- JFCP_START"
    require(start in STARTS and source.count(marker) == 1, tr("menu_layout"))
    return wrap_desk(data, npc_scripts, source.replace(marker, b"local startup = " + STARTS[start]))


def wrap_desk(data: bytes, npc_scripts: list[int], source: bytes) -> bytes:
    """Preserve the registered desk and fit a JFCP script into the two verified slots."""
    directory = members(data)
    require(
        npc_scripts.count(11001) == 1
        and 9004 not in npc_scripts
        and 10009004 not in npc_scripts
        and directory[DESK].identifier == 10011001
        and directory[UNUSED].identifier == 10009004,
        tr("menu_layout"),
    )
    desk = directory[DESK].read(data)
    unused = directory[UNUSED].read(data)
    require(sha(desk) == DESK_SHA and sha(unused) == UNUSED_SHA, tr("menu_layout"))
    updated = compile_menu(desk, source)
    vacant = vacant_chunk(len(unused) + len(desk) - len(updated))
    return replace_members(data, {DESK: updated, UNUSED: vacant})
