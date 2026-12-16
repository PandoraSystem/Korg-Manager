"""Reine MIDI-Nachrichten als Bytes (ohne Qt, ohne externe Bibliotheken)."""
from __future__ import annotations

KORG_ID = 0x42
SYSEX_START = 0xF0
SYSEX_END = 0xF7


def _check(value: int, low: int, high: int, name: str) -> int:
    if not low <= value <= high:
        raise ValueError(f"{name} muss zwischen {low} und {high} liegen, ist {value}")
    return value


def control_change(channel: int, controller: int, value: int) -> bytes:
    _check(channel, 0, 15, "channel")
    return bytes([0xB0 | channel, _check(controller, 0, 127, "controller"),
                  _check(value, 0, 127, "value")])


def program_change(channel: int, program: int) -> bytes:
    _check(channel, 0, 15, "channel")
    return bytes([0xC0 | channel, _check(program, 0, 127, "program")])


def bank_select(channel: int, msb: int, lsb: int) -> list[bytes]:
    return [control_change(channel, 0, msb), control_change(channel, 32, lsb)]


def note_on(channel: int, note: int, velocity: int = 100) -> bytes:
    _check(channel, 0, 15, "channel")
    return bytes([0x90 | channel, _check(note, 0, 127, "note"),
                  _check(velocity, 0, 127, "velocity")])


def note_off(channel: int, note: int) -> bytes:
    _check(channel, 0, 15, "channel")
    return bytes([0x80 | channel, _check(note, 0, 127, "note"), 0])


def identity_request(device_id: int = 0x7F) -> bytes:
    """Universal Device Inquiry (F0 7E id 06 01 F7)."""
    return bytes([SYSEX_START, 0x7E, _check(device_id, 0, 127, "device_id"),
                  0x06, 0x01, SYSEX_END])


def parse_sysex_hex(text: str) -> bytes:
    """Wandelt '"F0 42 ... F7"' in Bytes um und prüft die SysEx-Rahmung."""
    cleaned = text.replace(",", " ").split()
    try:
        data = bytes(int(token, 16) for token in cleaned)
    except ValueError as exc:
        raise ValueError(f"Ungültiges Hex-Byte: {exc}") from exc
    if len(data) < 3 or data[0] != SYSEX_START or data[-1] != SYSEX_END:
        raise ValueError("SysEx muss mit F0 beginnen und mit F7 enden")
    if any(b > 0x7F for b in data[1:-1]):
        raise ValueError("SysEx-Datenbytes müssen <= 7F sein")
    return data


# --- Standard-MIDI-Realtime und Universal-SysEx ------------------------
REALTIME_START = bytes([0xFA])
REALTIME_CONTINUE = bytes([0xFB])
REALTIME_STOP = bytes([0xFC])


def master_tuning(cents: float) -> bytes:
    """Universal Master Fine Tuning (-100..+100 Cent)."""
    if not -100.0 <= cents < 100.0:
        raise ValueError("cents muss zwischen -100 und +100 liegen")
    value = int(round((cents + 100.0) / 200.0 * 16384))
    value = min(value, 16383)
    return bytes([0xF0, 0x7F, 0x7F, 0x04, 0x03, value & 0x7F, (value >> 7) & 0x7F, 0xF7])


def chord_notes(root: int, quality: str) -> list[int]:
    intervals = {"maj": (0, 4, 7), "min": (0, 3, 7), "7": (0, 4, 7, 10),
                 "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10), "dim": (0, 3, 6),
                 "sus4": (0, 5, 7)}
    if quality not in intervals:
        raise ValueError(f"Unbekannte Akkordart: {quality}")
    notes = [root + i for i in intervals[quality]]
    if any(n > 127 or n < 0 for n in notes):
        raise ValueError("Akkord außerhalb des MIDI-Bereichs")
    return notes
