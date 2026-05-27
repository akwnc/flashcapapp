"""Application bootstrap: system tray, hotkeys, and UI wiring."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, pyqtSlot
from PyQt6.QtGui import QAction, QIcon, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from flashcap.core.capture_manager import CaptureManager
from flashcap.core.hotkey_manager import HotkeyManager
from flashcap.core.paths import resource_path
from flashcap.core.settings import SettingsStore
from flashcap.ui.capture_toast import CaptureToast
from flashcap.ui.mini_toolbar import MiniToolbar
from flashcap.ui.screen_capture_overlay import ScreenCaptureOverlay
from flashcap.ui.settings_dialog import SettingsDialog


class MainApplication(QObject):
    """Root controller — must be a QObject so Qt keeps signal connections alive."""

    def __init__(self, app: QApplication, *, tray_only: bool = False) -> None:
        super().__init__(app)
        self._app = app
        self._tray_only = tray_only
        self._settings = SettingsStore()
        self._settings.ensure_save_directory()
        self._dialog_stylesheet = ""
        self._pending_rect = None

        self._load_stylesheet()

        self._capture_manager = CaptureManager(self._settings, self)
        self._hotkey_manager = HotkeyManager(self._settings, app, self)
        self._mini_toolbar = MiniToolbar()
        self._overlay = ScreenCaptureOverlay()
        self._overlay.force_stop()
        self._settings_dialog = SettingsDialog(self._settings, self._mini_toolbar)
        self._toast = CaptureToast()

        self._setup_tray()
        self._connect_signals()

        self._hotkey_manager.start()
        if not self._tray_only:
            self._tray.showMessage(
                "FlashCap",
                "Arka planda çalışıyor. Paneli açmak için tray ikonuna tıklayın.",
                QSystemTrayIcon.MessageIcon.Information,
                3500,
            )

    def _load_stylesheet(self) -> None:
        stylesheet_path = resource_path("resources", "styles.qss")
        if stylesheet_path.exists():
            self._dialog_stylesheet = stylesheet_path.read_text(encoding="utf-8")

    def _setup_tray(self) -> None:
        self._tray = QSystemTrayIcon(self._app)
        self._tray.setIcon(self._build_tray_icon())
        self._tray.setToolTip("FlashCap — Paneli açmak için tıklayın")

        # Keep menu and actions as instance attrs — otherwise Python GC breaks tray clicks.
        self._tray_menu = QMenu()
        if self._dialog_stylesheet:
            self._tray_menu.setStyleSheet(self._dialog_stylesheet)

        self._action_panel = QAction("Paneli Aç", self)
        self._action_region = QAction("Bölge Seç", self)
        self._action_fullscreen = QAction("Tam Ekran", self)
        self._action_settings = QAction("Ayarlar", self)
        self._action_exit = QAction("Çıkış", self)

        self._action_panel.triggered.connect(self._show_toolbar)
        self._action_region.triggered.connect(self._start_region_capture)
        self._action_fullscreen.triggered.connect(self._capture_fullscreen)
        self._action_settings.triggered.connect(self._show_settings)
        self._action_exit.triggered.connect(self._quit)

        self._tray_menu.addAction(self._action_panel)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction(self._action_region)
        self._tray_menu.addAction(self._action_fullscreen)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction(self._action_settings)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction(self._action_exit)

        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()
        self._app.setWindowIcon(self._tray.icon())

    def _connect_signals(self) -> None:
        self._hotkey_manager.panel_triggered.connect(self._show_toolbar)
        self._hotkey_manager.selection_triggered.connect(self._start_region_capture)
        self._hotkey_manager.fullscreen_triggered.connect(self._capture_fullscreen)

        self._mini_toolbar.region_requested.connect(self._start_region_capture)
        self._mini_toolbar.fullscreen_requested.connect(self._capture_fullscreen)
        self._mini_toolbar.save_requested.connect(self._save_last_capture)
        self._mini_toolbar.settings_requested.connect(self._show_settings)
        self._mini_toolbar.exit_requested.connect(self._quit)

        self._overlay.region_selected.connect(self._on_region_selected)
        self._overlay.selection_cancelled.connect(self._on_selection_cancelled)

        self._capture_manager.capture_completed.connect(self._on_capture_completed)
        self._capture_manager.capture_failed.connect(self._on_capture_failed)
        self._hotkey_manager.registration_failed.connect(self._on_hotkey_registration_failed)

    def _build_tray_icon(self) -> QIcon:
        from PyQt6.QtGui import QPainter, QColor

        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor("#1e1e2e"))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#89b4fa"))
        painter.setPen(QColor("#1e1e2e"))
        painter.drawRoundedRect(12, 12, 40, 40, 10, 10)
        painter.end()
        return QIcon(pixmap)

    @pyqtSlot()
    def _hide_to_tray(self) -> None:
        self._overlay.force_stop()
        self._mini_toolbar.hide_panel()

    @pyqtSlot()
    def _show_toolbar(self) -> None:
        self._overlay.force_stop()
        self._mini_toolbar.show_panel()

    @pyqtSlot()
    def _start_region_capture(self) -> None:
        self._overlay.force_stop()
        self._mini_toolbar.hide_panel()
        QApplication.processEvents()
        QTimer.singleShot(100, self._overlay.start)

    @pyqtSlot()
    def _capture_fullscreen(self) -> None:
        self._mini_toolbar.hide_panel()
        self._overlay.force_stop()
        QApplication.processEvents()
        QTimer.singleShot(250, self._capture_manager.capture_fullscreen)

    def _on_region_selected(self, global_rect, pixmap) -> None:
        if pixmap is not None and not pixmap.isNull():
            self._capture_manager.capture_pixmap(pixmap)
            return
        self._pending_rect = global_rect
        QTimer.singleShot(250, self._capture_pending_region)

    @pyqtSlot()
    def _capture_pending_region(self) -> None:
        if self._pending_rect is None:
            return
        rect = self._pending_rect
        self._pending_rect = None
        self._capture_manager.capture_region(rect)

    @pyqtSlot()
    def _on_selection_cancelled(self) -> None:
        self._mini_toolbar.show_panel()

    @pyqtSlot()
    def _save_last_capture(self) -> None:
        path = self._capture_manager.save_as_dialog(self._mini_toolbar)
        if path:
            self._toast.show_message(f"Kaydedildi:\n{path}")

    @pyqtSlot()
    def _show_settings(self) -> None:
        self._mini_toolbar.hide_panel()
        if self._dialog_stylesheet:
            self._settings_dialog.setStyleSheet(self._dialog_stylesheet)
        self._settings_dialog.reload_from_settings()
        if self._settings_dialog.exec():
            self._hotkey_manager.reload_hotkeys()
        self._mini_toolbar.show_panel()

    def _on_capture_completed(self, _pixmap, path: str) -> None:
        folder = str(Path(path).parent)
        self._toast.show_message(
            f"Panoya kopyalandı.\nKayıt klasörü:\n{folder}\nDosya:\n{Path(path).name}"
        )
        self._tray.showMessage(
            "FlashCap",
            f"Kaydedildi.\nPaneli tekrar açmak için tray ikonuna tıklayın.",
            QSystemTrayIcon.MessageIcon.Information,
            4000,
        )
        self._hide_to_tray()

    def _on_capture_failed(self, message: str) -> None:
        QMessageBox.warning(self._mini_toolbar, "FlashCap Hatası", message)
        self._mini_toolbar.show_panel()

    def _on_hotkey_registration_failed(self, message: str) -> None:
        QMessageBox.warning(
            self._mini_toolbar,
            "FlashCap — Kısayol Hatası",
            f"Global kısayollar kaydedilemedi.\n\n{message}",
        )
        self._show_toolbar()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._show_toolbar()

    @pyqtSlot()
    def _quit(self) -> None:
        self._hotkey_manager.stop()
        self._tray.hide()
        self._app.quit()
