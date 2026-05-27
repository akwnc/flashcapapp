"""Screen capture, clipboard, and file persistence."""

from __future__ import annotations

import sys
from datetime import datetime

from PIL import Image, ImageGrab
from PyQt6.QtCore import QObject, QRect, pyqtSignal
from PyQt6.QtGui import QGuiApplication, QImage, QPixmap
from PyQt6.QtWidgets import QApplication, QFileDialog, QWidget

from flashcap.core.settings import SettingsStore


class CaptureManager(QObject):
    capture_completed = pyqtSignal(QPixmap, str)
    capture_failed = pyqtSignal(str)

    def __init__(self, settings: SettingsStore, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._last_pixmap: QPixmap | None = None
        self._last_auto_path: str = ""

    @property
    def last_pixmap(self) -> QPixmap | None:
        return None if self._last_pixmap is None or self._last_pixmap.isNull() else self._last_pixmap

    @property
    def last_auto_path(self) -> str:
        return self._last_auto_path

    def capture_fullscreen(self) -> None:
        bounds = self._virtual_desktop_bounds()
        if bounds.isEmpty():
            self.capture_failed.emit("Ekran algılanamadı.")
            return
        self._capture_rect(bounds)

    def capture_region(self, global_rect: QRect) -> None:
        if global_rect.width() < 5 or global_rect.height() < 5:
            self.capture_failed.emit("Seçilen alan çok küçük.")
            return

        bounds = self._virtual_desktop_bounds()
        clipped = global_rect.intersected(bounds)
        if clipped.isEmpty():
            self.capture_failed.emit("Seçim görünür ekranların dışında.")
            return
        self._capture_rect(clipped)

    def capture_pixmap(self, pixmap: QPixmap) -> None:
        """Save a pre-composited screenshot (used for multi-monitor region select)."""
        if pixmap is None or pixmap.isNull():
            self.capture_failed.emit("Seçilen bölge görüntüsü oluşturulamadı.")
            return
        self._post_capture(pixmap)

    def _capture_rect(self, rect: QRect) -> None:
        pixmap, error = self._grab_rect(rect)
        if pixmap is None or pixmap.isNull():
            self.capture_failed.emit(error or "Ekran görüntüsü alınamadı.")
            return
        self._post_capture(pixmap)

    def copy_to_clipboard(self, pixmap: QPixmap) -> None:
        clipboard = QApplication.clipboard()
        clipboard.setPixmap(pixmap)
        QApplication.processEvents()

    def save_auto(self, pixmap: QPixmap) -> str:
        directory = self._settings.ensure_save_directory()
        filename = datetime.now().strftime("FlashCap_%Y%m%d_%H%M%S.png")
        path = directory / filename
        if not pixmap.save(str(path), "PNG"):
            raise OSError(f"Görüntü kaydedilemedi: {path}")
        return str(path)

    def save_as_dialog(self, parent: QWidget | None = None) -> str | None:
        if self._last_pixmap is None or self._last_pixmap.isNull():
            self.capture_failed.emit("Kaydedilecek görüntü yok. Önce ekran görüntüsü alın.")
            return None

        default_dir = str(self._settings.ensure_save_directory())
        default_name = datetime.now().strftime("FlashCap_%Y%m%d_%H%M%S.png")
        path, _ = QFileDialog.getSaveFileName(
            parent,
            "Ekran Görüntüsünü Kaydet",
            f"{default_dir}/{default_name}",
            "PNG Images (*.png)",
        )
        if not path:
            return None
        if not path.lower().endswith(".png"):
            path = f"{path}.png"
        if not self._last_pixmap.save(path, "PNG"):
            self.capture_failed.emit(f"Görüntü kaydedilemedi: {path}")
            return None
        return path

    def _grab_rect(self, rect: QRect) -> tuple[QPixmap | None, str | None]:
        error: str | None = None
        if sys.platform == "win32":
            pixmap, error = self._grab_rect_pillow(rect)
            if pixmap is not None and not pixmap.isNull():
                return pixmap, None

        pixmap = self._grab_rect_qt(rect)
        if pixmap is not None and not pixmap.isNull():
            return pixmap, None
        return None, error or "Ekran görüntüsü alınamadı."

    def _grab_rect_pillow(self, rect: QRect) -> tuple[QPixmap | None, str | None]:
        try:
            bbox = (rect.left(), rect.top(), rect.right() + 1, rect.bottom() + 1)
            image = ImageGrab.grab(bbox=bbox, all_screens=True)
            if image.width < 1 or image.height < 1:
                return None, "Pillow boş görüntü döndürdü."
            return self._pil_to_qpixmap(image), None
        except Exception as exc:
            return None, f"Pillow hatası: {exc}"

    def _grab_rect_qt(self, rect: QRect) -> QPixmap | None:
        screens = QGuiApplication.screens()
        if not screens:
            return None

        combined = QPixmap(rect.width(), rect.height())
        if combined.isNull():
            return None
        combined.fill()

        from PyQt6.QtGui import QPainter

        painter = QPainter(combined)
        if not painter.isActive():
            return None

        for screen in screens:
            screen_rect = screen.geometry()
            overlap = rect.intersected(screen_rect)
            if overlap.isEmpty():
                continue

            local_x = overlap.x() - screen_rect.x()
            local_y = overlap.y() - screen_rect.y()
            shot = screen.grabWindow(0, local_x, local_y, overlap.width(), overlap.height())
            if shot.isNull():
                continue

            dest_x = overlap.x() - rect.x()
            dest_y = overlap.y() - rect.y()
            painter.drawPixmap(dest_x, dest_y, shot)

        painter.end()
        return combined

    @staticmethod
    def _pil_to_qpixmap(image: Image.Image) -> QPixmap:
        rgba = image.convert("RGBA")
        data = rgba.tobytes("raw", "RGBA")
        qimage = QImage(
            data,
            rgba.width,
            rgba.height,
            rgba.width * 4,
            QImage.Format.Format_RGBA8888,
        )
        return QPixmap.fromImage(qimage.copy())

    def _post_capture(self, pixmap: QPixmap) -> None:
        self._last_pixmap = pixmap
        self.copy_to_clipboard(pixmap)
        try:
            self._last_auto_path = self.save_auto(pixmap)
        except OSError as exc:
            self.capture_failed.emit(str(exc))
            return
        self.capture_completed.emit(pixmap, self._last_auto_path)

    @staticmethod
    def _virtual_desktop_bounds() -> QRect:
        screens = QGuiApplication.screens()
        if not screens:
            return QRect()

        left = min(screen.geometry().left() for screen in screens)
        top = min(screen.geometry().top() for screen in screens)
        right = max(screen.geometry().right() for screen in screens)
        bottom = max(screen.geometry().bottom() for screen in screens)
        return QRect(left, top, right - left + 1, bottom - top + 1)
