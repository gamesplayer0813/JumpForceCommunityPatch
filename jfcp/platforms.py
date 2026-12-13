"""The shipping toolkit supports the Windows 11 x64 client only."""

import os
import platform
import sys

from .i18n import tr


def supported() -> bool:
    if sys.platform != "win32":
        return False
    version = sys.getwindowsversion()
    # Windows 10 and 11 both report NT 10.0. Server builds overlap too.
    machine = os.environ.get("PROCESSOR_ARCHITEW6432") or platform.machine()
    return (
        version.product_type == 1
        and (version.major, version.minor) == (10, 0)
        and version.build >= 22000
        # Older Python versions name all NT 10.0 clients "10", even on 11.
        and platform.release() in {"10", "11"}
        and machine.lower() in {"amd64", "x86_64"}
    )


def require_windows11() -> None:
    if not supported():
        raise ValueError(tr("platform_error"))
