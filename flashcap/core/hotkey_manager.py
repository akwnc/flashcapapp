"""Global keyboard shortcuts — Windows RegisterHotKey with keyboard fallback."""

from __future__ import annotations

import sys
import threading
import time
from typing import TYPE_CHECKING

from PyQt6.QtCore import QAbstractNativeEventFilter, QObject, QTimer, pyqtSignal

from flashcap.core.settings import SettingsStore

if TYPE_CHECKING:
    from PyQt6.QtWidgets import QApplication


def _parse_hotkey(hotkey: str) -> tuple[int, int]:
    """Parse 'ctrl+shift+s' into Windows modifiers and virtual-key code."""
    if sys.platform != "win32":
        raise ValueError("Hotkey parsing is only implemented for Windows.")

    import ctypes

    mod_control = 0x0002
    mod_shift = 0x0004
    mod_alt = 0x0001
    mod_win = 0x0008
    mod_map = {
        "ctrl": mod_control,
        "control": mod_control,
        "alt": mod_alt,
        "shift": mod_shift,
        "win": mod_win,
    }

    parts = hotkey.lower().replace(" ", "").split("+")
    modifiers = 0
    vk: int | None = None

    for part in parts:
        if part in mod_map:
            modifiers |= mod_map[part]
        elif len(part) == 1 and part.isalpha():
            vk = ord(part.upper())
        elif part.startswith("f") and part[1:].isdigit():
            vk = 0x70 + int(part[1:]) - 1
        else:
            raise ValueError(f"Unsupported hotkey part: {part}")

    if vk is None:
        raise ValueError(f"Invalid hotkey (missing key): {hotkey}")

    return modifiers, vk


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32

    WM_HOTKEY = 0x0312
    HOTKEY_ID_PANEL = 1
    HOTKEY_ID_SELECTION = 2
    HOTKEY_ID_FULLSCREEN = 3
    ERROR_HOTKEY_ALREADY_REGISTERED = 1409

    class _MSG(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("message", wintypes.UINT),
            ("wParam", wintypes.WPARAM),
            ("lParam", wintypes.LPARAM),
            ("time", wintypes.DWORD),
            ("pt", wintypes.POINT),
        ]

    class _WinHotkeyFilter(QAbstractNativeEventFilter):
        def __init__(self, manager: "HotkeyManager") -> None:
            super().__init__()
            self._manager = manager

        def nativeEventFilter(self, event_type, message):
            if event_type != b"windows_generic_MSG":
                return False, 0

            msg = _MSG.from_address(int(message))
            if msg.message != WM_HOTKEY:
                return False, 0

            if msg.wParam == HOTKEY_ID_PANEL:
                self._manager._emit_panel()
            elif msg.wParam == HOTKEY_ID_SELECTION:
                self._manager._emit_selection()
            elif msg.wParam == HOTKEY_ID_FULLSCREEN:
                self._manager._emit_fullscreen()
            return False, 0


class HotkeyManager(QObject):
    """Registers global hotkeys and forwards them to the Qt main thread."""

    panel_triggered = pyqtSignal()
    selection_triggered = pyqtSignal()
    fullscreen_triggered = pyqtSignal()
    hotkeys_changed = pyqtSignal()
    registration_failed = pyqtSignal(str)

    def __init__(
        self,
        settings: SettingsStore,
        app: QApplication | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._app = app
        self._running = False
        self._use_windows = sys.platform == "win32"
        self._win_filter: _WinHotkeyFilter | None = None
        self._keyboard_registered: list = []
        self._keyboard_thread: threading.Thread | None = None

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        try:
            if self._use_windows:
                self._register_windows_hotkeys()
            else:
                self._register_keyboard_hotkeys()
        except Exception as exc:
            self.registration_failed.emit(str(exc))

    def stop(self) -> None:
        self._running = False
        if self._use_windows:
            self._unregister_windows_hotkeys()
        else:
            self._unregister_keyboard_hotkeys()

    def reload_hotkeys(self) -> None:
        if self._use_windows:
            self._unregister_windows_hotkeys()
            if self._running:
                try:
                    self._register_windows_hotkeys()
                except Exception as exc:
                    self.registration_failed.emit(str(exc))
        else:
            self._unregister_keyboard_hotkeys()
            if self._running:
                try:
                    self._register_keyboard_hotkeys()
                except Exception as exc:
                    self.registration_failed.emit(str(exc))
        self.hotkeys_changed.emit()

    def _emit_panel(self) -> None:
        QTimer.singleShot(0, lambda: self.panel_triggered.emit())

    def _emit_selection(self) -> None:
        QTimer.singleShot(0, lambda: self.selection_triggered.emit())

    def _emit_fullscreen(self) -> None:
        QTimer.singleShot(0, lambda: self.fullscreen_triggered.emit())

    def _register_windows_hotkeys(self) -> None:
        if self._app is None:
            raise RuntimeError("QApplication is required for Windows hotkeys.")

        if self._win_filter is None:
            self._win_filter = _WinHotkeyFilter(self)
            self._app.installNativeEventFilter(self._win_filter)

        self._register_one(HOTKEY_ID_PANEL, self._settings.panel_hotkey)
        self._register_one(HOTKEY_ID_SELECTION, self._settings.selection_hotkey)
        self._register_one(HOTKEY_ID_FULLSCREEN, self._settings.fullscreen_hotkey)

    def _register_one(self, hotkey_id: int, hotkey: str) -> None:
        modifiers, vk = _parse_hotkey(hotkey)
        if not user32.RegisterHotKey(None, hotkey_id, modifiers, vk):
            error_code = ctypes.get_last_error()
            if error_code == ERROR_HOTKEY_ALREADY_REGISTERED:
                raise RuntimeError(
                    f"'{hotkey}' başka bir uygulama tarafından kullanılıyor. "
                    "Ayarlar'dan farklı bir kısayol seçin."
                )
            raise RuntimeError(f"'{hotkey}' kaydedilemedi (Windows hata {error_code}).")

    def _unregister_windows_hotkeys(self) -> None:
        user32.UnregisterHotKey(None, HOTKEY_ID_PANEL)
        user32.UnregisterHotKey(None, HOTKEY_ID_SELECTION)
        user32.UnregisterHotKey(None, HOTKEY_ID_FULLSCREEN)
        if self._app is not None and self._win_filter is not None:
            self._app.removeNativeEventFilter(self._win_filter)
            self._win_filter = None

    def _register_keyboard_hotkeys(self) -> None:
        import keyboard

        panel_handle = keyboard.add_hotkey(
            self._settings.panel_hotkey,
            self._emit_panel,
            suppress=False,
        )
        selection_handle = keyboard.add_hotkey(
            self._settings.selection_hotkey,
            self._emit_selection,
            suppress=False,
        )
        fullscreen_handle = keyboard.add_hotkey(
            self._settings.fullscreen_hotkey,
            self._emit_fullscreen,
            suppress=False,
        )
        self._keyboard_registered.append(panel_handle)
        self._keyboard_registered.append(selection_handle)
        self._keyboard_registered.append(fullscreen_handle)
        self._keyboard_thread = threading.Thread(target=self._keyboard_keepalive, daemon=True)
        self._keyboard_thread.start()

    def _unregister_keyboard_hotkeys(self) -> None:
        import keyboard

        for handle in self._keyboard_registered:
            try:
                keyboard.remove_hotkey(handle)
            except KeyError:
                pass
        self._keyboard_registered.clear()
        keyboard.unhook_all()

    @staticmethod
    def _keyboard_keepalive() -> None:
        while True:
            time.sleep(0.5)
