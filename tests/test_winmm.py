import ctypes
import unittest
from unittest import mock

from core import winmm_backend as wm


class FakeDll:
    """Minimaler winmm-Ersatz: zeichnet Aufrufe auf."""

    def __init__(self):
        self.short = []
        self.long = []
        self.opened = []

    def __getattr__(self, name):  # Funktionsobjekte mit argtypes/restype
        func = mock.MagicMock(return_value=0)
        object.__setattr__(self, name, func)
        return func


def make_backend():
    dll = FakeDll()
    dll.midiOutGetNumDevs = lambda: 1
    dll.midiInGetNumDevs = lambda: 1

    def caps_out(i, ref, size):
        ref._obj.szPname = "KORG Pa5X"
        return 0

    def caps_in(i, ref, size):
        ref._obj.szPname = "KORG Pa5X"
        return 0
    dll.midiOutGetDevCapsW = mock.MagicMock(side_effect=caps_out)
    dll.midiInGetDevCapsW = mock.MagicMock(side_effect=caps_in)
    dll.midiOutShortMsg = mock.MagicMock(return_value=0)
    return wm.WinMmBackend(dll=dll), dll


class StructTests(unittest.TestCase):
    def test_sizes(self):
        if ctypes.sizeof(ctypes.c_wchar) == 2:  # nur unter Windows (UTF-16 wchar)
            self.assertEqual(ctypes.sizeof(wm.MIDIOUTCAPSW), 84)
            self.assertEqual(ctypes.sizeof(wm.MIDIINCAPSW), 76)
        if ctypes.sizeof(ctypes.c_void_p) == 8:
            self.assertEqual(ctypes.sizeof(wm.MIDIHDR), 120)


class BackendTests(unittest.TestCase):
    def test_list_ports(self):
        backend, _ = make_backend()
        self.assertEqual(backend.list_outputs(), ["KORG Pa5X"])
        self.assertEqual(backend.list_inputs(), ["KORG Pa5X"])

    def test_short_message_packing(self):
        backend, dll = make_backend()
        backend._out_handle = ctypes.c_void_p(1)
        backend.send(bytes([0xB0, 7, 100]))
        args = dll.midiOutShortMsg.call_args[0]
        self.assertEqual(args[1], 0xB0 | (7 << 8) | (100 << 16))

    def test_program_change_two_bytes(self):
        backend, dll = make_backend()
        backend._out_handle = ctypes.c_void_p(1)
        backend.send(bytes([0xC0, 5]))
        self.assertEqual(dll.midiOutShortMsg.call_args[0][1], 0xC0 | (5 << 8))

    def test_send_requires_open(self):
        backend, _ = make_backend()
        with self.assertRaises(RuntimeError):
            backend.send(bytes([0x90, 60, 100]))

    def test_input_short_message(self):
        backend, _ = make_backend()
        got = []
        backend.set_callback(got.append)
        backend._on_in(None, wm.MIM_DATA, 0, 0x90 | (60 << 8) | (100 << 16), 0)
        data, _ptr = backend._queue.get_nowait()
        self.assertEqual(data, bytes([0x90, 60, 100]))


if __name__ == "__main__":
    unittest.main()
