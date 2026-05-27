"""Brief on-screen notification after capture."""

from __future__ import annotations

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget


class CaptureToast(QWidget):
    """Small always-on-top toast shown after a successful capture."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._title = QLabel("FlashCap")
        self._message = QLabel()
        self._title.setStyleSheet("font-size: 14px; font-weight: 700; color: #89b4fa;")
        self._message.setStyleSheet("font-size: 12px; color: #cdd6f4;")
        self._message.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addWidget(self._title)
        layout.addWidget(self._message)

        self.setStyleSheet(
            """
            CaptureToast {
                background-color: rgb(30, 30, 46);
                border: 2px solid rgb(137, 180, 250);
                border-radius: 12px;
            }
            """
        )
        self.adjustSize()
        self.hide()

    def show_message(self, text: str, duration_ms: int = 3500) -> None:
        self._message.setText(text)
        self.adjustSize()
        self._position_bottom_right()
        self.show()
        self.raise_()
        QTimer.singleShot(duration_ms, self.hide)

    def _position_bottom_right(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        x = available.right() - self.width() - 24
        y = available.bottom() - self.height() - 24
        self.move(x, y)
