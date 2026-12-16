"""Windows-MIDI-Backend über winmm.dll (ctypes, ohne Compiler/Fremdpaket)."""
from __future__ import annotations

import ctypes
import logging
import queue
import threading
import time
from ctypes import (POINTER, Structure, c_char, c_size_t, c_uint, c_uint16,
                    c_uint32, c_void_p, c_wchar)
from typing import Callable

log = logging.getLogger("korg_manager.winmm")

CALLBACK_FUNCTION = 0x00030000
MIM_DATA = 0x3C3
MIM_LONGDATA = 0x3C4
MHDR_DONE = 0x01
MMSYSERR_NOERROR = 0
BUFFER_SIZE = 4096
N_BUFFERS = 4


class MIDIOUTCAPSW(Structure):
    _fields_ = [("wMid", c_uint16), ("wPid", c_uint16), ("vDriverVersion", c_uint32),
                ("szPname", c_wchar * 32), ("wTechnology", c_uint16),
                ("wVoices", c_uint16), ("wNotes", c_uint16),
                ("wChannelMask", c_uint16), ("dwSupport", c_uint32)]


class MIDIINCAPSW(Structure):
    _fields_ = [("wMid", c_uint16), ("wPid", c_uint16), ("vDriverVersion", c_uint32),
                ("szPname", c_wchar * 32), ("dwSupport", c_uint32)]


class MIDIHDR(Structure):
    pass


MIDIHDR._fields_ = [
    ("lpData", c_void_p), ("dwBufferLength", c_uint32), ("dwBytesRecorded", c_uint32),
    ("dwUser", c_size_t), ("dwFlags", c_uint32), ("lpNext", POINTER(MIDIHDR)),
    ("reserved", c_size_t), ("dwOffset", c_uint32), ("dwReserved", c_size_t * 8),
]

# WINFUNCTYPE existiert nur unter Windows; Fallback erlaubt Import in Tests.
_FUNCTYPE = getattr(ctypes, "WINFUNCTYPE", ctypes.CFUNCTYPE)
MidiInProc = _FUNCTYPE(None, c_void_p, c_uint, c_size_t, c_size_t, c_size_t)


def _load_winmm():
    if not hasattr(ctypes, "windll"):
        raise RuntimeError("winmm.dll ist nur unter Windows verfügbar")
    return ctypes.windll.winmm


class WinMmBackend:
    def __init__(self, dll=None) -> None:
        self._dll = dll if dll is not None else _load_winmm()
        self._out_handle = c_void_p()
        self._in_handle = c_void_p()
        self._callback: Callable[[bytes], None] | None = None
        self._in_headers: list[MIDIHDR] = []
        self._in_buffers: list = []
        self._queue: queue.Queue = queue.Queue()
        self._worker: threading.Thread | None = None
        self._running = False
        self._proc = MidiInProc(self._on_in)  # Referenz halten (GC!)
        self._configure()

    def _configure(self) -> None:
        d = self._dll
        h = c_void_p
        for name, args in (
            ("midiOutGetDevCapsW", (c_size_t, POINTER(MIDIOUTCAPSW), c_uint)),
            ("midiInGetDevCapsW", (c_size_t, POINTER(MIDIINCAPSW), c_uint)),
            ("midiOutOpen", (POINTER(h), c_uint, c_size_t, c_size_t, c_uint32)),
            ("midiInOpen", (POINTER(h), c_uint, MidiInProc, c_size_t, c_uint32)),
            ("midiOutShortMsg", (h, c_uint32)),
            ("midiOutPrepareHeader", (h, POINTER(MIDIHDR), c_uint)),
            ("midiOutUnprepareHeader", (h, POINTER(MIDIHDR), c_uint)),
            ("midiOutLongMsg", (h, POINTER(MIDIHDR), c_uint)),
            ("midiOutClose", (h,)),
            ("midiInPrepareHeader", (h, POINTER(MIDIHDR), c_uint)),
            ("midiInUnprepareHeader", (h, POINTER(MIDIHDR), c_uint)),
            ("midiInAddBuffer", (h, POINTER(MIDIHDR), c_uint)),
            ("midiInStart", (h,)), ("midiInStop", (h,)), ("midiInReset", (h,)),
            ("midiInClose", (h,)),
        ):
            func = getattr(d, name)
            func.argtypes = args
            func.restype = c_uint

    # --- Geräteliste ---------------------------------------------------
    def list_outputs(self) -> list[str]:
        names = []
        for i in range(self._dll.midiOutGetNumDevs()):
            caps = MIDIOUTCAPSW()
            if self._dll.midiOutGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
                names.append(caps.szPname)
        return names

    def list_inputs(self) -> list[str]:
        names = []
        for i in range(self._dll.midiInGetNumDevs()):
            caps = MIDIINCAPSW()
            if self._dll.midiInGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
                names.append(caps.szPname)
        return names

    @staticmethod
    def _check(result: int, what: str) -> None:
        if result != MMSYSERR_NOERROR:
            hint = " (Port evtl. von anderer Software belegt, z.B. Korg-Editor)" if result == 4 else ""
            raise RuntimeError(f"{what} fehlgeschlagen (winmm-Code {result}){hint}")

    # --- Öffnen / Schließen --------------------------------------------
    def open(self, output: str, input_: str | None) -> None:
        self.close()
        outs = self.list_outputs()
        if output not in outs:
            raise RuntimeError(f"MIDI-Ausgang nicht gefunden: {output}")
        self._check(self._dll.midiOutOpen(ctypes.byref(self._out_handle),
                                          outs.index(output), 0, 0, 0), "midiOutOpen")
        if input_:
            ins = self.list_inputs()
            if input_ not in ins:
                log.warning("MIDI-Eingang nicht gefunden: %s", input_)
                return
            self._open_input(ins.index(input_))

    def _open_input(self, device: int) -> None:
        self._running = True
        self._worker = threading.Thread(target=self._pump, daemon=True)
        self._worker.start()
        self._check(self._dll.midiInOpen(ctypes.byref(self._in_handle), device,
                                         self._proc, 0, CALLBACK_FUNCTION), "midiInOpen")
        for _ in range(N_BUFFERS):
            buf = ctypes.create_string_buffer(BUFFER_SIZE)
            hdr = MIDIHDR()
            hdr.lpData = ctypes.cast(buf, c_void_p)
            hdr.dwBufferLength = BUFFER_SIZE
            self._in_buffers.append(buf)
            self._in_headers.append(hdr)
            size = ctypes.sizeof(hdr)
            self._check(self._dll.midiInPrepareHeader(self._in_handle, ctypes.byref(hdr), size),
                        "midiInPrepareHeader")
            self._check(self._dll.midiInAddBuffer(self._in_handle, ctypes.byref(hdr), size),
                        "midiInAddBuffer")
        self._check(self._dll.midiInStart(self._in_handle), "midiInStart")

    def close(self) -> None:
        if self._in_handle:
            self._dll.midiInStop(self._in_handle)
            self._dll.midiInReset(self._in_handle)
            for hdr in self._in_headers:
                self._dll.midiInUnprepareHeader(self._in_handle, ctypes.byref(hdr),
                                                ctypes.sizeof(hdr))
            self._dll.midiInClose(self._in_handle)
            self._in_handle = c_void_p()
        self._running = False
        self._queue.put(None)
        self._in_headers.clear()
        self._in_buffers.clear()
        if self._out_handle:
            self._dll.midiOutClose(self._out_handle)
            self._out_handle = c_void_p()

    # --- Senden --------------------------------------------------------
    def send(self, data: bytes) -> None:
        if not self._out_handle:
            raise RuntimeError("Ausgang nicht geöffnet")
        if not data:
            return
        if data[0] == 0xF0:
            self._send_long(data)
            return
        padded = bytes(data[:3]) + bytes(3 - len(data[:3]))
        message = padded[0] | (padded[1] << 8) | (padded[2] << 16)
        self._check(self._dll.midiOutShortMsg(self._out_handle, message), "midiOutShortMsg")

    def _send_long(self, data: bytes) -> None:
        buf = ctypes.create_string_buffer(data, len(data))
        hdr = MIDIHDR()
        hdr.lpData = ctypes.cast(buf, c_void_p)
        hdr.dwBufferLength = len(data)
        size = ctypes.sizeof(hdr)
        self._check(self._dll.midiOutPrepareHeader(self._out_handle, ctypes.byref(hdr), size),
                    "midiOutPrepareHeader")
        try:
            self._check(self._dll.midiOutLongMsg(self._out_handle, ctypes.byref(hdr), size),
                        "midiOutLongMsg")
            deadline = time.monotonic() + 2.0
            while not hdr.dwFlags & MHDR_DONE and time.monotonic() < deadline:
                time.sleep(0.001)
        finally:
            self._dll.midiOutUnprepareHeader(self._out_handle, ctypes.byref(hdr), size)

    # --- Eingang -------------------------------------------------------
    def set_callback(self, callback: Callable[[bytes], None]) -> None:
        self._callback = callback

    def _on_in(self, handle, msg, instance, param1, param2) -> None:
        """Läuft im Treiber-Thread: nur kopieren und in die Queue legen."""
        try:
            if msg == MIM_DATA:
                status = param1 & 0xFF
                length = 2 if 0xC0 <= status < 0xE0 else 1 if status >= 0xF8 else 3
                raw = bytes([param1 & 0xFF, (param1 >> 8) & 0xFF, (param1 >> 16) & 0xFF])
                self._queue.put((raw[:length], None))
            elif msg == MIM_LONGDATA:
                hdr = ctypes.cast(param1, POINTER(MIDIHDR)).contents
                data = ctypes.string_at(hdr.lpData, hdr.dwBytesRecorded)
                self._queue.put((data, param1))
        except Exception:  # Treiber-Thread darf nie werfen
            log.exception("Fehler im MIDI-Eingangs-Callback")

    def _pump(self) -> None:
        while True:
            item = self._queue.get()
            if item is None or not self._running:
                if not self._running:
                    return
                continue
            data, hdr_ptr = item
            if data and self._callback:
                try:
                    self._callback(data)
                except Exception:
                    log.exception("Fehler im MIDI-Listener")
            if hdr_ptr and self._in_handle:
                hdr = ctypes.cast(hdr_ptr, POINTER(MIDIHDR))
                self._dll.midiInAddBuffer(self._in_handle, hdr, ctypes.sizeof(MIDIHDR))
