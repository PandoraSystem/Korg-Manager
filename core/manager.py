"""Zentrale Steuerlogik: Verbinden, Autodetect, Senden (ohne Qt)."""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from typing import Callable

from devices.profiles import (KorgProfile, load_family_codes, match_profile,
                              profile_by_key)

from . import midi_messages as mm
from .backend import MidiBackend
from .identity import IdentityReply, parse_identity_reply

log = logging.getLogger("korg_manager")


@dataclass
class Detection:
    port: str
    profile: KorgProfile | None
    identity: IdentityReply | None


class KorgManager:
    def __init__(self, backend: MidiBackend) -> None:
        self._backend = backend
        self._lock = threading.Lock()
        self.connected_port: str | None = None
        self.profile: KorgProfile | None = None
        self.identity: IdentityReply | None = None
        self.listeners: list[Callable[[bytes], None]] = []

    # --- Erkennung -----------------------------------------------------
    def scan(self) -> list[Detection]:
        """Findet alle Ports, die zu einem bekannten Korg-Modell passen."""
        found = []
        for port in self._backend.list_outputs():
            profile = match_profile(port)
            if profile is not None or "korg" in port.lower():
                found.append(Detection(port, profile, None))
        return found

    def list_ports(self) -> list[str]:
        """Alle verfügbaren MIDI-Ausgänge (für Diagnose und manuelle Wahl)."""
        return self._backend.list_outputs()

    def connect_manual(self, port: str, profile: KorgProfile | None) -> Detection:
        return self.connect(Detection(port, profile or match_profile(port), None))

    def connect(self, detection: Detection) -> Detection:
        inputs = self._backend.list_inputs()
        input_port = detection.port if detection.port in inputs else next(
            (p for p in inputs if p.lower().startswith(detection.port.lower()[:8])), None)
        self._backend.open(detection.port, input_port)
        self._backend.set_callback(self._on_message)
        self.connected_port = detection.port
        self.profile = detection.profile
        self.identity = None
        log.info("Verbunden mit %s", detection.port)
        self._backend.send(mm.identity_request())
        return detection

    def _on_message(self, data: bytes) -> None:
        reply = parse_identity_reply(data)
        if reply is not None and reply.is_korg:
            self.identity = reply
            log.info("Identity: family=%s member=%s rev=%s", reply.family,
                     reply.member, reply.revision.hex())
            key = load_family_codes().get((reply.family, reply.member))
            if key and (resolved := profile_by_key(key)):
                self.profile = resolved
        for listener in list(self.listeners):
            listener(data)

    def auto_connect(self) -> Detection | None:
        found = self.scan()
        if not found:
            return None
        return self.connect(found[0])

    def disconnect(self) -> None:
        self._backend.close()
        self.connected_port = None

    # --- Senden --------------------------------------------------------
    def send(self, data: bytes) -> None:
        if self.connected_port is None:
            raise RuntimeError("Kein Keyboard verbunden")
        with self._lock:
            self._backend.send(data)

    def send_cc(self, channel: int, controller: int, value: int) -> None:
        self.send(mm.control_change(channel, controller, value))

    def send_program(self, channel: int, msb: int, lsb: int, program: int) -> None:
        for msg in mm.bank_select(channel, msb, lsb):
            self.send(msg)
        self.send(mm.program_change(channel, program))

    def send_sysex_hex(self, text: str) -> None:
        self.send(mm.parse_sysex_hex(text))
