# Session-Handoff: Pandora® Korg Manager

Stand: 2026-12-15
Letzter erledigter Schritt: 2 Projektstruktur, 10 Tests des Kerns
Nächster Schritt: 3 echte USB-Prüfung am HP Pavilion (Win11, Python 3.15)

## Ziel
Windows-11-Tool (PyQt6) für alle Korg-Keyboard-Funktionen über USB mit Modell-Autodetect, UI nach Korg-Display und ARP-Odyssey-Vorlage.

## Checkliste
1. [X] Anforderungen festhalten
2. [X] Projektstruktur
3. [ ] USB-MIDI-Schicht (Mock getestet, RtMidiBackend nicht am Gerät geprüft)
4. [ ] Geräteprofile/Modell-Erkennung (Portname getestet, Family-Codes nur am Gerät ermittelbar)
5. [ ] UI-Grundgerüst (nur Syntax geprüft, PyQt6 fehlt in der Sandbox)
6. [ ] Sound-Editor (nur Syntax)
7. [ ] Menü-Seiten (nur Syntax)
8. [ ] Steuerlogik (Standard-MIDI fertig, Korg-SysEx offen)
9. [ ] Fehlerbehandlung und Logging
10. [X] Tests (10 Unit-Tests, OK)
11. [ ] Formatierung/Lint (ruff nicht verfügbar)
12. [ ] README, requirements, run.bat, ZIP
13. [ ] Abschlusskontrolle

## Entscheidungen
- python-rtmidi entfernt (kein Wheel für Python 3.15, Build scheiterte); Windows nutzt winmm.dll per ctypes.

## Blocker
- Kein PyQt6, kein python-rtmidi, kein Keyboard in der Sandbox.
