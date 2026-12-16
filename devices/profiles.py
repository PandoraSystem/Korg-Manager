"""Geräteprofile. Erkennung primär über den USB-MIDI-Portnamen.

Familien-/Member-Codes der Identity-Antwort sind NICHT fest verdrahtet, weil sie
am echten Gerät verifiziert werden müssen. Sie werden im Log angezeigt und
können in ``devices/family_codes.json`` ergänzt werden.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

_CODES_FILE = Path(__file__).parent / "family_codes.json"


@dataclass(frozen=True)
class KorgProfile:
    key: str
    name: str
    series: str
    keywords: tuple[str, ...]
    tabs: tuple[str, ...] = field(default_factory=tuple)


PA_TABS = ("Main", "Keys", "Control", "Scale/Tuning", "Mic & Guitar",
           "Chords", "Jukebox", "Matrix")

PROFILES: tuple[KorgProfile, ...] = (
    KorgProfile("pa5x", "Korg Pa5X", "Pa", ("pa5x",), PA_TABS),
    KorgProfile("pa4x", "Korg Pa4X", "Pa", ("pa4x",), PA_TABS),
    KorgProfile("pa3x", "Korg Pa3X", "Pa", ("pa3x",), PA_TABS),
    KorgProfile("pa1000", "Korg Pa1000", "Pa", ("pa1000",), PA_TABS),
    KorgProfile("pa700", "Korg Pa700", "Pa", ("pa700",), PA_TABS),
    KorgProfile("pa600", "Korg Pa600", "Pa", ("pa600",), PA_TABS),
    KorgProfile("pa300", "Korg Pa300", "Pa", ("pa300",), PA_TABS),
    KorgProfile("ek50", "Korg EK-50", "EK", ("ek-50", "ek50"), PA_TABS[:3]),
    KorgProfile("kronos", "Korg Kronos", "Workstation", ("kronos",), PA_TABS[:3]),
    KorgProfile("nautilus", "Korg Nautilus", "Workstation", ("nautilus",), PA_TABS[:3]),
    KorgProfile("krome", "Korg Krome", "Workstation", ("krome",), PA_TABS[:3]),
)


def match_profile(port_name: str) -> KorgProfile | None:
    lowered = port_name.lower()
    for profile in PROFILES:
        if any(word in lowered for word in profile.keywords):
            return profile
    return None


def load_family_codes() -> dict[tuple[int, int], str]:
    """Liest benutzerdefinierte (family, member) -> Profil-Key Zuordnungen."""
    if not _CODES_FILE.exists():
        return {}
    raw = json.loads(_CODES_FILE.read_text("utf-8"))
    return {(int(item["family"]), int(item["member"])): item["profile"] for item in raw}


def profile_by_key(key: str) -> KorgProfile | None:
    return next((p for p in PROFILES if p.key == key), None)
