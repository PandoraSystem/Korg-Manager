"""Auswertung der Universal-Identity-Antwort."""
from __future__ import annotations

from dataclasses import dataclass

from .midi_messages import KORG_ID


@dataclass(frozen=True)
class IdentityReply:
    device_id: int
    manufacturer: int
    family: int
    member: int
    revision: bytes

    @property
    def is_korg(self) -> bool:
        return self.manufacturer == KORG_ID


def parse_identity_reply(data: bytes) -> IdentityReply | None:
    """F0 7E id 06 02 mm ff ff nn nn rr rr rr rr F7 (ein-Byte-Hersteller-ID)."""
    if len(data) < 15 or data[0] != 0xF0 or data[-1] != 0xF7:
        return None
    if data[1] != 0x7E or data[3] != 0x06 or data[4] != 0x02:
        return None
    if data[5] == 0x00:  # dreibyte-Hersteller-ID, für Korg nicht relevant
        return None
    body = data[5:-1]
    if len(body) != 9:
        return None
    return IdentityReply(
        device_id=data[2],
        manufacturer=body[0],
        family=body[1] | (body[2] << 7),
        member=body[3] | (body[4] << 7),
        revision=bytes(body[5:9]),
    )
