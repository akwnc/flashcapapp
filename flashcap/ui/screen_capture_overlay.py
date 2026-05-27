"""Full-screen region selection overlay — multi-monitor support."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject, QPoint, Qt, QRect, pyqtSignal
from PyQt6.QtGui import QColor, QCursor, QFont, QGuiApplication, QPainter, QPen, QPixmap, QScreen
from PyQt6.QtWidgets import QApplication, QWidget


class _SelectionState:
    def __init__(self) -> None:
        self.origin: QPoint | None = None
        self.current: QPoint | None = None
        self.dragging = False
        self.panels: list["_MonitorOverlay"] = []
        self.backgrounds: dict[int, QPixmap] = {}

    def reset(self) -> None:
        self.origin = None
        self.current = None
        self.dragging = False
        self.backgrounds.clear()

    def global_selection(self) -> QRect:
        if self.origin is None or self.current is None:
            return QRect()
        return QRect(self.origin, self.current).normalized()

    def begin(self, global_point: QPoint) -> None:
        self.dragging = True
        self.origin = global_point
        self.current = global_point
        self.repaint_all()

    def update_current(self, global_point: QPoint) -> None:
        if not self.dragging:
            return
        self.current = global_point
        self.repaint_all()

    def repaint_all(self) -> None:
        for panel in self.panels:
            panel.update()


class _OverlayEventFilter(QObject):
    """Global mouse/keyboard handler — works across all monitors."""

    def __init__(self, state: _SelectionState, controller: "ScreenCaptureOverlay") -> None:
        super().__init__()
        self._state = state
        self._controller = controller
        self._active = False

    def set_active(self, active: bool) -> None:
        self._active = active

    def eventFilter(self, watched, event) -> bool:
        if not self._active:
            return False

        event_type = event.type()

        if event_type == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self._controller.cancel_selection()
            return True

        if event_type == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self._state.begin(QCursor.pos())
            return False

        if self._state.dragging:
            if event_type == QEvent.Type.MouseMove:
                self._state.update_current(QCursor.pos())
                return False
            if event_type == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                self._state.update_current(QCursor.pos())
                self._finish_drag()
                return True

        return False

    def _finish_drag(self) -> None:
        self._state.dragging = False
        global_rect = self._state.global_selection()
        if global_rect.width() >= 5 and global_rect.height() >= 5:
            self._controller.finish_selection(global_rect)
        else:
            self._controller.cancel_selection()


def _grab_screen_backgrounds() -> dict[int, QPixmap]:
    backgrounds: dict[int, QPixmap] = {}
    for screen in QGuiApplication.screens():
        shot = screen.grabWindow(0)
        if not shot.isNull():
            backgrounds[id(screen)] = shot
    return backgrounds


def _compose_selection_pixmap(state: _SelectionState, global_rect: QRect) -> QPixmap | None:
    """Build the final image by cropping each monitor's frozen screenshot."""
    if global_rect.isEmpty():
        return None

    result = QPixmap(global_rect.width(), global_rect.height())
    if result.isNull():
        return None
    result.fill(Qt.GlobalColor.black)

    painter = QPainter(result)
    if not painter.isActive():
        return None

    painted = False
    for screen in QGuiApplication.screens():
        background = state.backgrounds.get(id(screen))
        if background is None or background.isNull():
            continue

        screen_geom = screen.geometry()
        overlap = global_rect.intersected(screen_geom)
        if overlap.isEmpty():
            continue

        src_x = overlap.x() - screen_geom.x()
        src_y = overlap.y() - screen_geom.y()
        dest_x = overlap.x() - global_rect.x()
        dest_y = overlap.y() - global_rect.y()
        w, h = overlap.width(), overlap.height()

        painter.drawPixmap(dest_x, dest_y, w, h, background, src_x, src_y, w, h)
        painted = True

    painter.end()
    return result if painted else None


class _MonitorOverlay(QWidget):
    """Display-only overlay panel per monitor (input handled globally)."""

    def __init__(
        self,
        screen: QScreen,
        state: _SelectionState,
    ) -> None:
        super().__init__(None)
        self._screen = screen
        self._screen_geometry = screen.geometry()
        self._state = state
        self._background = state.backgrounds.get(id(screen))

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)

        geo = self._screen_geometry
        self.setGeometry(geo)

        state.panels.append(self)

    def show_on_screen(self) -> None:
        """Show panel on the correct monitor (including negative coordinates)."""
        geo = self._screen_geometry
        self.setGeometry(geo)
        # PyQt6: winId() forces native window creation (createWinId was removed).
        _ = int(self.winId())
        handle = self.windowHandle()
        if handle is not None:
            handle.setScreen(self._screen)
            handle.setGeometry(geo)
        self.move(geo.topLeft())
        self.resize(geo.size())
        self.show()
        self.raise_()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        full = self.rect()
        selection = self._local_selection()

        if self._background is not None and not self._background.isNull():
            painter.drawPixmap(0, 0, self._background)
        else:
            painter.fillRect(full, QColor(40, 44, 52))

        light_dim = QColor(0, 0, 0, 70)
        strong_dim = QColor(0, 0, 0, 120)

        if self._state.dragging and not selection.isNull():
            self._fill_overlay_except(painter, full, selection, strong_dim)
            painter.setPen(QPen(QColor("#38bdf8"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(selection.adjusted(0, 0, -1, -1))

            global_selection = self._state.global_selection()
            label = f"{global_selection.width()} × {global_selection.height()}"
            painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            label_bg = selection.adjusted(6, 6, -6, -6)
            painter.fillRect(
                label_bg.x(), label_bg.y(), min(label_bg.width(), 130), 22,
                QColor(15, 23, 42, 200),
            )
            painter.setPen(QColor("#f8fafc"))
            painter.drawText(label_bg, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
        else:
            painter.fillRect(full, light_dim)
            self._draw_hint(painter, full)

    def _draw_hint(self, painter: QPainter, full: QRect) -> None:
        hint = "Fareyle sürükleyerek alan seçin   •   ESC = iptal"
        painter.setFont(QFont("Segoe UI", 13, QFont.Weight.DemiBold))
        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(hint) + 32
        box = QRect(
            full.center().x() - text_width // 2,
            full.top() + 48,
            text_width,
            36,
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(15, 23, 42, 210))
        painter.drawRoundedRect(box, 8, 8)
        painter.setPen(QColor("#f8fafc"))
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, hint)

    def _local_selection(self) -> QRect:
        global_rect = self._state.global_selection()
        if global_rect.isNull():
            return QRect()
        local = global_rect.translated(-self._screen_geometry.x(), -self._screen_geometry.y())
        return local.intersected(self.rect())

    @staticmethod
    def _fill_overlay_except(painter: QPainter, full: QRect, selection: QRect, color: QColor) -> None:
        rects = [
            QRect(full.left(), full.top(), full.width(), max(0, selection.top() - full.top())),
            QRect(full.left(), selection.bottom() + 1, full.width(), max(0, full.bottom() - selection.bottom())),
            QRect(full.left(), selection.top(), max(0, selection.left() - full.left()), selection.height()),
            QRect(selection.right() + 1, selection.top(), max(0, full.right() - selection.right()), selection.height()),
        ]
        for rect in rects:
            if rect.width() > 0 and rect.height() > 0:
                painter.fillRect(rect, color)


class ScreenCaptureOverlay(QWidget):
    region_selected = pyqtSignal(object, object)  # QRect, QPixmap
    selection_cancelled = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._state = _SelectionState()
        self._panels: list[_MonitorOverlay] = []
        self._event_filter: _OverlayEventFilter | None = None
        self._active = False
        self._finished = False

    def force_stop(self) -> None:
        self._finished = True
        self._close_panels()

    def start(self) -> None:
        if self._active:
            self._close_panels()

        self._active = True
        self._finished = False
        self._state.reset()
        self._state.panels.clear()
        self._panels.clear()

        QApplication.processEvents()
        self._state.backgrounds = _grab_screen_backgrounds()

        app = QApplication.instance()
        if app is not None:
            QApplication.setOverrideCursor(Qt.CursorShape.CrossCursor)
            self._event_filter = _OverlayEventFilter(self._state, self)
            self._event_filter.set_active(True)
            app.installEventFilter(self._event_filter)

        for screen in QGuiApplication.screens():
            panel = _MonitorOverlay(screen, self._state)
            panel.show_on_screen()
            self._panels.append(panel)

        if self._panels:
            under_cursor = QGuiApplication.screenAt(QCursor.pos())
            target = self._panels[0]
            if under_cursor is not None:
                for panel in self._panels:
                    if panel._screen is under_cursor:
                        target = panel
                        break
            target.activateWindow()
            target.setFocus()

    def finish_selection(self, global_rect: QRect) -> None:
        if self._finished:
            return
        self._finished = True
        pixmap = _compose_selection_pixmap(self._state, global_rect)
        self._close_panels()
        self.region_selected.emit(global_rect, pixmap)

    def cancel_selection(self) -> None:
        if self._finished:
            return
        self._finished = True
        self._close_panels()
        self.selection_cancelled.emit()

    def _close_panels(self) -> None:
        app = QApplication.instance()
        if app is not None:
            QApplication.restoreOverrideCursor()
            if self._event_filter is not None:
                self._event_filter.set_active(False)
                app.removeEventFilter(self._event_filter)
                self._event_filter = None

        for panel in self._panels:
            panel.close()

        self._panels.clear()
        self._state.panels.clear()
        self._state.reset()
        self._active = False
