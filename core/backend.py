"""MIDI-Backends: python-rtmidi (echt) und Mock (Tests/Demo)."""
from __future__ import annotations

from typing import Callable, Protocol


class MidiBackend(Protocol):
    def list_outputs(self) -> list[str]: ...
    def list_inputs(self) -> list[str]: ...
    def open(self, output: str, input_: str | None) -> None: ...
    def send(self, data: bytes) -> None: ...
    def set_callback(self, callback: Callable[[bytes], None]) -> None: ...
    def close(self) -> None: ...


class MockBackend:
    """Simuliert ein Keyboard; antwortet auf Identity Requests."""

    def __init__(self, port_name: str = "KORG Pa5X", reply: bytes | None = None):
        self.port_name = port_name
        self.sent: list[bytes] = []
        self._callback: Callable[[bytes], None] | None = None
        self._reply = reply
        self.is_open = False

    def list_outputs(self) -> list[str]:
        return [self.port_name]

    def list_inputs(self) -> list[str]:
        return [self.port_name]

    def open(self, output: str, input_: str | None) -> None:
        self.is_open = True

    def send(self, data: bytes) -> None:
        if not self.is_open:
            raise RuntimeError("Port nicht geöffnet")
        self.sent.append(data)
        if data[:5] == bytes([0xF0, 0x7E, 0x7F, 0x06, 0x01]) and self._reply and self._callback:
            self._callback(self._reply)

    def set_callback(self, callback: Callable[[bytes], None]) -> None:
        self._callback = callback

    def close(self) -> None:
        self.is_open = False


class RtMidiBackend:
    """Echtes Backend (Windows 11: Korg USB-MIDI-Treiber oder Windows-Class-Driver)."""

    def __init__(self) -> None:
        try:
            import rtmidi  # type: ignore
        except ImportError as exc:
            raise RuntimeError("python-rtmidi fehlt: pip install python-rtmidi") from exc
        self._rtmidi = rtmidi
        self._out = rtmidi.MidiOut()
        self._in = rtmidi.MidiIn()
        self._in.ignore_types(sysex=False)

    def list_outputs(self) -> list[str]:
        return list(self._out.get_ports())

    def list_inputs(self) -> list[str]:
        return list(self._in.get_ports())

    def open(self, output: str, input_: str | None) -> None:
        self._open_port(self._out, output, self.list_outputs())
        if input_:
            self._open_port(self._in, input_, self.list_inputs())

    @staticmethod
    def _open_port(port, name: str, names: list[str]) -> None:
        if port.is_port_open():
            port.close_port()
        if name not in names:
            raise RuntimeError(f"MIDI-Port nicht gefunden: {name}")
        port.open_port(names.index(name))

    def send(self, data: bytes) -> None:
        self._out.send_message(list(data))

    def set_callback(self, callback: Callable[[bytes], None]) -> None:
        self._in.set_callback(lambda event, _data=None: callback(bytes(event[0])))

    def close(self) -> None:
        for port in (self._out, self._in):
            if port.is_port_open():
                port.close_port()


def create_backend() -> MidiBackend:
    """Windows: winmm.dll (ohne Compiler). Sonst: python-rtmidi."""
    import sys
    if sys.platform == "win32":
        from .winmm_backend import WinMmBackend
        return WinMmBackend()
    return RtMidiBackend()
