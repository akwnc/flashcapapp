"""FLASHCAP — Minimalist Windows screenshot tool."""

import sys

from PyQt6.QtCore import QSharedMemory
from PyQt6.QtWidgets import QApplication, QMessageBox

from flashcap.app.main_application import MainApplication
from flashcap.core.paths import is_frozen


def _ensure_single_instance(app: QApplication) -> bool:
    shared = QSharedMemory("FlashCapSingleInstance_v1")
    if shared.attach():
        if "--tray-only" not in sys.argv:
            QMessageBox.warning(
                None,
                "FlashCap",
                "FlashCap zaten çalışıyor.\n\n"
                + (
                    "Görev Yöneticisi'nden FlashCap sürecini kapatın, sonra tekrar deneyin."
                    if is_frozen()
                    else "Görev Yöneticisi'nden tüm 'python' süreçlerini kapatın, "
                    "sonra tekrar deneyin."
                )
            )
        return False
    shared.create(1)
    app._flashcap_lock = shared
    return True


def main() -> None:
    tray_only = "--tray-only" in sys.argv

    app = QApplication(sys.argv)
    app.setApplicationName("FlashCap")
    app.setOrganizationName("FlashCap")
    app.setQuitOnLastWindowClosed(False)
    app.setStyle("Fusion")

    if not _ensure_single_instance(app):
        sys.exit(0 if tray_only else 1)

    app._flashcap_controller = MainApplication(app, tray_only=tray_only)

    if not tray_only:
        print(
            "FlashCap arka planda. Panel: Ctrl+Shift+S | Bölge seç: Ctrl+Shift+R | Tam ekran: Ctrl+Alt+S."
        )

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
