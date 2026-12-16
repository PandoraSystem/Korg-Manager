"""Hauptfenster im Layout des Korg-Home-Displays."""
from __future__ import annotations

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QMainWindow, QPlainTextEdit,
                             QPushButton, QTabWidget, QVBoxLayout, QWidget)

from core.manager import KorgManager
from devices.profiles import PA_TABS, PROFILES

from .pages import PAGE_FACTORIES

EXTRA_TABS = ("Sound", "SysEx")


class _Bridge(QObject):
    """Bringt MIDI-Eingang (anderer Thread) sicher in den GUI-Thread."""

    message = pyqtSignal(bytes)


class MainWindow(QMainWindow):
    def __init__(self, manager: KorgManager) -> None:
        super().__init__()
        self.manager = manager
        self.setWindowTitle("Pandora® Korg Manager")
        self.resize(1100, 720)
        self._bridge = _Bridge()
        self._bridge.message.connect(self._on_midi)
        manager.listeners.append(self._bridge.message.emit)

        central = QWidget()
        root = QVBoxLayout(central)
        top = QHBoxLayout()
        title = QLabel("HOME")
        title.setObjectName("title")
        self.status = QLabel("Nicht verbunden")
        self.status.setObjectName("value")
        scan = QPushButton("Keyboard suchen")
        scan.clicked.connect(self.autodetect)
        self.port_box = QComboBox()
        self.port_box.setMinimumWidth(220)
        self.model_box = QComboBox()
        self.model_box.addItem("Modell: automatisch", None)
        for profile in PROFILES:
            self.model_box.addItem(profile.name, profile)
        manual = QPushButton("Verbinden")
        manual.clicked.connect(self.connect_selected)
        top.addWidget(title)
        top.addStretch(1)
        top.addWidget(self.status)
        top.addWidget(scan)
        root.addLayout(top)
        manual_row = QHBoxLayout()
        manual_row.addWidget(QLabel("Port:"))
        manual_row.addWidget(self.port_box)
        manual_row.addWidget(self.model_box)
        manual_row.addWidget(manual)
        manual_row.addStretch(1)
        root.addLayout(manual_row)

        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.South)
        root.addWidget(self.tabs, 1)
        self.log = QPlainTextEdit(readOnly=True)
        self.log.setMaximumHeight(110)
        root.addWidget(self.log)
        self.setCentralWidget(central)
        self._build_tabs(PA_TABS)
        QTimer.singleShot(300, self.autodetect)

    def _build_tabs(self, names) -> None:
        self.tabs.clear()
        for name in (*names, *EXTRA_TABS):
            self.tabs.addTab(PAGE_FACTORIES[name](self.manager, self.write_log), name)

    def write_log(self, text: str) -> None:
        self.log.appendPlainText(text)

    def _on_midi(self, data: bytes) -> None:
        self.write_log("IN  " + data.hex(" "))
        if self.manager.profile is not None:
            self.status.setText(self.manager.profile.name)

    def refresh_ports(self) -> list[str]:
        try:
            ports = self.manager.list_ports()
        except Exception as exc:
            self.write_log(f"Portliste nicht lesbar: {exc}")
            return []
        self.port_box.clear()
        self.port_box.addItems(ports)
        self.write_log("MIDI-Ausgänge: " + (", ".join(ports) if ports else "(keine)"))
        return ports

    def connect_selected(self) -> None:
        port = self.port_box.currentText()
        if not port:
            self.write_log("Kein Port gewählt.")
            return
        try:
            detection = self.manager.connect_manual(port, self.model_box.currentData())
        except Exception as exc:
            self.write_log(f"Verbindungsfehler: {exc}")
            self.status.setText("Fehler")
            return
        self._show_connected(detection)

    def _show_connected(self, detection) -> None:
        name = detection.profile.name if detection.profile else "Korg (Modell unbekannt)"
        self.status.setText(name)
        self.write_log(f"Verbunden: {detection.port} -> {name}")
        if detection.profile:
            self._build_tabs(detection.profile.tabs)

    def autodetect(self) -> None:
        self.refresh_ports()
        try:
            detection = self.manager.auto_connect()
        except Exception as exc:
            self.write_log(f"Verbindungsfehler: {exc}")
            self.status.setText("Fehler")
            return
        if detection is None:
            self.status.setText("Kein Korg gefunden")
            self.write_log("Kein Korg-Port am Namen erkannt. Port und Modell oben "
                           "manuell wählen, USB-Kabel/Treiber prüfen.")
            return
        self._show_connected(detection)

    def closeEvent(self, event) -> None:
        self.manager.disconnect()
        super().closeEvent(event)
