# Security Policy

[English](#english) · [Deutsch](#deutsch)

## English

### Reporting a vulnerability

Please do **not** report security issues in a public issue. Use GitHub's private reporting instead: **Security → Report a vulnerability** in the repository `Ebenhoeh80/tuya_project_cloud`. Include the affected version, steps to reproduce and the impact. Remove Access IDs, Access Secrets, tokens, stream URLs and device IDs from logs and screenshots first.

The **latest published version** is supported; fixes ship as a new patch release (HACS).

### Security model

- **Authentication:** At runtime only the Access ID and Access Secret of your own Tuya cloud project. No app login, QR code, user password or user token.
- **Credentials:** They live in Home Assistant's config entry (not additionally encrypted there) and are entered masked, without browser autocomplete. Pasted values are trimmed; empty values or values containing whitespace never reach the cloud.
- **No secrets in logs or diagnostics:** Diagnostics and the `get_device_status` service redact tokens, secrets, `local_key`, UID, location, stream URLs and `m3u8`; device IDs are pseudonymized. Debug logs only show shortened identifiers.
- **Local HLS proxy:** The proxy URLs contain a random token with 144 bits of entropy and must be treated like an access key. Signed Tuya URLs, keys and segments are never printed in states or logs. The proxy only fetches http(s) addresses of public hosts with a dotted name or a public IP address (short, numeric or hex IPv4 forms and IPv4-mapped IPv6 are judged as IP addresses too), follows redirects only after checking them and caps every response (playlist 2 MiB, key 4 KiB, segment 32 MiB). Its responses carry `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`. Resolved DNS names are not re-checked for internal addresses.
- **Writes:** Commands go to the project's devices. For the wallbox only the charge-current setpoint is written, only to levels the device reports up to the installation maximum and only with a confirmed readback; start/stop, earthing and authorization settings are never written. Charge control can be switched off in the options.
- **MQTT/WebRTC:** Experimental and off by default; the connection uses TLS whenever the broker supplies an `ssl`, `mqtts` or `wss` address.

### Recommendations for operators

1. Give the Tuya project only the API services it needs (per the Tuya docs: device management/control, IoT Core and IoT Video Live Stream) and rotate the Access Secret in the Tuya console if it was shared by accident (re-authenticate the integration).
2. Do not share proxy or stream URLs and do not post diagnostics downloads unchecked.
3. Keep Home Assistant up to date and do not expose it to the internet without protection.
4. Wallbox control is a physical function: use automations with low write rates and check them during a real charge.

---

<details>
<summary>Deutsch</summary>

## Deutsch

### Schwachstelle melden

Bitte melde Sicherheitslücken **nicht** als öffentliches Issue. Nutze stattdessen die private Meldung über GitHub: **Security → Report a vulnerability** im Repository `Ebenhoeh80/tuya_project_cloud`. Beschreibe die betroffene Version, die Schritte zum Nachstellen und die Auswirkung. Entferne vorher Access ID, Access Secret, Tokens, Stream-URLs und Geräte-IDs aus Logs und Screenshots.

Unterstützt wird jeweils die **neueste veröffentlichte Version**; Korrekturen erscheinen als neuer Patch-Release (HACS).

### Sicherheitsmodell

- **Anmeldung:** Zur Laufzeit nur Access ID und Access Secret des eigenen Tuya-Cloud-Projekts. Kein App-Login, kein QR-Code, kein Benutzer-Passwort und kein Benutzer-Token.
- **Zugangsdaten:** Sie liegen im Konfigurationseintrag von Home Assistant (dort nicht zusätzlich verschlüsselt) und werden im Formular verdeckt eingegeben, ohne Autovervollständigung. Eingefügte Werte werden getrimmt; leere oder Leerzeichen enthaltende Werte erreichen die Cloud nicht.
- **Keine Geheimnisse in Logs und Diagnose:** Diagnose und Dienst `get_device_status` schwärzen Tokens, Secrets, `local_key`, UID, Standort, Stream-URLs und `m3u8`; Geräte-IDs werden pseudonymisiert. Debug-Logs nennen nur gekürzte Kennungen.
- **Lokaler HLS-Proxy:** Die Proxy-URLs enthalten einen zufälligen Token mit 144 Bit Entropie und sind wie ein Zugangsschlüssel zu behandeln. Signierte Tuya-URLs, Schlüssel und Segmente werden nie in Zuständen oder Logs ausgegeben. Der Proxy ruft nur http(s)-Adressen öffentlicher Hosts mit Punkt im Namen oder öffentlicher IP-Adressen ab (auch verkürzte, numerische oder hexadezimale IPv4-Schreibweisen und IPv4-mapped-IPv6 werden als IP-Adressen geprüft), folgt Weiterleitungen nur geprüft und begrenzt die Größe jeder Antwort (Playlist 2 MiB, Schlüssel 4 KiB, Segment 32 MiB). Seine Antworten sind mit `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` und `Referrer-Policy: no-referrer` gekennzeichnet. Aufgelöste DNS-Namen werden nicht erneut auf interne Adressen geprüft.
- **Schreibzugriffe:** Befehle gehen an die Geräte des Projekts. Für die Wallbox wird ausschließlich der Ladestrom-Sollwert geschrieben, nur auf vom Gerät gemeldete Stufen bis zum Installationsmaximum und nur mit bestätigtem Readback; Start/Stop, Erdungs- und Freigabe-Einstellungen werden nie geschrieben. Die Ladestrom-Steuerung lässt sich in den Optionen abschalten.
- **MQTT/WebRTC:** Experimentell und standardmäßig aus; die Verbindung nutzt TLS, sofern der Broker eine `ssl`-, `mqtts`- oder `wss`-Adresse liefert.

### Empfehlungen für Betreiber

1. Gib dem Tuya-Projekt nur die nötigen API-Dienste (laut Tuya-Doku Gerätesteuerung/-verwaltung, IoT Core und IoT Video Live Stream) und rotiere das Access Secret in der Tuya-Konsole, wenn es ungewollt geteilt wurde (Integration neu authentifizieren).
2. Teile keine Proxy- oder Stream-URLs und poste keine Diagnose-Downloads ungeprüft.
3. Halte Home Assistant aktuell und exponiere ihn nicht ohne Absicherung ins Internet.
4. Die Wallbox-Steuerung ist eine physische Funktion: Nutze Automationen mit niedrigen Schreibraten und prüfe sie bei einer echten Ladung.

</details>
