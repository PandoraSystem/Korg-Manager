"""Wiederverwendbare Widgets: MIDI-Fader (Synth-Stil) und Sektions-Rahmen."""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QLabel, QSlider, QVBoxLayout, QWidget


class Fader(QWidget):
    """Vertikaler Regler 0..127 mit Beschriftung und Wertanzeige."""

    changed = pyqtSignal(int)

    def __init__(self, label: str, value: int = 64, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self._value_label = QLabel(str(value), alignment=Qt.AlignmentFlag.AlignCenter)
        self._slider = QSlider(Qt.Orientation.Vertical)
        self._slider.setRange(0, 127)
        self._slider.setValue(value)
        self._slider.setMinimumHeight(110)
        caption = QLabel(label, alignment=Qt.AlignmentFlag.AlignCenter)
        caption.setWordWrap(True)
        layout.addWidget(self._value_label)
        layout.addWidget(self._slider, 1, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(caption)
        self._slider.valueChanged.connect(self._on_change)

    def _on_change(self, value: int) -> None:
        self._value_label.setText(str(value))
        self.changed.emit(value)

    def value(self) -> int:
        return self._slider.value()


class Section(QFrame):
    """Orange umrandeter Bereich mit Titel, wie die Odyssey-Sektionen."""

    def __init__(self, title: str, object_name: str = "panelOrange", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName(object_name)
        self.body = QVBoxLayout(self)
        heading = QLabel(title)
        heading.setObjectName("title")
        self.body.addWidget(heading)
