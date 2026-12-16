# Pandora® Korg Manager

Windows-11-Tool (PyQt6) zur Steuerung von Korg-Keyboards über USB-MIDI mit automatischer Modellerkennung.

## Installation
1. Python 3.11+ installieren (getestet nur für die Logik; Windows-MIDI-Zugriff noch nicht am Gerät geprüft), Korg-USB-MIDI-Treiber installieren (Keyboard per USB verbinden).
2. `run.bat` starten (legt `.venv` an, installiert Abhängigkeiten, startet die App).

## Funktionen
- MIDI-Zugriff unter Windows über winmm.dll (kein Compiler, keine Zusatzpakete, jede Python-Version).
- Manuelle Wahl von Port und Modell, falls der Portname das Modell nicht enthält.
- Autodetect: Suche nach Korg-USB-MIDI-Ports, Zuordnung per Portname (Pa5X, Pa4X, Pa3X, Pa1000, Pa700, Pa600, Pa300, EK-50, Kronos, Nautilus, Krome) und Identity Request.
- Tabs wie im Display: Main, Keys, Control, Scale/Tuning, Mic & Guitar, Chords, Jukebox, Matrix.
- Sound-Editor im Odyssey-Stil (VCF, Envelope, LFO, Effekte) und SysEx-Konsole.

## Wichtige Hinweise
- Gesendet werden Standard-MIDI-Nachrichten (CC, Program/Bank, Noten, Realtime, Master Tuning).
- Modellspezifische Korg-SysEx-Funktionen (Styles, Pads, Setlists, Datei-Zugriff) benötigen die MIDI-Implementation des jeweiligen Modells und sind noch nicht eingebaut. Über die SysEx-Konsole lassen sie sich testen.
- Familien-/Member-Codes der Identity-Antwort werden im Log angezeigt und können in `devices/family_codes.json` zugeordnet werden.

## Struktur
`core/` (MIDI, Erkennung, Manager, ohne Qt), `devices/` (Profile), `ui/` (Oberfläche), `tests/`.

## Tests
`python -m unittest discover -s tests`

## Lizenz
MIT (siehe `LICENSE`).
