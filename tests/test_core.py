import unittest

from core import midi_messages as mm
from core.backend import MockBackend
from core.identity import parse_identity_reply
from core.manager import KorgManager
from devices.profiles import match_profile

REPLY = bytes([0xF0, 0x7E, 0x00, 0x06, 0x02, 0x42, 0x10, 0x00, 0x05, 0x00,
               1, 0, 0, 0, 0xF7])


class MessageTests(unittest.TestCase):
    def test_cc_and_pc(self):
        self.assertEqual(mm.control_change(2, 7, 100), bytes([0xB2, 7, 100]))
        self.assertEqual(mm.program_change(0, 5), bytes([0xC0, 5]))

    def test_range_checks(self):
        with self.assertRaises(ValueError):
            mm.control_change(16, 0, 0)
        with self.assertRaises(ValueError):
            mm.note_on(0, 128)

    def test_sysex_parse(self):
        self.assertEqual(mm.parse_sysex_hex("F0 42 30 F7"), bytes([0xF0, 0x42, 0x30, 0xF7]))
        for bad in ("42 30", "F0 42 80 F7", "F0 ZZ F7"):
            with self.assertRaises(ValueError):
                mm.parse_sysex_hex(bad)

    def test_identity_request(self):
        self.assertEqual(mm.identity_request(), bytes([0xF0, 0x7E, 0x7F, 6, 1, 0xF7]))


class ExtraTests(unittest.TestCase):
    def test_master_tuning_center(self):
        msg = mm.master_tuning(0.0)
        self.assertEqual(msg, bytes([0xF0, 0x7F, 0x7F, 0x04, 0x03, 0x00, 0x40, 0xF7]))

    def test_master_tuning_range(self):
        with self.assertRaises(ValueError):
            mm.master_tuning(150)

    def test_chords(self):
        self.assertEqual(mm.chord_notes(60, "maj"), [60, 64, 67])
        with self.assertRaises(ValueError):
            mm.chord_notes(60, "xyz")


class IdentityTests(unittest.TestCase):
    def test_parse(self):
        reply = parse_identity_reply(REPLY)
        self.assertIsNotNone(reply)
        self.assertTrue(reply.is_korg)
        self.assertEqual(reply.family, 0x10)
        self.assertEqual(reply.member, 5)

    def test_invalid(self):
        self.assertIsNone(parse_identity_reply(b"\x90\x40\x40"))
        self.assertIsNone(parse_identity_reply(REPLY[:-2] + b"\xf7"))


class ProfileTests(unittest.TestCase):
    def test_match(self):
        self.assertEqual(match_profile("KORG Pa4X MIDI 1").key, "pa4x")
        self.assertEqual(match_profile("Kronos 2 Port").key, "kronos")
        self.assertEqual(match_profile("KORG EK-50").key, "ek50")
        self.assertIsNone(match_profile("Loopback MIDI"))


class ManagerTests(unittest.TestCase):
    def test_autoconnect_and_identity(self):
        backend = MockBackend("KORG Pa5X", reply=REPLY)
        manager = KorgManager(backend)
        detection = manager.auto_connect()
        self.assertEqual(detection.profile.key, "pa5x")
        self.assertIsNotNone(manager.identity)
        manager.send_cc(0, 7, 90)
        self.assertEqual(backend.sent[-1], bytes([0xB0, 7, 90]))

    def test_manual_connect_unknown_port(self):
        from devices.profiles import profile_by_key
        backend = MockBackend("USB MIDI Device")
        manager = KorgManager(backend)
        self.assertEqual(manager.list_ports(), ["USB MIDI Device"])
        result = manager.connect_manual("USB MIDI Device", profile_by_key("pa4x"))
        self.assertEqual(result.profile.key, "pa4x")
        self.assertEqual(manager.connected_port, "USB MIDI Device")

    def test_no_device(self):
        self.assertIsNone(KorgManager(MockBackend("Loopback")).auto_connect())

    def test_send_requires_connection(self):
        with self.assertRaises(RuntimeError):
            KorgManager(MockBackend()).send_cc(0, 7, 1)


if __name__ == "__main__":
    unittest.main()
