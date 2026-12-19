"""Best-effort local sizing hints. Never install software or expose filesystem paths."""
import ctypes
import os
from pathlib import Path
import platform
import shutil

GIB = 1024 ** 3


def _ram(system):
    try:
        if system == "Windows":
            kib = ctypes.c_ulonglong()
            if ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(kib)):
                return kib.value * 1024 or None
        else:
            pages, size = os.sysconf("SC_PHYS_PAGES"), os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and size > 0:
                return pages * size
    except (AttributeError, OSError, ValueError):
        pass
    return None


def _storage(system):
    try:
        configured = os.getenv("OLLAMA_MODELS", "").strip()
        if configured:
            folder = Path(configured).expanduser()
            if not folder.is_absolute() or not folder.is_dir():
                return None, "unknown"
            return shutil.disk_usage(folder).free, "models"

        # The Linux service may run under its own account. Treat these as
        # candidate paths only; an external server can use a different volume.
        home = Path.home()
        folders = [home / ".ollama" / "models"]
        if system == "Linux":
            folders.insert(0, Path("/usr/share/ollama/.ollama/models"))
        for folder in folders:
            if folder.is_dir():
                return shutil.disk_usage(folder).free, "models"
        return shutil.disk_usage(home).free, "home"
    except (OSError, RuntimeError, ValueError):
        return None, "unknown"


def _recommend(ram, free):
    """Allow room for a 2.5 or 1 GB download and other local applications."""
    if ram is not None and ram < 8 * GIB:
        return None, "low_memory"
    if free is not None and free < 2 * GIB:
        return None, "low_storage"
    if ram is None or free is None:
        return None, "unknown"
    if ram >= 12 * GIB and free >= 4 * GIB:
        return "qwen3:4b", "recommended"
    return "qwen2.5:1.5b", "lighter"


def profile():
    system = platform.system()
    container = (os.getenv("AUDITOR_OLLAMA") == "host" or
                 Path("/.dockerenv").exists() or Path("/run/.containerenv").exists())
    if container:
        ram, free, scope = None, None, "unknown"
        recommendation, reason = None, "container"
    else:
        ram = _ram(system)
        free, scope = _storage(system)
        recommendation, reason = _recommend(ram, free)
    return dict(system=system, arch=platform.machine(), ram_bytes=ram, free_bytes=free,
                storage_scope=scope, recommendation=recommendation, reason=reason,
                container=container)
