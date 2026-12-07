import os
import sys
import time
import ctypes
import socket
import platform
from typing import Any, Dict

PLUGIN_META = {
    "name": "system_pulse",
    "description": "KAM v4.0 sistem nabzı: işletim sistemi platformu, hostname, çalışma süresi ve zaman damgası döndürür.",
    "version": "1.0.0",
    "parameters": {},
}


def _get_uptime_seconds() -> float:
    if sys.platform == "win32":
        try:
            get_tick64 = ctypes.windll.kernel32.GetTickCount64
            get_tick64.restype = ctypes.c_ulonglong
            return round(float(get_tick64()) / 1000.0, 1)
        except Exception:
            pass
    elif os.path.isfile("/proc/uptime"):
        try:
            with open("/proc/uptime", "r", encoding="utf-8") as f:
                return round(float(f.read().split()[0]), 1)
        except Exception:
            pass
    return 0.0


def run(args: Dict[str, Any]) -> Dict[str, Any]:
    _ = args
    uptime_sec = _get_uptime_seconds()
    return {
        "status": "success",
        "pulse": "KAM v4.0 SOVEREIGN_PULSE_OK",
        "kam_version": "4.0",
        "hostname": socket.gethostname(),
        "os_platform": f"{platform.system()} {platform.release()} ({platform.version()})",
        "architecture": platform.machine(),
        "python_version": sys.version.split()[0],
        "cpu_cores": os.cpu_count() or 1,
        "uptime_sec": uptime_sec,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "epoch": round(time.time(), 3),
    }
