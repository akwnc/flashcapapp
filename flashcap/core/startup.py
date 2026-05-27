"""Windows startup (Run registry) integration."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from flashcap.core.paths import app_root, is_frozen

if sys.platform == "win32":
    import winreg
else:
    winreg = None  # type: ignore[assignment]

APP_REGISTRY_NAME = "FlashCap"
RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _main_script() -> Path:
    return app_root() / "main.py"


def _pythonw_executable() -> Path:
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    if pythonw.exists():
        return pythonw

    pyw = shutil.which("pyw")
    if pyw:
        return Path(pyw)

    return exe


def build_startup_command() -> str:
    """Build a startup command that launches FlashCap in tray-only mode."""
    if is_frozen():
        return f'"{Path(sys.executable)}" --tray-only'

    launcher = _pythonw_executable()
    script = _main_script()
    return f'"{launcher}" "{script}" --tray-only'


def is_startup_enabled() -> bool:
    if sys.platform != "win32":
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, APP_REGISTRY_NAME)
            return True
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> None:
    if sys.platform != "win32":
        raise OSError("Windows ile başlatma yalnızca Windows'ta desteklenir.")

    if enabled:
        command = build_startup_command()
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, APP_REGISTRY_NAME, 0, winreg.REG_SZ, command)
        return

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, APP_REGISTRY_NAME)
    except FileNotFoundError:
        pass
