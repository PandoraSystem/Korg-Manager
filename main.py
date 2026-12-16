"""Einstieg: Pandora® Korg Manager (Windows 11, USB-MIDI)."""
from __future__ import annotations

import faulthandler
import logging
import sys
import traceback
from pathlib import Path

LOG_FILE = Path(__file__).resolve().parent / "korg_manager.log"


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"),
                  logging.StreamHandler(sys.stderr)],
    )
    faulthandler.enable(open(LOG_FILE, "a", encoding="utf-8"))


def _show_error(text: str) -> None:
    """Zeigt den Fehler sichtbar an: Log, Konsole und (wenn möglich) Dialog."""
    logging.getLogger("korg_manager").error(text)
    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox
        if QApplication.instance() is None:
            QApplication(sys.argv)
        box = QMessageBox(QMessageBox.Icon.Critical, "Pandora® Korg Manager",
                          "Es ist ein Fehler aufgetreten (siehe korg_manager.log).")
        box.setDetailedText(text)
        box.exec()
    except Exception:
        print(text, file=sys.stderr)
        input("Enter drücken zum Beenden ...")


def _excepthook(exc_type, exc, tb) -> None:
    _show_error("".join(traceback.format_exception(exc_type, exc, tb)))


def main() -> int:
    _setup_logging()
    sys.excepthook = _excepthook
    try:
        from PyQt6.QtWidgets import QApplication

        from core.backend import create_backend
        from core.manager import KorgManager
        from ui.main_window import MainWindow
        from ui.theme import QSS

        app = QApplication(sys.argv)
        app.setStyleSheet(QSS)
        try:
            backend = create_backend()
        except RuntimeError as exc:
            _show_error(str(exc))
            return 1
        window = MainWindow(KorgManager(backend))
        window.show()
        return app.exec()
    except Exception:
        _show_error(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
