"""Seiten passend zu den Tabs des Korg-Displays. UI ohne Geschäftslogik."""
from __future__ import annotations

from PyQt6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout, QLabel,
                             QPlainTextEdit, QPushButton, QSpinBox, QVBoxLayout,
                             QWidget)

from core import midi_messages as mm
from core.manager import KorgManager

from .widgets import Fader, Section

NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


class BasePage(QWidget):
    def __init__(self, manager: KorgManager, report) -> None:
        super().__init__()
        self.manager = manager
        self.report = report  # Callable[[str], None] für Fehler/Log

    def safe(self, func, *args) -> None:
        try:
            func(*args)
        except Exception as exc:  # GUI darf nie abstürzen
            self.report(f"Fehler: {exc}")


class ChannelPicker(QSpinBox):
    def __init__(self) -> None:
        super().__init__()
        self.setRange(1, 16)
        self.setPrefix("Kanal ")

    def channel(self) -> int:
        return self.value() - 1


class MainPage(BasePage):
    """Player 1/2, Pads, Transport (Standard-MIDI-Realtime)."""

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        root = QVBoxLayout(self)
        players = QHBoxLayout()
        for number in (1, 2):
            box = Section(f"Player {number}", "panelOrange" if number == 1 else "panelGrey")
            box.body.addWidget(QLabel("Style: über Program Change wählbar"))
            row = QHBoxLayout()
            for var in range(1, 5):
                button = QPushButton(f"Var{var}")
                row.addWidget(button)
            box.body.addLayout(row)
            players.addWidget(box)
        root.addLayout(players)
        transport = Section("Transport", "panelGreen")
        row = QHBoxLayout()
        for text, msg in (("Start", mm.REALTIME_START), ("Stop", mm.REALTIME_STOP),
                          ("Continue", mm.REALTIME_CONTINUE)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, m=msg: self.safe(self.manager.send, m))
            row.addWidget(button)
        transport.body.addLayout(row)
        root.addWidget(transport)
        root.addStretch(1)


class KeysPage(BasePage):
    """Sound wählen: Bank (MSB/LSB) + Program pro Kanal."""

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        layout = QGridLayout(self)
        self.channel = ChannelPicker()
        self.msb, self.lsb, self.prog = QSpinBox(), QSpinBox(), QSpinBox()
        for spin, name, hi in ((self.msb, "Bank MSB ", 127), (self.lsb, "Bank LSB ", 127),
                               (self.prog, "Program ", 127)):
            spin.setRange(0, hi)
            spin.setPrefix(name)
        send = QPushButton("Sound senden")
        send.clicked.connect(self._send)
        for col, widget in enumerate((self.channel, self.msb, self.lsb, self.prog, send)):
            layout.addWidget(widget, 0, col)
        layout.setRowStretch(1, 1)

    def _send(self) -> None:
        self.safe(self.manager.send_program, self.channel.channel(), self.msb.value(),
                  self.lsb.value(), self.prog.value())


class ControlPage(BasePage):
    """Kanal-Mixer: Volume (CC7), Pan (CC10), Reverb (CC91), Chorus (CC93)."""

    CONTROLS = (("Volume", 7, 100), ("Pan", 10, 64), ("Reverb", 91, 40), ("Chorus", 93, 0))

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        self.channel = ChannelPicker()
        top.addWidget(self.channel)
        top.addStretch(1)
        root.addLayout(top)
        row = QHBoxLayout()
        for label, controller, default in self.CONTROLS:
            fader = Fader(label, default)
            fader.changed.connect(lambda v, c=controller: self.safe(
                self.manager.send_cc, self.channel.channel(), c, v))
            row.addWidget(fader)
        root.addLayout(row)


class ScaleTuningPage(BasePage):
    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Master-Stimmung (Universal SysEx), -100 bis +100 Cent"))
        self.spin = QSpinBox()
        self.spin.setRange(-100, 99)
        self.spin.setSuffix(" Cent")
        button = QPushButton("Stimmung senden")
        button.clicked.connect(lambda: self.safe(
            lambda: self.manager.send(mm.master_tuning(float(self.spin.value())))))
        layout.addWidget(self.spin)
        layout.addWidget(button)
        layout.addStretch(1)


class MicGuitarPage(BasePage):
    """Platzhalter-frei: nutzt Kanal-Volume/Reverb für den gewählten Mic/Gtr-Kanal."""

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        root = QVBoxLayout(self)
        self.channel = ChannelPicker()
        root.addWidget(self.channel)
        row = QHBoxLayout()
        for label, controller in (("Level", 7), ("Reverb", 91), ("Chorus", 93)):
            fader = Fader(label, 64)
            fader.changed.connect(lambda v, c=controller: self.safe(
                self.manager.send_cc, self.channel.channel(), c, v))
            row.addWidget(fader)
        root.addLayout(row)


class ChordsPage(BasePage):
    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        layout = QHBoxLayout(self)
        self.channel = ChannelPicker()
        self.root = QComboBox()
        self.root.addItems(NOTE_NAMES)
        self.quality = QComboBox()
        self.quality.addItems(("maj", "min", "7", "maj7", "min7", "dim", "sus4"))
        play = QPushButton("Akkord spielen")
        play.clicked.connect(self._play)
        for widget in (self.channel, self.root, self.quality, play):
            layout.addWidget(widget)

    def _play(self) -> None:
        def run() -> None:
            ch = self.channel.channel()
            notes = mm.chord_notes(60 + self.root.currentIndex(), self.quality.currentText())
            for n in notes:
                self.manager.send(mm.note_on(ch, n))
            for n in notes:
                self.manager.send(mm.note_off(ch, n))
        self.safe(run)


class JukeboxPage(BasePage):
    """Jukebox-Steuerung über Standard-Transport; Songliste folgt mit Gerätezugriff."""

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Transport (MIDI Realtime)"))
        for text, msg in (("Start", mm.REALTIME_START), ("Stop", mm.REALTIME_STOP)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, m=msg: self.safe(self.manager.send, m))
            layout.addWidget(button)
        layout.addStretch(1)


class MatrixPage(BasePage):
    """4x4-Padmatrix, sendet Noten (36..51)."""

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        root = QVBoxLayout(self)
        self.channel = ChannelPicker()
        root.addWidget(self.channel)
        grid = QGridLayout()
        for index in range(16):
            button = QPushButton(str(index + 1))
            button.setMinimumHeight(60)
            note = 36 + index
            button.pressed.connect(lambda n=note: self.safe(
                self.manager.send, mm.note_on(self.channel.channel(), n)))
            button.released.connect(lambda n=note: self.safe(
                self.manager.send, mm.note_off(self.channel.channel(), n)))
            grid.addWidget(button, index // 4, index % 4)
        root.addLayout(grid)


class SoundPage(BasePage):
    """Synth-Editor im Odyssey-Stil: Sektionen mit Fadern (GM2 Sound Controller)."""

    SECTIONS = (
        ("VCF", (("Cutoff", 74, 100), ("Resonance", 71, 20))),
        ("ENVELOPE", (("Attack", 73, 0), ("Decay", 75, 64), ("Release", 72, 40))),
        ("LFO / VIBRATO", (("Rate", 76, 64), ("Depth", 77, 0), ("Delay", 78, 0))),
        ("EFFEKTE", (("Reverb", 91, 40), ("Chorus", 93, 0))),
    )

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        self.channel = ChannelPicker()
        top.addWidget(self.channel)
        top.addStretch(1)
        root.addLayout(top)
        row = QHBoxLayout()
        for title, controls in self.SECTIONS:
            section = Section(title)
            inner = QHBoxLayout()
            for label, controller, default in controls:
                fader = Fader(label, default)
                fader.changed.connect(lambda v, c=controller: self.safe(
                    self.manager.send_cc, self.channel.channel(), c, v))
                inner.addWidget(fader)
            section.body.addLayout(inner)
            row.addWidget(section)
        root.addLayout(row)


class SysExPage(BasePage):
    """Rohzugriff: beliebige SysEx-Nachrichten senden, Eingang mitlesen."""

    def __init__(self, manager, report) -> None:
        super().__init__(manager, report)
        layout = QVBoxLayout(self)
        self.input = QPlainTextEdit(placeholderText="F0 42 ... F7")
        self.input.setMaximumHeight(80)
        send = QPushButton("SysEx senden")
        send.clicked.connect(lambda: self.safe(self.manager.send_sysex_hex,
                                               self.input.toPlainText()))
        layout.addWidget(self.input)
        layout.addWidget(send)
        layout.addStretch(1)


PAGE_FACTORIES = {
    "Main": MainPage, "Keys": KeysPage, "Control": ControlPage,
    "Scale/Tuning": ScaleTuningPage, "Mic & Guitar": MicGuitarPage,
    "Chords": ChordsPage, "Jukebox": JukeboxPage, "Matrix": MatrixPage,
    "Sound": SoundPage, "SysEx": SysExPage,
}
