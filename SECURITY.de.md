# Sicherheitsrichtlinie

[English](SECURITY.md) · [Deutsch](SECURITY.de.md)

### Schwachstelle melden

Bitte melde Sicherheitslücken **nicht** als öffentliches Issue. Nutze stattdessen die private Meldung über GitHub: **Security → Report a vulnerability** im Repository `Ebenhoeh80/tuya_project_cloud`. Beschreibe die betroffene Version, die Schritte zum Nachstellen und die Auswirkung. Entferne vorher Access ID, Access Secret, Tokens, Stream-URLs und Geräte-IDs aus Logs und Screenshots.

Unterstützt wird jeweils die **neueste veröffentlichte Version**; Korrekturen erscheinen als neuer Patch-Release (HACS).

### Sicherheitsmodell

- **Anmeldung:** Zur Laufzeit nur Access ID und Access Secret des eigenen Tuya-Cloud-Projekts. Kein App-Login, kein QR-Code, kein Benutzer-Passwort und kein Benutzer-Token.
- **Zugangsdaten:** Sie liegen im Konfigurationseintrag von Home Assistant (dort nicht zusätzlich verschlüsselt) und werden im Formular verdeckt eingegeben, ohne Autovervollständigung. Eingefügte Werte werden getrimmt; leere oder Leerzeichen enthaltende Werte erreichen die Cloud nicht.
- **Keine Geheimnisse in Logs und Diagnose:** Diagnose und Dienst `get_device_status` schwärzen Tokens, Secrets, `local_key`, UID, Standort, Stream-URLs und `m3u8`; Geräte-IDs werden pseudonymisiert. Debug-Logs nennen nur gekürzte Kennungen.
- **Lokaler HLS-Proxy:** Die Proxy-URLs enthalten einen zufälligen Token mit 144 Bit Entropie und sind wie ein Zugangsschlüssel zu behandeln. Signierte Tuya-URLs, Schlüssel und Segmente werden nie in Zuständen oder Logs ausgegeben. Der Proxy ruft nur http(s)-Adressen öffentlicher Hosts ab (auch verkürzte, numerische oder hexadezimale IPv4-Schreibweisen und IPv4-mapped-IPv6 werden als IP-Adressen geprüft), folgt Weiterleitungen nur geprüft und begrenzt die Größe jeder Antwort (Playlist 2 MiB, Schlüssel 4 KiB, Segment 32 MiB). Seine Antworten sind mit `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` und `Referrer-Policy: no-referrer` gekennzeichnet. Aufgelöste DNS-Namen werden nicht erneut auf interne Adressen geprüft.
- **Schreibzugriffe:** Befehle gehen an die Geräte des Projekts. Für die Wallbox wird ausschließlich der Ladestrom-Sollwert geschrieben, nur auf vom Gerät gemeldete Stufen bis zum Installationsmaximum und nur mit bestätigtem Readback; Start/Stop, Erdungs- und Freigabe-Einstellungen werden nie geschrieben. Die Ladestrom-Steuerung lässt sich in den Optionen abschalten.
- **MQTT/WebRTC:** Experimentell und standardmäßig aus; die Verbindung nutzt TLS, sofern der Broker eine `ssl`-, `mqtts`- oder `wss`-Adresse liefert.

### Empfehlungen für Betreiber

1. Gib dem Tuya-Projekt nur die nötigen API-Dienste (laut Tuya-Doku Gerätesteuerung/-verwaltung, IoT Core und IoT Video Live Stream) und rotiere das Access Secret in der Tuya-Konsole, wenn es ungewollt geteilt wurde (Integration neu authentifizieren).
2. Teile keine Proxy- oder Stream-URLs und poste keine Diagnose-Downloads ungeprüft.
3. Halte Home Assistant aktuell und exponiere ihn nicht ohne Absicherung ins Internet.
4. Die Wallbox-Steuerung ist eine physische Funktion: Nutze Automationen mit niedrigen Schreibraten und prüfe sie bei einer echten Ladung.
