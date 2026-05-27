"""Settings dialog — save folder, hotkeys."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from flashcap.core.settings import SettingsStore
from flashcap.core import startup as windows_startup


class SettingsDialog(QDialog):
    def __init__(self, settings: SettingsStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self.setWindowTitle("FlashCap Ayarları")
        self.setModal(True)
        self.setMinimumWidth(520)

        title = QLabel("FlashCap Ayarları")
        title.setStyleSheet("font-size: 18px; font-weight: 600;")

        subtitle = QLabel("Ekran görüntülerinin kaydedileceği klasörü ve kısayol tuşlarını ayarlayın.")
        subtitle.setStyleSheet("color: #a6adc8;")
        subtitle.setWordWrap(True)

        self._save_dir_input = QLineEdit()
        self._save_dir_input.setPlaceholderText(str(SettingsStore.DEFAULT_SAVE_DIR))

        browse_button = QPushButton("Gözat...")
        browse_button.clicked.connect(self._browse_directory)
        open_folder_button = QPushButton("Klasörü Aç")
        open_folder_button.clicked.connect(self._open_save_folder)
        reset_folder_button = QPushButton("Varsayılan")
        reset_folder_button.clicked.connect(self._reset_folder)

        folder_buttons = QHBoxLayout()
        folder_buttons.addWidget(browse_button)
        folder_buttons.addWidget(open_folder_button)
        folder_buttons.addWidget(reset_folder_button)

        folder_hint = QLabel(
            "Her ekran görüntüsü otomatik olarak bu klasöre\n"
            "FlashCap_YYYYMMDD_HHMMSS.png adıyla kaydedilir."
        )
        folder_hint.setStyleSheet("color: #a6adc8; font-size: 12px;")

        self._panel_hotkey_input = QLineEdit()
        self._selection_hotkey_input = QLineEdit()
        self._fullscreen_hotkey_input = QLineEdit()

        self._startup_checkbox = QCheckBox("Windows başlatıldığında FlashCap'i aç")
        self._startup_checkbox.setToolTip(
            "Açıkken uygulama Windows ile birlikte başlar.\n"
            "Yalnızca sistem tepsisinde çalışır, toolbar otomatik açılmaz."
        )
        if sys.platform != "win32":
            self._startup_checkbox.setEnabled(False)

        startup_hint = QLabel(
            "Etkinleştirildiğinde FlashCap görev çubuğunda (tray) arka planda başlar."
        )
        startup_hint.setStyleSheet("color: #a6adc8; font-size: 12px;")
        startup_hint.setWordWrap(True)

        form = QFormLayout()
        form.addRow("Kayıt klasörü", self._save_dir_input)
        form.addRow("", folder_buttons)
        form.addRow("", folder_hint)
        form.addRow("Başlangıç", self._startup_checkbox)
        form.addRow("", startup_hint)
        form.addRow("Panel kısayolu", self._panel_hotkey_input)
        form.addRow("Bölge seç kısayolu", self._selection_hotkey_input)
        form.addRow("Tam ekran kısayolu", self._fullscreen_hotkey_input)

        reset_hotkeys_button = QPushButton("Kısayolları Sıfırla")
        reset_hotkeys_button.clicked.connect(self._reset_hotkeys)
        cancel_button = QPushButton("İptal")
        cancel_button.clicked.connect(self.reject)
        save_button = QPushButton("Kaydet")
        save_button.setObjectName("primaryButton")
        save_button.clicked.connect(self._save)

        buttons = QHBoxLayout()
        buttons.addWidget(reset_hotkeys_button)
        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(12)
        layout.addLayout(form)
        layout.addSpacing(16)
        layout.addLayout(buttons)

        self.reload_from_settings()

    def reload_from_settings(self) -> None:
        self._save_dir_input.setText(str(self._settings.save_directory))
        self._panel_hotkey_input.setText(self._settings.panel_hotkey)
        self._selection_hotkey_input.setText(self._settings.selection_hotkey)
        self._fullscreen_hotkey_input.setText(self._settings.fullscreen_hotkey)
        if sys.platform == "win32":
            enabled = windows_startup.is_startup_enabled()
            self._startup_checkbox.setChecked(enabled)
            self._settings.start_with_windows = enabled
        else:
            self._startup_checkbox.setChecked(False)

    def _browse_directory(self) -> None:
        start_dir = self._save_dir_input.text().strip() or str(SettingsStore.DEFAULT_SAVE_DIR)
        directory = QFileDialog.getExistingDirectory(
            self,
            "Kayıt Klasörünü Seç",
            start_dir,
        )
        if directory:
            self._save_dir_input.setText(directory)

    def _open_save_folder(self) -> None:
        folder = self._save_dir_input.text().strip() or str(SettingsStore.DEFAULT_SAVE_DIR)
        path = Path(folder)
        path.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=False)
        else:
            subprocess.run(["xdg-open", str(path)], check=False)

    def _reset_folder(self) -> None:
        self._save_dir_input.setText(str(SettingsStore.DEFAULT_SAVE_DIR))

    def _reset_hotkeys(self) -> None:
        self._panel_hotkey_input.setText(SettingsStore.DEFAULT_PANEL_HOTKEY)
        self._selection_hotkey_input.setText(SettingsStore.DEFAULT_SELECTION_HOTKEY)
        self._fullscreen_hotkey_input.setText(SettingsStore.DEFAULT_FULLSCREEN_HOTKEY)

    def _save(self) -> None:
        save_dir_text = self._save_dir_input.text().strip()
        panel_hotkey = self._panel_hotkey_input.text().strip().lower()
        selection_hotkey = self._selection_hotkey_input.text().strip().lower()
        fullscreen_hotkey = self._fullscreen_hotkey_input.text().strip().lower()

        if not save_dir_text:
            QMessageBox.warning(self, "FlashCap", "Kayıt klasörü boş olamaz.")
            return

        save_dir = Path(save_dir_text)
        if not panel_hotkey or not selection_hotkey or not fullscreen_hotkey:
            QMessageBox.warning(self, "FlashCap", "Kısayol tuşları boş olamaz.")
            return

        hotkeys = [panel_hotkey, selection_hotkey, fullscreen_hotkey]
        if len(set(hotkeys)) != len(hotkeys):
            QMessageBox.warning(self, "FlashCap", "Her kısayol farklı olmalıdır.")
            return

        try:
            save_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            QMessageBox.warning(self, "FlashCap", f"Klasör oluşturulamadı:\n{exc}")
            return

        if not os.access(save_dir, os.W_OK):
            QMessageBox.warning(self, "FlashCap", f"Bu klasöre yazma izni yok:\n{save_dir}")
            return

        self._settings.save_directory = save_dir
        self._settings.panel_hotkey = panel_hotkey
        self._settings.selection_hotkey = selection_hotkey
        self._settings.fullscreen_hotkey = fullscreen_hotkey

        if sys.platform == "win32":
            try:
                want_startup = self._startup_checkbox.isChecked()
                windows_startup.set_startup_enabled(want_startup)
                self._settings.start_with_windows = want_startup
            except OSError as exc:
                QMessageBox.warning(
                    self,
                    "FlashCap",
                    f"Windows başlangıç ayarı kaydedilemedi:\n{exc}",
                )
                return

        self.accept()
