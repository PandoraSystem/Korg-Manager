# Testplan für den ersten Lauf am Gerät

1. Keyboard per USB anschließen, einschalten, ggf. Korg-USB-MIDI-Treiber installieren.
2. Andere MIDI-Software (Korg-Editor, DAW) schließen, sonst ist der Port belegt.
3. `run.bat` starten. Bei Fehlern bleibt das Fenster offen, Details stehen in `korg_manager.log`.
4. Im Log prüfen: Zeile "MIDI-Ausgänge: ..." und "Verbunden: ... -> Modell".
5. Wird das Modell nicht erkannt: Port und Modell oben manuell wählen, "Verbinden".
6. Seite Control: Fader bewegen (Kanal wählen), Keyboard-Reaktion beobachten.
7. Seite Matrix/Chords: Töne müssen am Keyboard erklingen.
8. Im Log nach "IN" und "Identity:" suchen und `korg_manager.log` an Claude schicken.
