"""Compact frameless draggable icon toolbar."""

from __future__ import annotations

import sys

from PyQt6.QtCore import QPoint, Qt, pyqtSignal, QSize
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QPalette
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QSizePolicy,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


def _force_foreground(widget: QWidget) -> None:
    widget.raise_()
    widget.activateWindow()
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.user32.SetForegroundWindow(int(widget.winId()))
        except Exception:
            pass


class _DragHandle(QWidget):
    """Left grip — drag the toolbar anywhere on screen."""

    def __init__(self, toolbar: "MiniToolbar") -> None:
        super().__init__(toolbar)
        self._toolbar = toolbar
        self._drag_offset: QPoint | None = None
        self.setFixedSize(18, 36)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.setToolTip("Taşı")

    def paintEvent(self, _event) -> None:
        from PyQt6.QtGui import QPainter

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor(137, 180, 250, 160))
        x = self.width() // 2
        for y in (11, 18, 25):
            painter.drawEllipse(x - 1, y - 1, 3, 3)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self._toolbar.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._toolbar.move(event.globalPosition().toPoint() - self._drag_offset)
            self._toolbar.mark_user_positioned()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)


class MiniToolbar(QDialog):
    region_requested = pyqtSignal()
    fullscreen_requested = pyqtSignal()
    save_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    exit_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._user_positioned = False
        self._saved_pos = QPoint()

        self.setModal(False)
        self.setObjectName("flashcapToolbar")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setAutoFillBackground(True)

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(24, 24, 37))
        self.setPalette(palette)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self._panel = QFrame()
        self._panel.setObjectName("toolbarPanel")
        outer.addWidget(self._panel)

        row = QHBoxLayout(self._panel)
        row.setContentsMargins(5, 5, 7, 5)
        row.setSpacing(3)

        self._drag = _DragHandle(self)
        row.addWidget(self._drag)

        sep1 = self._separator()
        row.addWidget(sep1)

        style = self.style()
        assert style is not None

        self._region_button = self._icon_button(
            style.standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView),
            "Bölge Seç",
            self._on_region,
        )
        self._fullscreen_button = self._icon_button(
            style.standardIcon(QStyle.StandardPixmap.SP_DesktopIcon),
            "Tam Ekran",
            self._on_fullscreen,
        )
        self._save_button = self._icon_button(
            style.standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton),
            "Kaydet",
            self._on_save,
        )

        row.addWidget(self._region_button)
        row.addWidget(self._fullscreen_button)
        row.addWidget(self._save_button)

        row.addWidget(self._separator())

        self._settings_button = self._icon_button(
            style.standardIcon(QStyle.StandardPixmap.SP_FileDialogContentsView),
            "Ayarlar",
            self._on_settings,
        )
        self._exit_button = self._icon_button(
            style.standardIcon(QStyle.StandardPixmap.SP_DialogCloseButton),
            "Çıkış",
            self._on_exit,
        )

        row.addWidget(self._settings_button)
        row.addWidget(self._exit_button)

        self.setStyleSheet(
            """
            QFrame#toolbarPanel {
                background-color: rgb(24, 24, 37);
                border: 1px solid rgb(69, 71, 90);
                border-radius: 14px;
            }
            QToolButton#toolbarIconButton {
                background-color: transparent;
                border: none;
                border-radius: 9px;
                padding: 7px;
                min-width: 34px;
                max-width: 34px;
                min-height: 34px;
                max-height: 34px;
            }
            QToolButton#toolbarIconButton:hover {
                background-color: rgb(49, 50, 68);
            }
            QToolButton#toolbarIconButton:pressed {
                background-color: rgb(137, 180, 250);
            }
            QFrame#toolbarSep {
                background-color: rgb(69, 71, 90);
                max-width: 1px;
                min-width: 1px;
                margin-top: 8px;
                margin-bottom: 8px;
            }
            """
        )
        self.setFixedHeight(48)
        self.adjustSize()
        self.hide()

    def mark_user_positioned(self) -> None:
        self._user_positioned = True
        self._saved_pos = self.pos()

    def show_panel(self) -> None:
        if self._user_positioned:
            self.move(self._saved_pos)
        else:
            self._position_top_center()
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        _force_foreground(self)

    def hide_panel(self) -> None:
        if self.isVisible():
            self._saved_pos = self.pos()
        self.hide()

    show_animated = show_panel
    hide_immediately = hide_panel
    hide_animated = hide_panel

    def closeEvent(self, event) -> None:
        event.ignore()
        self.hide_panel()

    @staticmethod
    def _separator() -> QFrame:
        line = QFrame()
        line.setObjectName("toolbarSep")
        line.setFrameShape(QFrame.Shape.VLine)
        line.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        return line

    def _icon_button(self, icon: QIcon, tooltip: str, slot) -> QToolButton:
        button = QToolButton()
        button.setObjectName("toolbarIconButton")
        button.setIcon(icon)
        button.setIconSize(QSize(18, 18))
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(slot)
        return button

    def _on_region(self) -> None:
        self.region_requested.emit()

    def _on_fullscreen(self) -> None:
        self.fullscreen_requested.emit()

    def _on_save(self) -> None:
        self.save_requested.emit()

    def _on_settings(self) -> None:
        self.settings_requested.emit()

    def _on_exit(self) -> None:
        self.exit_requested.emit()

    def _position_top_center(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        x = available.x() + (available.width() - self.width()) // 2
        y = available.y() + 28
        self.move(x, y)
