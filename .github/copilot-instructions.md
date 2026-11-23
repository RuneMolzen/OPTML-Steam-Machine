# Arbeitsweise für Agentic-Sessions (OPTML Steam Machine)

## Zweck des Repos
Dokumentation von Hardware-Analysen, Optimierungspotenzialen sowie (später) wiederverwendbaren Scripts/Methoden zur tiefgehenden Performance- und Effizienz-Optimierung der Valve Steam Machine („Fremont“).

## Prinzipien
- **Kontext zuerst:** Vor neuen Systemabfragen immer die bestehende Dokumentation in `docs/` prüfen, um doppelte Analysen zu vermeiden.
- **Strikt tokensparend arbeiten:** Gezielte, gebündelte Befehle nutzen; Ausgaben auf relevante Zeilen begrenzen (`grep`, `head`, kompakte Parser) statt großer Roh-Dumps.
- **Eigenständig & verifiziert:** Änderungen und Hypothesen direkt am System prüfen, Ergebnisse mit konkreten Mess-/Registerwerten in `docs/` festhalten und temporäre Dateien (lokal wie remote) stets aufräumen.
- **Defensives Hardware-Testing, Persistenz & Options-Doku:** Nur reversibel abgesicherte Optionen freischalten. Persistente Einstellungen (über Reboot/Standby hinweg) sind ausdrücklich gewünscht, müssen aber durch Fail-Safe-/Rollback-Mechanismen geschützt sein. Auf dem Zielsystem verwaltet `/etc/optml/optml.py` (Quellcode in `scripts/`) alle GPU-/CPU-/System-Optionen inkl. 45s-Boot-Crash-Guard; das Controller-/In-Game-Overlay im SteamOS Quick Access Menu läuft über Decky Loader unter `/home/deck/homebrew/plugins/OPTML` (Quellcode in `decky-optml/`). README & `docs/` werden auf Englisch gepflegt – für **jede** Option muss in `docs/options-reference.md` (und `docs/tuning-architecture.md`) klar dokumentiert sein, wie sie sich auswirkt; bei neuen oder geänderten Optionen ist diese Doku zwingend mitzuaktualisieren.

## Zugriff & Sicherheit
- **SSH & Root:** Passwortloser Zugriff via `ssh -o BatchMode=yes steam-machine`; Root-Befehle direkt per `sudo -n` (`NOPASSWD` ist eingerichtet – kein Passwort-Piping über `stdin` nötig).
- **Geheimnisschutz:** Niemals Zugangsdaten, Passwörter oder lokale IP-Adressen committen (verbleiben ausschließlich lokal in `.env.local`).
