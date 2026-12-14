"""Read-only Windows lock sampling and lifecycle of a single Steam test process."""

import ctypes
import json
import os
import struct
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .combat import require
from .game import SHIPPING
from .i18n import tr
from .platforms import require_windows11


def lock_flag(data: bytes) -> bool:
    """Read only the header of WTSINFOEXW on Windows 11 x64."""
    require(len(data) == 20, tr("trial_session"))
    level, _, _, flag = struct.unpack("<I4xIIi", data)
    require(level == 1 and flag in (0, 1), tr("trial_session"))
    return flag == 0


def locked() -> bool:
    require_windows11()
    api = ctypes.WinDLL("wtsapi32.dll", use_last_error=True)
    query = api.WTSQuerySessionInformationW
    query.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_uint32),
    ]
    query.restype = ctypes.c_int
    pointer, count = ctypes.c_void_p(), ctypes.c_uint32()
    # WTS_CURRENT_SERVER_HANDLE, WTS_CURRENT_SESSION, WTSSessionInfoEx
    if not query(None, 0xFFFFFFFF, 25, ctypes.byref(pointer), ctypes.byref(count)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        require(pointer.value and count.value >= 20, tr("trial_session"))
        return lock_flag(ctypes.string_at(pointer, 20))
    finally:
        api.WTSFreeMemory.argtypes = [ctypes.c_void_p]
        api.WTSFreeMemory.restype = None
        api.WTSFreeMemory(pointer)


@dataclass(frozen=True)
class Instance:
    pid: int
    created: int


# Management of this test's game process only. No input events, focus changes,
# logon actions, screenshots or forced termination. Pass values strictly as data.
_QUERY = r"""
$ErrorActionPreference = "Stop"
$session = [System.Diagnostics.Process]::GetCurrentProcess().SessionId
$processes = @(Get-Process -Name 'JUMP_FORCE-Win64-Shipping' -ErrorAction SilentlyContinue |
    Where-Object { $_.SessionId -eq $session -and $_.Path -eq $env:JFCP_EXE })
if ($processes.Count -gt 1) { throw 'Ambiguous game process' }
if ($processes.Count -eq 0) { 'null'; exit }
$game = $processes[0]
$created = $game.StartTime.ToUniversalTime().ToFileTimeUtc()
if ($env:JFCP_CLOSE -eq 'yes') {
    if ($game.Id -ne [int]$env:JFCP_PID -or $created -ne [long]$env:JFCP_CREATED) {
        throw 'Game instance changed'
    }
    $game.CloseMainWindow() | ConvertTo-Json -Compress
} else {
    @{pid=$game.Id; created=$created} | ConvertTo-Json -Compress
}
"""


def _process(game: Path, close: Instance | None = None):
    require_windows11()
    shell = Path(os.environ["SYSTEMROOT"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    env = dict(os.environ, JFCP_EXE=str(game / SHIPPING), JFCP_CLOSE="no")
    if close:
        env.update(JFCP_CLOSE="yes", JFCP_PID=str(close.pid), JFCP_CREATED=str(close.created))
    result = subprocess.run(
        [shell, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", _QUERY],
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        capture_output=True,
        timeout=15,
        env=env,
    )
    return json.loads(result.stdout)


def instance(game: Path) -> Instance | None:
    data = _process(game)
    if data is None:
        return None
    return Instance(data["pid"], data["created"])


def request_exit(game: Path, process: Instance) -> bool:
    return _process(game, process) is True


def using_file(process: Instance, path: Path) -> bool | None:
    """Ask Restart Manager about one known file, without changing any application."""
    from ctypes import wintypes as wt

    class FileUser(ctypes.Structure):
        _fields_ = [
            ("pid", wt.DWORD),
            ("start", wt.FILETIME),
            ("app", wt.WCHAR * 256),
            ("service", wt.WCHAR * 64),
            ("kind", wt.DWORD),
            ("state", wt.DWORD),
            ("session", wt.DWORD),
            ("can_restart", wt.BOOL),
        ]

    rm = ctypes.WinDLL("rstrtmgr.dll")
    key = ctypes.create_unicode_buffer(33)
    handle = wt.DWORD()
    if rm.RmStartSession(ctypes.byref(handle), 0, key):
        return None
    try:
        files = (wt.LPCWSTR * 1)(str(path))
        if rm.RmRegisterResources(handle, 1, files, 0, None, 0, None):
            return None
        capacity = 16
        needed, count, reason = wt.UINT(), wt.UINT(capacity), wt.DWORD()
        users = (FileUser * capacity)()
        rc = rm.RmGetList(
            handle, ctypes.byref(needed), ctypes.byref(count), users, ctypes.byref(reason)
        )
        if rc:
            return None
        return any(
            user.pid == process.pid
            and (user.start.dwHighDateTime << 32 | user.start.dwLowDateTime) == process.created
            for user in users[: count.value]
        )
    finally:
        rm.RmEndSession(handle)
