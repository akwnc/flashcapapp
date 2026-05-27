"""Persistent application settings backed by QSettings."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QSettings


class SettingsStore:
    """Reads and writes FlashCap user preferences."""

    DEFAULT_SAVE_DIR = Path.home() / "Pictures" / "FlashCap"
    DEFAULT_PANEL_HOTKEY = "ctrl+shift+s"
    DEFAULT_SELECTION_HOTKEY = "ctrl+shift+r"
    DEFAULT_FULLSCREEN_HOTKEY = "ctrl+alt+s"

    def __init__(self) -> None:
        self._settings = QSettings()

    @property
    def save_directory(self) -> Path:
        value = self._settings.value("save_directory", str(self.DEFAULT_SAVE_DIR))
        return Path(str(value))

    @save_directory.setter
    def save_directory(self, path: Path) -> None:
        self._settings.setValue("save_directory", str(path))

    @property
    def panel_hotkey(self) -> str:
        return str(
            self._settings.value(
                "panel_hotkey",
                self._settings.value("region_hotkey", self.DEFAULT_PANEL_HOTKEY),
            )
        )

    @panel_hotkey.setter
    def panel_hotkey(self, hotkey: str) -> None:
        self._settings.setValue("panel_hotkey", hotkey)

    @property
    def selection_hotkey(self) -> str:
        return str(
            self._settings.value("selection_hotkey", self.DEFAULT_SELECTION_HOTKEY)
        )

    @selection_hotkey.setter
    def selection_hotkey(self, hotkey: str) -> None:
        self._settings.setValue("selection_hotkey", hotkey)

    @property
    def fullscreen_hotkey(self) -> str:
        return str(
            self._settings.value("fullscreen_hotkey", self.DEFAULT_FULLSCREEN_HOTKEY)
        )

    @fullscreen_hotkey.setter
    def fullscreen_hotkey(self, hotkey: str) -> None:
        self._settings.setValue("fullscreen_hotkey", hotkey)

    def ensure_save_directory(self) -> Path:
        """Create the save directory if it does not exist."""
        directory = self.save_directory
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def reset_hotkeys(self) -> None:
        self.panel_hotkey = self.DEFAULT_PANEL_HOTKEY
        self.selection_hotkey = self.DEFAULT_SELECTION_HOTKEY
        self.fullscreen_hotkey = self.DEFAULT_FULLSCREEN_HOTKEY

    @property
    def start_with_windows(self) -> bool:
        return str(self._settings.value("start_with_windows", "false")).lower() == "true"

    @start_with_windows.setter
    def start_with_windows(self, value: bool) -> None:
        self._settings.setValue("start_with_windows", "true" if value else "false")

    @property
    def welcome_shown(self) -> bool:
        return str(self._settings.value("welcome_shown", "false")).lower() == "true"

    @welcome_shown.setter
    def welcome_shown(self, value: bool) -> None:
        self._settings.setValue("welcome_shown", "true" if value else "false")
