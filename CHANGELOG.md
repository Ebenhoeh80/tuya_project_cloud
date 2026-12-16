> Backfill note (29.11.2026): Entries 0.4.8 to 0.4.21 describe the insight reached at the time; the measured live results, including disproved hypotheses, are in the corresponding GitHub release notes and the architecture log. 0.4.22 closes the chain with the proven stream switch, 0.4.23 hardens filtering against a single main-stream fragment in the first window, 0.4.24 corrects a prematurely accepted 2:1 majority and the ineffective time fallback, and 0.4.25 removes two unused loggers and documents the third CodeQL finding as a false positive.

<details>
<summary>Deutsch</summary>

> Nachträgliche Einordnung (29.11.2026): Die Einträge 0.4.8 bis 0.4.21 beschreiben die jeweils damals erreichte Erkenntnis; die live gemessenen Ergebnisse einschließlich der widerlegten Hypothesen stehen in den zugehörigen GitHub-Release-Notes und im Architektur-Log. 0.4.22 schließt die Kette mit dem nachgewiesenen Streamwechsel ab; 0.4.23 härtet die Filterung gegen ein einzelnes Mainstream-Fragment im ersten Fenster ab; 0.4.24 korrigiert eine zu früh akzeptierte 2:1-Mehrheit und den wirkungslosen Zeitfallback; 0.4.25 entfernt zwei ungenutzte Logger und dokumentiert den dritten CodeQL-Befund als False Positive.

</details>


## [0.4.45] - 2026-12-16

- Fixed a device-registry ownership collision reported in HACS default review (`hacs/default#15359`): device identifiers now use only `(tuya_project_cloud, <device id>)` and no longer add the core Tuya identifier. Stale-device cleanup detaches only this integration's config entry instead of deleting a shared device registry entry.
- Added an upgrade migration that removes the legacy `(tuya, <device id>)` identifier from existing devices while preserving foreign config-entry associations. Live HA registry verification confirmed and corrected the migration need.
- Regression tests and docs updated to reflect the own-identifier-only contract.

<details>
<summary>Deutsch</summary>

- Geräte-Registry-Ownership-Kollision aus dem HACS-Default-Review behoben (`hacs/default#15359`): Geräte-Identifier verwenden nur noch `(tuya_project_cloud, <Geräte-ID>)` und ergänzen keinen Core-Tuya-Identifier mehr. Stale-Device-Cleanup löst nur noch die Config-Entry-Zuordnung dieser Integration, statt einen gemeinsamen Geräte-Registry-Eintrag zu löschen.
- Upgrade-Migration ergänzt, die den Legacy-Identifier `(tuya, <Geräte-ID>)` bei bestehenden Geräten entfernt und fremde Config-Entry-Zuordnungen erhält. Live-HA-Registry-Verifikation bestätigte und schloss den Migration-Bedarf ab.
- Regressionstests und Doku auf den Own-Identifier-Only-Vertrag aktualisiert.

</details>

## [0.4.44] - 2026-12-14

### English

- **Maintenance:** Updated Ruff from 0.17.6 to 0.17.7 for the test and lint environment.
- **Documentation:** Added a reusable MAI 2 Flash maintainer prompt for issue, PR, release and public-comment workflows.
- **Documentation:** Fixed malformed trailing text in both architecture documents.
- **Known external limit:** Battery-camera issue #20 remains open. Tuya confirmed that the cloud receives no media for at least one low-power door viewer, so repository changes cannot create a picture while the device sends no media.

<details>
<summary>Deutsch</summary>

- **Wartung:** Ruff wurde für Test- und Lint-Umgebung von 0.17.6 auf 0.17.7 aktualisiert.
- **Dokumentation:** Ein wiederverwendbarer MAI-2-Flash-Maintainer-Prompt für Issue-, PR-, Release- und öffentliche Kommentarabläufe wurde ergänzt.
- **Dokumentation:** Beschädigte Satzfragmente in beiden Architektur-Dokumenten wurden korrigiert.
- **Bekannte externe Grenze:** Issue #20 zu Akku-Kameras bleibt offen. Tuya hat bestätigt, dass die Cloud bei mindestens einem stromsparenden Türspion keine Medien erhält; Repository-Änderungen können kein Bild erzeugen, solange das Gerät keine Medien sendet.

</details>

## [0.4.43] - 2026-12-14

### English

- **Maintenance:** Updated both CodeQL workflow steps to `github/codeql-action` 4.39.6. Keeping `init` and `analyze` on the same commit prevents CI from rejecting a mixed-version CodeQL configuration.
- **Maintenance:** Added a Dependabot group for `github/codeql-action/*` updates so future action updates are proposed and merged together.
- **Known external limit:** Battery-camera issue #20 remains open. Tuya confirmed that its cloud receives no media for at least one low-power door viewer, so this repository cannot create a picture until the cloud/device side starts sending media.

<details>
<summary>Deutsch</summary>

- **Wartung:** Beide CodeQL-Workflow-Schritte wurden auf `github/codeql-action` 4.39.6 aktualisiert. Ein gemeinsamer Commit für `init` und `analyze` verhindert gemischte CodeQL-Versionen und damit CI-Ablehnungen.
- **Wartung:** Dependabot bündelt künftige `github/codeql-action/*`-Updates in einer gemeinsamen Gruppe.
- **Bekannte externe Grenze:** Issue #20 zu Akku-Kameras bleibt offen. Tuya hat bestätigt, dass die Cloud bei mindestens einem stromsparenden Türspion keine Medien erhält; dieses Repository kann kein Bild erzeugen, solange die Gerätesicht oder die Cloud keinen Stream sendet.

</details>

## [0.4.42] - 2026-12-11

### English

First stable release of the 0.4.42 line. It collects everything from 0.4.42-beta.1 to beta.18, all in `main` and all tested in CI. Items marked **not live-verified** are not yet confirmed on a real device; your reports decide that (see "How to test").

**Upgrade notes**

- **Energy history:** `add_ele` is now a plain measurement in kWh instead of a total counter. The value is unchanged, but the long-term statistics of this entity end at the upgrade.
- Entity IDs and unique IDs are unchanged. The event entity `Person detection` is now displayed as `Alarm`; its entity ID stays (for example `event.<device>_personenerkennung`).

**New**

- Alarm event `Alarm`: `human_detected` for human detections and `doorbell_message` for doorbell messages of door viewers. Live check on beta.13: 20 minutes without a repeated event.
- Doorbell picture event `doorbell_picture` for door viewers whose shadow reports `doorbell_pic`. A re-signed picture URL does not fire again. **Not live-verified.**
- Diagnostic `Connectivity` binary sensor per device: on when the cloud lists the device as online, and it stays available while the device is offline. Live check on Home Assistant 2026.12: eight devices, seven on, one off, matching the cloud state.
- Diagnostics list `status_codes_without_specification` (code names only, no values), so unmapped datapoints are visible.
- Sleeping battery devices: the log says that a command takes effect on wake-up. The cloud accepts the command; the switch changes only after the device wakes.
- Community: issue forms and a pull request template under `.github/`.

**Fixes**

- The alarm event no longer fires on every poll. Events are identified by command and image path, not by re-signed URLs or re-encrypted payloads. Live check on beta.13: no change in the digest over about 20 minutes.
- Battery cameras (HLS): continuity counters across segments, discontinuity tags, an 8-second frozen-playlist timeout, the correct 29.97 fps timestamp step and rebasing of segments whose length is not a multiple of 16 bytes. Live check: no timestamp jumps, playlist reloads or packet errors in the pipeline. The door viewer still shows a black picture (see known limits).
- Battery cameras no longer keep a go2rtc WebRTC provider, which cannot answer WebRTC for this HLS source, and no longer use Home Assistant's stream preload. **Not live-verified** as separate changes.
- A WebRTC connection that starts while the entry unloads no longer leaves an MQTT client running. **Not live-verified.**
- A WebRTC MQTT connection that receives no traffic during an active session is re-established on the next offer. **Not live-verified.**
- A rejected read signature (`sign invalid`, codes 1004/1005) is retried once with a fresh token. Writes are never retried. **Not live-verified.**
- An HTTP 200 reply to the HLS playlist request that is not a playlist counts as a failed allocation. **Not live-verified.**
- `sw_version` is passed to Home Assistant's device info as a keyword argument. Home Assistant 2026.12 provides it as a dataclass; the old dict-style access stops working in 2027.12.
- Functions and specifications that the cloud reports as unsupported are requested again only after one hour, not on every refresh. Working devices keep their data.
- Security: the local HLS proxy refuses single-label host names such as `http://nas/...`.
- Documentation: README in English (primary), German, French and Spanish.

**Known limits**

- The battery door viewer that the Tuya cloud serves as black frames still shows a black picture. Tuya support confirmed that the cloud receives no media from the device (ticket T202612060031). No change in this integration can fix that. Tracking: issue #20.
- The vendor app's peer-to-peer channel is not available to third parties.

**How to test (please report)**

1. Update to 0.4.42 in HACS and restart Home Assistant.
2. Connectivity: the `Connectivity` sensor of each device should match the state in the Tuya app. Switch a device off or unplug it; the sensor changes to off within one scan interval.
3. Alarm: trigger a human detection on a door viewer or a pan/tilt camera. Expected: one `human_detected` event per detection. Report repeated events without a detection, with the version number.
4. Doorbell: press the door viewer's doorbell. Check which event type appears (`doorbell_message`) and whether one press gives one event. When a doorbell picture arrives, check for `doorbell_picture`. **This needs a real picture and is still open.**
5. Battery camera live view: open the camera and report whether you see a picture, a black frame or a spinner, and whether the vendor app shows video at the same time.
6. Sleeping battery device: switch an indicator on a sleeping device. The log should say that it takes effect on wake-up, and the switch should change only after the device wakes.
7. Optional WebRTC (off by default): enable it, open a camera, leave it for several minutes, then resume. Report whether the picture recovers.
8. Energy dashboard: the `add_ele` history starts at the upgrade. This is expected (see upgrade notes); report anything else.
9. Diagnostics: download the diagnostics and look at `status_codes_without_specification`. Tell us which codes you expected to become entities.

**Reporting:** version (0.4.42), device model as shown in the app, firmware if known, steps, expected versus observed behaviour, time, and the redacted diagnostics file. Do not post serial numbers, device or home IDs, stream URLs, tokens or addresses.

<details>
<summary>Deutsch</summary>

Erste stabile Version der 0.4.42-Reihe. Sie fasst alles aus 0.4.42-beta.1 bis beta.18 zusammen; alles ist in `main` und in der CI getestet. Punkte mit **nicht live geprüft** sind auf einem echten Gerät noch nicht bestätigt; Ihre Rückmeldungen entscheiden darüber (siehe „So testen Sie“).

**Hinweise zum Upgrade**

- **Energie-Verlauf:** `add_ele` ist jetzt eine einfache Messung in kWh statt eines Summenzählers. Der Wert bleibt gleich, aber die Langzeitstatistik dieser Entität endet mit dem Upgrade.
- Entity-IDs und Unique-IDs bleiben gleich. Die Ereignis-Entität `Personenerkennung` heißt jetzt im Anzeigenamen `Alarm`; ihre Entity-ID bleibt (zum Beispiel `event.<Gerät>_personenerkennung`).

**Neu**

- Alarm-Ereignis `Alarm`: `human_detected` bei Personenerkennung und `doorbell_message` bei Klingelnachrichten von Türspionen. Live-Prüfung mit beta.13: 20 Minuten ohne wiederholtes Ereignis.
- Klingelbild-Ereignis `doorbell_picture` für Türspione, deren Shadow `doorbell_pic` meldet. Eine neu signierte Bild-URL löst nicht erneut aus. **Nicht live geprüft.**
- Diagnostischer Binärsensor `Verbindung` pro Gerät: an, wenn die Cloud das Gerät als online führt; er bleibt verfügbar, während das Gerät offline ist. Live-Prüfung auf Home Assistant 2026.12: acht Geräte, sieben an, eines aus, passend zum Cloud-Status.
- Die Diagnose listet `status_codes_without_specification` (nur Code-Namen, keine Werte), damit nicht zugeordnete Datenpunkte sichtbar sind.
- Schlafende Akku-Geräte: Das Log sagt, dass ein Befehl beim Aufwachen wirkt. Die Cloud nimmt den Befehl an; der Schalter ändert sich erst, wenn das Gerät aufwacht.
- Community: Issue-Formulare und eine Pull-Request-Vorlage unter `.github/`.

**Fehlerbehebungen**

- Das Alarm-Ereignis löst nicht mehr bei jeder Abfrage aus. Ereignisse werden über Befehl und Bildpfad erkannt, nicht über neu signierte URLs oder neu verschlüsselte Nutzlasten. Live-Prüfung mit beta.13: über rund 20 Minuten keine Änderung des Digests.
- Akku-Kameras (HLS): Continuity-Counter über Segmente, Discontinuity-Tags, ein Timeout von 8 Sekunden für eingefrorene Playlists, der korrekte Zeitschritt von 29,97 fps und die Neuausrichtung von Segmenten, deren Länge kein Vielfaches von 16 Byte ist. Live-Prüfung: keine Zeitstempelsprünge, Playlist-Neuladen oder Paketfehler in der Pipeline. Der Türspion zeigt weiterhin ein schwarzes Bild (siehe bekannte Grenzen).
- Akku-Kameras behalten keinen go2rtc-WebRTC-Provider mehr, der diese HLS-Quelle nicht beantworten kann, und nutzen nicht mehr das Vorladen des Streams in Home Assistant. **Nicht live geprüft** als eigene Änderungen.
- Eine WebRTC-Verbindung, die beim Entladen des Eintrags startet, lässt keinen MQTT-Client mehr laufen. **Nicht live geprüft.**
- Eine WebRTC-MQTT-Verbindung ohne Verkehr während einer aktiven Sitzung wird beim nächsten Offer neu aufgebaut. **Nicht live geprüft.**
- Eine abgelehnte Lese-Signatur (`sign invalid`, Codes 1004/1005) wird einmal mit frischem Token wiederholt. Schreibzugriffe werden nie wiederholt. **Nicht live geprüft.**
- Eine HTTP-200-Antwort auf die HLS-Playlist-Anfrage, die keine Playlist ist, zählt als fehlgeschlagene Allokation. **Nicht live geprüft.**
- `sw_version` wird der Home-Assistant-Geräteinfo als Schlüsselwort-Argument übergeben. Home Assistant 2026.12 liefert sie als Dataclass; der alte Dictionary-Zugriff entfällt in 2027.12.
- Funktionen und Spezifikationen, die die Cloud als nicht unterstützt meldet, werden erst nach einer Stunde erneut angefragt, nicht bei jeder Aktualisierung. Funktionierende Geräte behalten ihre Daten.
- Sicherheit: Der lokale HLS-Proxy lehnt Hostnamen ohne Punkt ab, etwa `http://nas/...`.
- Dokumentation: README auf Englisch (Hauptfassung), Deutsch, Französisch und Spanisch.

**Bekannte Grenzen**

- Der Türspion, den die Tuya-Cloud als schwarze Frames liefert, zeigt weiterhin ein schwarzes Bild. Der Tuya-Support hat bestätigt, dass die Cloud keine Medien vom Gerät erhält (Ticket T202612060031). Keine Änderung in dieser Integration kann das beheben. Verfolgt in Issue #20.
- Der Peer-to-Peer-Kanal der Hersteller-App steht Dritten nicht zur Verfügung.

**So testen Sie (bitte rückmelden)**

1. Auf 0.4.42 in HACS aktualisieren und Home Assistant neu starten.
2. Verbindung: Der Sensor `Verbindung` jedes Geräts sollte dem Status in der Tuya-App entsprechen. Schalten Sie ein Gerät aus oder ziehen Sie den Stecker; der Sensor wechselt innerhalb eines Abfrageintervalls auf aus.
3. Alarm: Lösen Sie an einem Türspion oder einer Pan/Tilt-Kamera eine Personenerkennung aus. Erwartet: ein Ereignis `human_detected` pro Erkennung. Melden Sie wiederholte Ereignisse ohne Erkennung mit Versionsnummer.
4. Klingel: Drücken Sie die Klingel am Türspion. Prüfen Sie, welcher Ereignistyp erscheint (`doorbell_message`) und ob ein Druck ein Ereignis erzeugt. Kommt ein neues Klingelbild, prüfen Sie `doorbell_picture`. **Dafür braucht es ein echtes Bild; das ist noch offen.**
5. Live-Bild der Akku-Kamera: Öffnen Sie die Kamera und melden Sie, ob Sie ein Bild, ein schwarzes Bild oder den Ladekreis sehen und ob die Hersteller-App gleichzeitig Video zeigt.
6. Schlafendes Akku-Gerät: Schalten Sie eine Statusleuchte an einem schlafenden Gerät. Das Log sollte den Hinweis zum Aufwachen zeigen; der Schalter ändert sich erst, wenn das Gerät aufwacht.
7. Optional WebRTC (standardmäßig aus): Aktivieren Sie es, öffnen Sie eine Kamera, lassen Sie sie einige Minuten stehen und setzen Sie sie fort. Melden Sie, ob sich das Bild erholt.
8. Energie-Dashboard: Der Verlauf von `add_ele` beginnt mit dem Upgrade. Das ist erwartet (siehe Upgrade-Hinweise); melden Sie alles andere.
9. Diagnose: Laden Sie die Diagnose herunter und prüfen Sie `status_codes_without_specification`. Nennen Sie uns Codes, von denen Sie erwartet hätten, dass sie Entitäten werden.

**Meldung:** Version (0.4.42), Gerätemodell wie in der App, Firmware falls bekannt, Schritte, erwartetes gegenüber beobachtetem Verhalten, Uhrzeit und die geschwärzte Diagnosedatei. Keine Seriennummern, Geräte- oder Haus-IDs, Stream-URLs, Tokens oder Adressen posten.

</details>

## [0.4.42-beta.18] - 2026-12-11

### English

- **Fix:** A WebRTC connection that starts while the entry unloads no longer leaves an MQTT client running. The closed state is checked again after each await and before the client is stored.
- **Fix:** A rejected request signature (`sign invalid`, Tuya codes 1004/1005) on a read is retried once with a fresh token and timestamp. Writes are never retried, so a command cannot run twice. A second rejection still needs reauthentication.
- **Fix:** An HTTP 200 answer to the HLS playlist request that is not a playlist (for example a plain error text such as "session not found") counts as a failed fetch and triggers one fresh stream allocation.
- **Unchanged:** No entity, entity ID, unique ID, device identifier or write path changes.
- **Not live-verified:** These fixes are covered by tests and CI. They are not yet confirmed on a live device. The black picture of battery cameras (issue #20) is unchanged.

<details>
<summary>Deutsch</summary>

- **Fehlerbehebung:** Eine WebRTC-Verbindung, die beim Entladen des Eintrags startet, lässt keinen MQTT-Client mehr laufen. Der Schließzustand wird nach jedem Warten und vor dem Speichern des Clients erneut geprüft.
- **Fehlerbehebung:** Eine abgelehnte Anfrage-Signatur (`sign invalid`, Tuya-Codes 1004/1005) bei einem Lesezugriff wird einmal mit frischem Token und Zeitstempel wiederholt. Schreibzugriffe werden nie wiederholt, daher kann ein Befehl nicht zweimal laufen. Eine zweite Ablehnung verlangt weiterhin eine Neuanmeldung.
- **Fehlerbehebung:** Eine HTTP-200-Antwort auf die HLS-Playlist-Anfrage, die keine Playlist ist (zum Beispiel ein einfacher Fehlertext wie „session not found“), zählt als fehlgeschlagener Abruf und löst eine frische Stream-Allokation aus.
- **Unverändert:** Keine Entität, Entity-ID, Unique-ID, Geräte-Identifier oder Schreibpfad ändert sich.
- **Nicht live geprüft:** Diese Korrekturen sind durch Tests und CI belegt. Auf einem echten Gerät sind sie noch nicht bestätigt. Das schwarze Bild der Akku-Kameras (Issue #20) bleibt unverändert.

</details>

## [0.4.42-beta.17] - 2026-12-11

### English

- **New:** A diagnostic `connectivity` binary sensor per device. It reports whether the Tuya cloud currently lists the device as online and stays available while the device is offline, so the history shows when a device dropped out. It is additive: existing entities, entity IDs, unique IDs and names are unchanged. It is most useful for battery cameras and door viewers that sleep between events.
- **Verified:** On Home Assistant 2026.12 with `0.4.42-beta.16`, the system log no longer contains the `DeviceInfo` deprecation warning for this integration. The two changes from beta.16 (keyword `sw_version`, community templates) were installed and a restart completed.

<details>
<summary>Deutsch</summary>

- **Neu:** Pro Gerät ein diagnostischer `Verbindung`-Binärsensor. Er zeigt, ob die Tuya-Cloud das Gerät gerade als online führt, und bleibt verfügbar, während das Gerät offline ist; so ist im Verlauf sichtbar, wann ein Gerät ausfiel. Die Ergänzung ist additiv: bestehende Entitäten, Entity-IDs, Unique-IDs und Namen bleiben gleich. Am nützlichsten ist er für Akku-Kameras und Türspione, die zwischen Ereignissen schlafen.
- **Belegt:** Auf Home Assistant 2026.12 mit `0.4.42-beta.16` enthält das Systemlog die `DeviceInfo`-Warnung dieser Integration nicht mehr. Die beiden Änderungen aus beta.16 (Schlüsselwort-`sw_version`, Community-Vorlagen) wurden installiert und ein Neustart abgeschlossen.

</details>

## [0.4.42-beta.16] - 2026-12-11

### English

- **Fix:** The firmware version (`sw_version`) is passed to the Home Assistant device info as a keyword argument instead of a dict-style assignment. Home Assistant 2026.12 provides `DeviceInfo` as a dataclass; dict-style access is deprecated there and stops working in 2027.12. Device identifiers, name and model stay the same, and so does the firmware value. All entities are unchanged.
- **Community:** Issue forms and a pull request template under `.github/` ask for version, diagnostics and reproduction steps, and remind reporters not to post serial numbers, stream URLs or tokens.
- **Unchanged:** No entity, entity ID, unique ID, device identifier or write path changes. Existing entities keep their names and IDs.

<details>
<summary>Deutsch</summary>

- **Fehlerbehebung:** Die Firmware-Version (`sw_version`) wird der Home-Assistant-Geräteinfo jetzt als Schlüsselwort-Argument übergeben statt per Dictionary-Zuweisung. Home Assistant 2026.12 liefert `DeviceInfo` als Dataclass; die Dictionary-Schreibweise ist dort veraltet und entfällt in 2027.12. Geräte-Identifier, Name und Modell bleiben gleich, ebenso der Firmware-Wert. Alle Entitäten bleiben unverändert.
- **Community:** Issue-Formulare und eine Pull-Request-Vorlage unter `.github/` fragen Version, Diagnose und Reproduktionsschritte ab und erinnern daran, keine Seriennummern, Stream-URLs oder Tokens zu posten.
- **Unverändert:** Keine Entität, Entity-ID, Unique-ID, Device-Identifier oder Schreibpfad ändert sich. Bestehende Entitäten behalten ihre Namen und IDs.

</details>

## [0.4.42-beta.15] - 2026-12-07

### English

- **New:** Doorbell picture event `Doorbell picture` for door viewers whose shadow reports `doorbell_pic`. It fires when a new picture appears. A re-signed picture URL does not fire again. Not verified live yet: it needs a real doorbell picture.
- **New:** When a battery device is asleep, the log says that the command takes effect on wake-up. The cloud accepts the command in that case, so the switch does not change until the device wakes.
- **Correction:** The official watermark switch uses the same datapoint as our `basic_osd` switch, so it is not a gap. Issue #38 listed it as one; that is corrected there.
- **Unchanged:** All existing entities keep their names and IDs.

<details>
<summary>Deutsch</summary>

- **Neu:** Ereignis `Klingelbild` für Türspione, deren Shadow `doorbell_pic` meldet. Es löst aus, wenn ein neues Bild erscheint. Eine neu signierte Bild-URL löst nicht erneut aus. Noch nicht live geprüft: dafür braucht es ein echtes Klingelbild.
- **Neu:** Ist ein Akku-Gerät im Schlafmodus, meldet das Log, dass der Befehl beim Aufwachen wirkt. Die Cloud nimmt den Befehl in diesem Fall an, der Schalter ändert sich aber erst, wenn das Gerät aufwacht.
- **Korrektur:** Der offizielle Wasserzeichen-Schalter nutzt denselben Datenpunkt wie unser Schalter `basic_osd`, es fehlt also nichts. Issue #38 hat das als Lücke aufgeführt; das ist dort korrigiert.
- **Unverändert:** Alle bestehenden Entitäten behalten Namen und IDs.

</details>

## [0.4.42-beta.14] - 2026-12-06

### English

- **Fix:** The alarm event entity no longer fires on every poll. It reads the shadow value and identifies an alarm by its command, type and image path. In a live check on 0.4.42-beta.13 the digest did not change over about 20 minutes, and the last event matched the cloud time of the shadow property.
- **Not fully explained:** Why 0.4.42-beta.11 still fired repeatedly is not established. The diagnostic traces of 0.4.42-beta.13 showed no change during the check. Please report repeated events with the version number.
- **Removed:** The temporary diagnostic trace of 0.4.42-beta.13.

<details>
<summary>Deutsch</summary>

- **Fehlerbehebung:** Die Alarm-Ereignis-Entität löst nicht mehr bei jeder Abfrage aus. Sie liest den Shadow-Wert und erkennt einen Alarm über Befehl, Typ und Bildpfad. In einer Live-Prüfung mit 0.4.42-beta.13 änderte sich der Digest etwa 20 Minuten lang nicht, und das letzte Ereignis stimmte mit der Cloud-Zeit der Shadow-Eigenschaft überein.
- **Nicht vollständig erklärt:** Warum 0.4.42-beta.11 weiter wiederholt ausgelöst hat, ist nicht geklärt. Die Diagnose-Traces von 0.4.42-beta.13 zeigten während der Prüfung keine Änderung. Wiederholte Ereignisse bitte mit der Versionsnummer melden.
- **Entfernt:** Der vorübergehende Diagnose-Trace aus 0.4.42-beta.13.

</details>

## [0.4.42-beta.13] - 2026-12-06

### English

- **Diagnostic:** The alarm event entity writes a warning-level trace when its digest changes, with short digest prefixes and the cloud timestamp of the shadow property. No payload is logged. This build is temporary and is needed to find the cause of the repeated events that 0.4.42-beta.11 and 0.4.42-beta.12 still show. It changes no reported value.

<details>
<summary>Deutsch</summary>

- **Diagnose:** Die Alarm-Ereignis-Entität schreibt eine Warnung ins Log, wenn sich ihr Digest ändert, mit kurzen Digest-Präfixen und dem Cloud-Zeitstempel der Shadow-Eigenschaft. Keine Nutzlast wird protokolliert. Dieser Build ist vorübergehend und dient dazu, die Ursache der wiederholten Ereignisse zu finden, die 0.4.42-beta.11 und 0.4.42-beta.12 noch zeigen. Er ändert keinen gemeldeten Wert.

</details>

## [0.4.42-beta.12] - 2026-12-06

### English

- **Diagnostic:** The alarm event entity logs its state transitions at debug level, with short digest prefixes only and no payload. This build is for finding the cause of the repeated events that 0.4.42-beta.11 still shows. It contains no change to what is reported.

<details>
<summary>Deutsch</summary>

- **Diagnose:** Die Alarm-Ereignis-Entität protokolliert ihre Zustandswechsel auf Debug-Ebene, nur mit kurzen Digest-Präfixen und ohne Nutzlast. Dieser Build dient dazu, die Ursache der wiederholten Ereignisse zu finden, die 0.4.42-beta.11 noch zeigt. Er ändert nichts an den gemeldeten Werten.

</details>

## [0.4.42-beta.11] - 2026-12-06

### English

- **Fix:** The alarm event entity still fired repeatedly after 0.4.42-beta.10, which had claimed to fix it. The status payload stores each image encrypted with a fresh IV on every read, so the same image looked new on every poll. The alarm entity now reads the shadow value, where the image paths are stable, and identifies an alarm by its command, type and image path. Entries without a stable path add nothing to the identity. The entity is created only for devices whose shadow reports the alarm.

<details>
<summary>Deutsch</summary>

- **Fehlerbehebung:** Die Alarm-Ereignis-Entität hat nach 0.4.42-beta.10 weiter wiederholt ausgelöst, obwohl dieses Release den Fehler behoben haben sollte. Die Statusnutzlast speichert jedes Bild verschlüsselt mit einem bei jedem Lesen neuen IV; dasselbe Bild wirkte deshalb bei jeder Abfrage neu. Die Alarm-Entität liest jetzt den Shadow-Wert, dort sind die Bildpfade stabil, und erkennt einen Alarm über Befehl, Typ und Bildpfad. Einträge ohne stabilen Pfad tragen nichts zur Identität bei. Die Entität entsteht nur für Geräte, deren Shadow den Alarm meldet.

</details>

## [0.4.42-beta.10] - 2026-12-06

### English

- **Fix:** The alarm event entity fired repeatedly without a detection. Tuya signs the image URL anew on every read, and the entity treated each new signature as a new detection. Events are now identified by the image path, so a re-signed URL is not a new event. This also affects 0.4.42-beta.8 and 0.4.42-beta.9, which fired about every 30 to 40 seconds.

<details>
<summary>Deutsch</summary>

- **Fehlerbehebung:** Die Alarm-Ereignis-Entität hat ohne Erkennung wiederholt ausgelöst. Tuya stellt die Bild-URL bei jedem Lesen neu signiert aus, und die Entität hat jede neue Signatur als neue Erkennung gewertet. Ereignisse werden jetzt über den Bildpfad erkannt, eine neu signierte URL ist kein neues Ereignis. Betroffen waren auch 0.4.42-beta.8 und 0.4.42-beta.9; dort feuerte die Entität etwa alle 30 bis 40 Sekunden.

</details>

## [0.4.42-beta.9] - 2026-12-06

### English

- **New:** The alarm event entity (renamed from `Person detection` to `Alarm`) also reports the door viewer's doorbell message (`cmd: ipc_doorbell`) as event type `doorbell_message`. Before, a doorbell picture produced no event.
- **Changed:** The event type for a doorbell payload is named after the message it carries, not after a press, because the payload does not prove a press. No release contained the earlier name.

<details>
<summary>Deutsch</summary>

- **Neu:** Die Alarm-Ereignis-Entität (zuvor `Personenerkennung`, jetzt `Alarm`) meldet auch die Klingelnachricht des Türspions (`cmd: ipc_doorbell`) als Ereignistyp `doorbell_message`. Zuvor erzeugte ein Klingelbild kein Ereignis.
- **Geändert:** Der Ereignistyp für eine Klingelnachricht heißt nach der Nachricht, die sie trägt, nicht nach einem Tastendruck, denn die Nutzlast belegt keinen Tastendruck. Kein Release enthielt den früheren Namen.

</details>

## [0.4.42-beta.8] - 2026-12-06

### English

- **Efficiency:** Legacy functions and specifications that the cloud reports as unsupported are no longer requested on every status refresh. They are retried after one hour. Devices that work keep their data; nothing is removed.
- **Security:** The local HLS proxy refuses single-label host names such as `http://nas/...`. Those names resolve only through the local search domain. Public Tuya stream hosts are unchanged. `SECURITY.md` describes this precisely.
- **New:** Event entity `Person detection` for devices that report `alarm_message`. It fires `human_detected` when the device reports a human detection (`cmd: ipc_human`). The first value after start only sets a baseline, so a restart does not replay the last detection. Existing entities are unchanged.
- **Changed:** `add_ele` (energy) is a plain measurement in kWh instead of a `total_increasing` counter. The value is unchanged. Long-term statistics no longer read each change as a meter reading, so the history of this entity ends at the upgrade. The shadow energy sensors are unchanged.

<details>
<summary>Deutsch</summary>

- **Effizienz:** Legacy-Funktionen und -Spezifikationen, die die Cloud als nicht unterstützt meldet, werden nicht mehr bei jeder Statusaktualisierung angefragt, sondern nach einer Stunde erneut. Funktionierende Geräte behalten ihre Daten; nichts wird entfernt.
- **Sicherheit:** Der lokale HLS-Proxy lehnt Hostnamen ohne Punkt ab, etwa `http://nas/...`. Solche Namen werden nur über die lokale Suchdomäne aufgelöst. Öffentliche Tuya-Stream-Hosts sind unverändert. `SECURITY.md` beschreibt das genau.
- **Neu:** Ereignis-Entität `Personenerkennung` für Geräte, die `alarm_message` melden. Sie löst `human_detected` aus, wenn das Gerät eine Personenerkennung meldet (`cmd: ipc_human`). Der erste Wert nach dem Start setzt nur die Basis, ein Neustart wiederholt also nicht die letzte Erkennung. Bestehende Entitäten bleiben unverändert.
- **Geändert:** `add_ele` (Energie) ist jetzt eine einfache Messung in kWh statt eines `total_increasing`-Zählers. Der Wert bleibt gleich. Die Langzeitstatistik liest nicht mehr jede Änderung als Zählerstand, daher endet die Historie dieser Entität mit dem Update. Die Energiesensoren aus dem Shadow bleiben unverändert.

</details>

## [0.4.42-beta.7] - 2026-12-06

### English

- **Note:** This pre-release consolidates the 0.4.42 beta series (beta.1 to beta.6) in `main`. The individual fixes are described in their own entries below.
- **Docs:** The README is now available in English (primary), German, French and Spanish (`README.de.md`, `README.fr.md`, `README.es.md`). The embedded German section was removed from `README.md`; `README.de.md` is the German version.
- **Fix:** Timestamp rebasing used a strict AES decrypt and encrypt. Tuya segments whose length is not a multiple of 16 bytes were passed through without rebasing, which left a timeline jump at that boundary. The rebase path now uses the tail-tolerant helpers that the rest of the proxy already uses. A regression test covers a three-packet segment.
- **Docs:** README, known limits and troubleshooting describe the open battery-camera case and how to report it.
- **Known limitation:** For at least one battery camera model the Tuya cloud HLS source returns black frames (measured brightness about 0.4 of 255), while the vendor app shows a picture through a peer-to-peer channel that the cloud API does not expose. The vendor has been asked about firmware and licence requirements. On such a model the stream pipeline is stable, but the picture stays black.
- **Verification:** 453 tests, `ruff check`, `ruff format --check`, HACS, Hassfest and CodeQL pass. Live check on Home Assistant: no timestamp jumps, playlist reloads or packet errors in the pipeline; the affected model shows a black picture.

<details>
<summary>Deutsch</summary>

- **Hinweis:** Dieses Pre-Release fasst die Beta-Reihe 0.4.42 (beta.1 bis beta.6) in `main` zusammen. Die einzelnen Korrekturen stehen in ihren eigenen Einträgen weiter unten.
- **Doku:** Die README ist jetzt auf Englisch (Hauptfassung), Deutsch, Französisch und Spanisch verfügbar (`README.de.md`, `README.fr.md`, `README.es.md`). Der eingebettete deutsche Abschnitt wurde aus `README.md` entfernt; `README.de.md` ist die deutsche Fassung.
- **Fix:** Die Zeitstempel-Korrektur nutzte eine strikte AES-Entschlüsselung und -Verschlüsselung. Tuya-Segmente, deren Länge kein Vielfaches von 16 Byte ist, wurden unverändert durchgereicht, ohne umgeschrieben zu werden. Dadurch blieb an dieser Grenze ein Zeitsprung. Der Rebase-Pfad nutzt jetzt die Helfer mit Rest-Toleranz, die der übrige Proxy bereits nutzt. Ein Regressionstest deckt ein Segment mit drei Paketen ab.
- **Doku:** README, bekannte Grenzen und Fehlersuche beschreiben den offenen Akku-Kamera-Fall und wie man ihn meldet.
- **Bekannte Grenze:** Bei mindestens einem Akku-Kamera-Modell liefert die Tuya-Cloud-HLS-Quelle schwarze Frames (gemessene Helligkeit rund 0,4 von 255), während die Hersteller-App über einen Peer-to-Peer-Kanal ein Bild zeigt, den die Cloud-API nicht bereitstellt. Der Hersteller wurde zu Firmware und Lizenzbedingungen gefragt. Bei diesem Modell ist die Streampipeline stabil, das Bild bleibt aber schwarz.
- **Prüfung:** 453 Tests, `ruff check`, `ruff format --check`, HACS, Hassfest und CodeQL laufen grün. Live-Prüfung auf Home Assistant: keine Zeitstempelsprünge, Playlist-Reloads oder Paketfehler in der Pipeline; das betroffene Modell zeigt ein schwarzes Bild.

</details>

## [0.4.42-beta.6] - 2026-12-05

### English

- **Cause:** The timeline rebase added one frame twice at every segment boundary and used a 25 fps frame length (3600 ticks) for Tuya's 29.97 fps stream. Measured in Home Assistant's own HLS output: a 4197-tick (about 46 ms) gap in the fMP4 `tfdt` timeline at every 2 s segment boundary. The player receives this as a timeline discontinuity on every segment, and its decoder restarts about every two seconds.
- **Fix:** The frame length is 3003 ticks (29.97 fps), and the next DTS is advanced by exactly one frame.
- **Risk:** Only the DTS timeline of battery HLS cameras changes; segment bytes, keys and audio removal are unchanged. A camera with a different frame rate would need its own frame length.
- **Result:** The existing continuity test now asserts the exact frame step; the full suite passes (453 tests), `ruff check` and `ruff format --check` are clean. Live validation on Home Assistant follows in this release.

<details>
<summary>Deutsch</summary>

- **Ursache:** Die Zeitachsen-Korrektur hat an jeder Segmentgrenze einen Frame doppelt addiert und für den 29,97-fps-Stream von Tuya eine Framelänge von 25 fps (3600 Ticks) verwendet. In der eigenen HLS-Ausgabe von Home Assistant gemessen: An jeder 2-Sekunden-Segmentgrenze eine Lücke von 4197 Ticks (rund 46 ms) in der fMP4-`tfdt`-Zeitachse. Der Player erhält das bei jedem Segment als Zeitachsen-Diskontinuität, der Decoder startet etwa alle zwei Sekunden neu.
- **Lösung:** Die Framelänge ist 3003 Ticks (29,97 fps), und der nächste DTS-Wert rückt genau um einen Frame vor.
- **Risiko:** Nur die DTS-Zeitachse der HLS-Akku-Kameras ändert sich; Segmentbytes, Schlüssel und Audio-Entfernung bleiben unverändert. Eine Kamera mit anderer Bildrate bräuchte eine eigene Framelänge.
- **Ergebnis:** Der bestehende Kontinuitätstest prüft jetzt den exakten Frame-Schritt; die vollständige Suite läuft grün (453 Tests), `ruff check` und `ruff format --check` sind sauber. Die Live-Prüfung auf Home Assistant folgt in diesem Release.

</details>

## [0.4.42-beta.5] - 2026-12-05

### English

- **Cause:** Battery cameras stream HLS only. Home Assistant's go2rtc WebRTC provider was still attached to them, so the frontend was offered WebRTC first. go2rtc cannot answer WebRTC for this HLS source: a live probe received an error event within 0.2 s, while the mains pan/tilt camera receives an answer within 0.3 s. The frontend does not fall back and keeps the loading animation.
- **Fix:** Battery cameras with HLS as their source no longer keep a go2rtc WebRTC provider. The frontend therefore advertises HLS only and uses the HLS stream that was verified to be playable.
- **Risk:** Battery cameras lose the (non-working) go2rtc WebRTC path. Mains cameras and the optional native WebRTC are unchanged.
- **Result:** Two regression tests; the full suite passes apart from the existing timing-sensitive shadow test. Live validation on Home Assistant follows in this release.

<details>
<summary>Deutsch</summary>

- **Ursache:** Akku-Kameras streamen nur per HLS. An ihnen hing trotzdem der WebRTC-Provider von go2rtc in Home Assistant, daher bot das Frontend zuerst WebRTC an. go2rtc kann für diese HLS-Quelle kein WebRTC beantworten: Ein Live-Test erhielt innerhalb von 0,2 s ein Fehler-Event, während die netzbetriebene Pan/Tilt-Kamera innerhalb von 0,3 s eine Answer erhält. Das Frontend fällt nicht zurück und bleibt bei der Ladeanimation.
- **Lösung:** Akku-Kameras mit HLS-Quelle behalten keinen go2rtc-WebRTC-Provider mehr. Das Frontend bietet deshalb nur HLS an und nutzt den HLS-Stream, dessen Abspielbarkeit verifiziert wurde.
- **Risiko:** Akku-Kameras verlieren den (nicht funktionierenden) go2rtc-WebRTC-Pfad. Netzbetriebene Kameras und das optionale native WebRTC bleiben unverändert.
- **Ergebnis:** Zwei Regressionstests; die vollständige Suite läuft bis auf den bestehenden zeitabhängigen Shadow-Test grün. Die Live-Prüfung auf Home Assistant folgt in diesem Release.

</details>

## [0.4.42-beta.4] - 2026-12-05

### English

- **Cause under test:** For battery cameras the integration enables Home Assistant's stream preload. HA then opens an additional upstream session to the same source, while the battery device serves one short session at a time. This is a hypothesis for the video stall, not yet confirmed.
- **Change:** Battery (HLS) cameras set `preload_stream` to off; mains-powered cameras keep it on.
- **Risk:** Stream start for battery cameras may take slightly longer. The preload was added against a hang in Home Assistant's stop path; if that hang returns, this change is the first thing to revert.
- **Result:** Two tests cover the preference for both camera types. The full suite passes apart from the existing timing-sensitive shadow test.

<details>
<summary>Deutsch</summary>

- **Zu prüfende Ursache:** Bei Akku-Kameras aktiviert die Integration das Stream-Vorladen von Home Assistant. HA öffnet dann eine zusätzliche Upstream-Session zur selben Quelle, während das Akku-Gerät jeweils nur eine kurze Session bedient. Das ist eine Hypothese für den Videostillstand, noch nicht bestätigt.
- **Änderung:** Bei Akku-Kameras (HLS) wird `preload_stream` ausgeschaltet; netzbetriebene Kameras behalten es.
- **Risiko:** Der Streamstart bei Akku-Kameras kann etwas länger dauern. Das Vorladen wurde gegen einen Hänger im Stop-Pfad von Home Assistant eingeführt; kehrt dieser Hänger zurück, ist diese Änderung als Erstes zurückzunehmen.
- **Ergebnis:** Zwei Tests decken die Einstellung für beide Kameratypen ab. Die vollständige Suite läuft bis auf den bestehenden zeitabhängigen Shadow-Test grün.

</details>

## [0.4.42-beta.3] - 2026-12-05

### English

- **Cause:** The local playlist emitted `#EXT-X-DISCONTINUITY-SEQUENCE` from the allocation generation. Generations advance on renewals that add no segment, and a session boundary did not always carry a `#EXT-X-DISCONTINUITY` tag. Live measurement: at a session boundary the window showed no tag and the sequence stayed at 0 while the first segment of the previous session had already left the window. Clients cannot align the timeline reliably in that state (RFC 8216).
- **Fix:** The proxy counts the discontinuity tags that leave the window and publishes that count. Every session boundary within the window gets its own tag.
- **Risk:** Only the playlist tags change. Segment bytes, timestamps, keys and audio removal are unchanged. One existing test asserted the old constant 0; it now asserts the RFC-conform value.
- **Result:** One new regression test and the adjusted sliding-window test. The full suite passes (451 tests), `ruff check` and `ruff format --check` are clean. A live playlist check shows the tag at the session boundary and the counter at 1 after the old session leaves the window.

<details>
<summary>Deutsch</summary>

- **Ursache:** Die lokale Playlist hat `#EXT-X-DISCONTINUITY-SEQUENCE` aus der Allokationsgeneration abgeleitet. Generationen zählen auch Erneuerungen ohne neues Segment mit, und ein Sessionwechsel trug nicht immer ein `#EXT-X-DISCONTINUITY`-Tag. Live gemessen: Am Sessionwechsel fehlte das Tag im Fenster, und die Sequenz blieb bei 0, obwohl das erste Segment der vorigen Session das Fenster bereits verlassen hatte. Ein Client kann die Zeitachse in diesem Zustand nicht zuverlässig abgleichen (RFC 8216).
- **Lösung:** Der Proxy zählt die DISCONTINUITY-Tags, die das Fenster verlassen, und veröffentlicht diesen Zähler. Jeder Sessionwechsel im Fenster bekommt sein eigenes Tag.
- **Risiko:** Nur die Playlist-Tags ändern sich. Segmentbytes, Zeitstempel, Schlüssel und Audio-Entfernung bleiben unverändert. Ein bestehender Test hat die alte Konstante 0 erwartet; er erwartet jetzt den RFC-konformen Wert.
- **Ergebnis:** Ein neuer Regressionstest und der angepasste Sliding-Window-Test. Die vollständige Suite läuft grün (451 Tests), `ruff check` und `ruff format --check` sind sauber. Eine Live-Prüfung der Playlist zeigt das Tag am Sessionwechsel und den Zähler auf 1, nachdem die alte Session das Fenster verlassen hat.

</details>

## [0.4.42-beta.2] - 2026-12-05

### English

- **Cause:** The HLS proxy treated a live playlist as frozen after 2 seconds without a new segment. Tuya publishes a new 2-second segment only every few seconds, so on almost every playlist poll the proxy requested a new Tuya session. Each new session restarted the window with its first two segments. Measured live against the door viewer: one new allocation per poll, while a single session delivers about 30 seconds of media.
- **Fix:** The stale timeout is 8 seconds, so a session is renewed only after several segment durations without progress, or when its allocation expires.
- **Risk:** A frozen session is renewed up to 6 seconds later than before. Playback progress, key handling and audio removal are unchanged.
- **Result:** One regression test; it fails with the old 2-second timeout and passes now. The full suite passes, and `ruff check` and `ruff format --check` are clean.

<details>
<summary>Deutsch</summary>

- **Ursache:** Der HLS-Proxy hat eine Live-Playlist nach 2 Sekunden ohne neues Segment als eingefroren betrachtet. Tuya liefert nur alle paar Sekunden ein neues 2-Sekunden-Segment, daher hat der Proxy bei fast jeder Playlist-Abfrage eine neue Tuya-Session angefordert. Jede neue Session hat das Fenster mit ihren ersten zwei Segmenten neu begonnen. Live am Türspion gemessen: eine neue Allokation pro Abfrage, während eine einzelne Session etwa 30 Sekunden Medien liefert.
- **Lösung:** Der Stale-Timeout beträgt 8 Sekunden. Eine Session wird erst nach mehreren Segmentdauern ohne Fortschritt oder bei Ablauf der Allokation erneuert.
- **Risiko:** Eine eingefrorene Session wird bis zu 6 Sekunden später erneuert als bisher. Wiedergabefortschritt, Schlüsselbehandlung und Audio-Entfernung bleiben unverändert.
- **Ergebnis:** Ein Regressionstest; er schlägt mit dem alten 2-Sekunden-Timeout fehl und besteht jetzt. Die vollständige Suite läuft grün, `ruff check` und `ruff format --check` sind sauber.

</details>

## [0.4.42-beta.1] - 2026-12-05

### English

- **Cause:** Tuya muxes every HLS segment on its own and restarts the MPEG-TS continuity counters at 0. FFmpeg marks the last PES packet before each jump as corrupt, so one frame is lost at every segment boundary. The live "Packet corrupt" messages of the door viewer's stream worker match this pattern.
- **Fix:** The proxy now continues each PID's continuity counter from the preceding segment of the same window (`continue_counters` in `hls_ts.py`, stored per segment as `cc_end`). Packets without payload and null packets are unchanged; a PID without a known predecessor keeps its original counters.
- **Risk:** Only the continuity counter bits of payload packets change. Timestamps, encryption and audio removal are unchanged. This beta is meant to show whether the counter fix alone is enough for stable video on the door viewer; the root cause of the remaining playback stall is not yet confirmed.
- **Result:** Five new unit tests; the full suite passes, and `ruff check` and `ruff format --check` are clean.

<details>
<summary>Deutsch</summary>

- **Ursache:** Tuya muxt jedes HLS-Segment eigenständig und setzt die MPEG-TS-Continuity-Counter bei 0 zurück. FFmpeg markiert das letzte PES-Paket vor jedem Sprung als korrupt, dadurch geht an jeder Segmentgrenze ein Frame verloren. Die Meldungen „Packet corrupt“ des Stream-Workers beim Türspion passen zu diesem Muster.
- **Lösung:** Der Proxy setzt den Continuity-Counter jedes PIDs ab dem vorangehenden Segment desselben Fensters fort (`continue_counters` in `hls_ts.py`, je Segment als `cc_end` gespeichert). Pakete ohne Payload und Null-Pakete bleiben unverändert; ein PID ohne bekannten Vorgänger behält seine ursprünglichen Counter.
- **Risiko:** Nur die Continuity-Counter-Bits von Payload-Paketen ändern sich. Zeitstempel, Verschlüsselung und Audio-Entfernung bleiben unverändert. Dieses Beta soll zeigen, ob die Counter-Korrektur allein für stabiles Video am Türspion reicht; die Ursache des verbleibenden Wiedergabe-Stillstands ist noch nicht bestätigt.
- **Ergebnis:** Fünf neue Unit-Tests; die vollständige Suite läuft grün, `ruff check` und `ruff format --check` sind sauber.

</details>

## [0.4.41] - 2026-12-04

### English

- **Cause:** Two edge cases remained after 0.4.40: enum sensors returned `None` for numeric shadow codes because the value was compared with the declared option strings before it was converted, so the entity showed no state; and the WebRTC MQTT setup iterated `source_topic` without checking its type, so a list or string raised `AttributeError` out of the setup.
- **Fix:** An enum sensor now returns the string form of the value and validates it against the declared options (“300” is reported when “300” is an option). The WebRTC setup reads `source_topic` only when it is a dictionary, matching the other guards in the same path.
- **Risk:** Only enum shadow sensors whose declared options are numeric strings change from “no state” to their correct option string; devices without an enum specification keep the previous behaviour. The WebRTC change only prevents a crash and does not alter a valid configuration.
- **Fix (CodeQL):** The cycle between `coordinator` and `charge_controller` is removed; the controller now depends on a small protocol instead of importing the coordinator. The unused `DataUpdateCoordinator` import is made an explicit base alias, and the two redundant `code` attribute overrides are dropped because the base exception already stores it. Behaviour is unchanged.
- **Result:** Two new regression tests (numeric enum option, non-dict `source_topic`); the full suite (444 passed), `ruff check`, `ruff format --check` and `git diff --check` are green. No entity IDs, unique IDs, device identifiers or write paths change.

<details>
<summary>Deutsch</summary>

- **Ursache:** Nach 0.4.40 blieben zwei Randfälle: Enum-Sensoren lieferten für numerische Shadow-Codes `None`, weil der Wert vor der Umwandlung mit den deklarierten Options-Strings verglichen wurde, sodass die Entität keinen Zustand zeigte; und das WebRTC-MQTT-Setup iterierte `source_topic`, ohne den Typ zu prüfen, sodass eine Liste oder ein String einen `AttributeError` aus dem Setup warf.
- **Lösung:** Ein Enum-Sensor liefert jetzt die Stringform des Werts und validiert sie gegen die deklarierten Optionen („300“ wird gemeldet, wenn „300“ eine Option ist). Das WebRTC-Setup liest `source_topic` nur noch, wenn es ein Dictionary ist, passend zu den übrigen Prüfungen im selben Pfad.
- **Risiko:** Nur Enum-Shadow-Sensoren, deren deklarierte Optionen numerische Strings sind, wechseln von „kein Zustand“ auf ihren korrekten Options-String; Geräte ohne Enum-Spezifikation behalten das bisherige Verhalten. Die WebRTC-Änderung verhindert nur einen Absturz und ändert keine gültige Konfiguration.
- **Ergebnis:** Zwei neue Regressionstests (numerische Enum-Option, nicht-Dictionary-`source_topic`); die vollständige Testsuite, `ruff check`, `ruff format --check` und `git diff --check` sind grün. Entity-IDs, Unique-IDs, Device-Identifiers und Schreibpfade ändern sich nicht.

</details>

---

## [0.4.40] - 2026-12-04

### English

- **Cause:** Two API client gaps remained after 0.4.39: device discovery stopped silently when the 20-page safety cap was reached, and a Tuya response with an unexpected shape (for example `result: null` or a string where a list is expected) raised a raw `TypeError` instead of a clear API error, which could fail the whole poll.
- **Fix:** Discovery logs a fixed warning when the page cap truncates the associated-user or direct-project list (no cursors or IDs are logged). Status, functions, specifications and shadow responses with the wrong shape raise `TuyaApiError` ("… response is malformed"), so only the affected device is marked stale. An explicit `null` list is treated as empty.
- **Risk:** Only error handling changes. Valid responses are parsed exactly as before; malformed responses that previously crashed the poll now affect one device. No entities, entity IDs, unique IDs, device identifiers, write paths or the charger path change.
- **Result:** 441 tests pass (10 new regression tests for both pagination caps, malformed payloads and null lists). `ruff check`, `ruff format --check` and `git diff --check` are clean.

<details>
<summary>Deutsch</summary>

- **Ursache:** Nach 0.4.39 blieben zwei Lücken im API-Client: Die Geräte-Discovery brach bei der 20-Seiten-Schutzgrenze stillschweigend ab, und eine Tuya-Antwort mit unerwarteter Form (z. B. `result: null` oder ein String, wo eine Liste erwartet wird) löste einen rohen `TypeError` statt eines klaren API-Fehlers aus, der den gesamten Poll scheitern lassen konnte.
- **Lösung:** Die Discovery protokolliert bei Erreichen der Seitengrenze eine feste Warnung, wenn die Associated-User- oder Projektliste abgeschnitten wird (ohne Cursor oder IDs). Status-, Funktions-, Spezifikations- und Shadow-Antworten mit falscher Form lösen `TuyaApiError` („… response is malformed“) aus, sodass nur das betroffene Gerät als veraltet markiert wird. Eine explizite `null`-Liste gilt als leer.
- **Risiko:** Nur die Fehlerbehandlung ändert sich. Gültige Antworten werden wie bisher ausgewertet; fehlerhafte Antworten, die den Poll zuvor abbrachen, betreffen jetzt ein Gerät. Entitäten, Entity-IDs, Unique-IDs, Device-Identifiers, Schreibpfade und der Ladepfad ändern sich nicht.
- **Ergebnis:** 441 Tests grün (10 neue Regressionstests für beide Seitengrenzen, fehlerhafte Payloads und `null`-Listen). `ruff check`, `ruff format --check` und `git diff --check` sauber.

</details>

---

## [0.4.39] - 2026-12-03

### English

- **Cause:** Five API and entity edge cases remained after the 0.4.38 hardening: charge-current writes could start from stale shadow data, associated-user discovery could miss project-visible devices, concurrent expired-token responses could rotate the refresh token more than once, 429/5xx handling was incomplete, and camera stream fallback could retry unsuitable authorization/server errors.
- **Fix:** Charge commands now require fresh shadow data and a 120-second freshness window; `/v1.0/devices` is used as an additive direct-project fallback when associated-device discovery is empty or unavailable, with stable ID deduplication; refresh is single-flight and only retried once per request; HTTP 429 and 5xx are bounded and retried once; camera fallback tries the user/device stream endpoint only for unsupported/404 endpoint errors. Additive platform improvements also include read-only Boolean status sensors, spec-driven fan entities, validated integer range normalization for light/cover/climate, and climate fan/preset modes from real Enum specifications.
- **Risk:** The direct-project fallback can add devices in projects where only the direct endpoint exposes them; the existing associated-device path remains primary and identity fields stay unchanged. Fan and range entities use the reported specification and fall back to the previous behavior when no valid range exists. The wallbox write path remains limited to `x_charge_current`, now also guarded against stale shadow data.
- **Result:** 431 tests pass, including API fallback, refresh single-flight, 429/5xx, stale charger shadow, stream fallback, binary sensor, fan and spec-range regressions. `ruff check`, `ruff format --check` and `git diff --check` are clean. Existing entity IDs, unique IDs, device identifiers and write paths remain unchanged.

<details>
<summary>Deutsch</summary>

- **Ursache:** Nach der Härtung in 0.4.38 blieben fünf API- und Entitäten-Randfälle offen: Ladestrombefehle konnten aus veralteten Shadow-Daten entstehen, die Associated-User-Ermittlung konnte projekt-sichtbare Geräte verpassen, konkurrierende abgelaufene Token-Antworten konnten den Refresh mehrfach rotieren, 429/5xx waren unvollständig behandelt und der Kamera-Fallback konnte ungeeignete Berechtigungs-/Serverfehler erneut versuchen.
- **Lösung:** Ladestrombefehle verlangen jetzt einen frischen Shadow und ein 120-sekündiges Frischefenster; `/v1.0/devices` dient als zusätzlicher Projekt-Discovery-Fallback, wenn Associated-User-Ergebnisse leer oder nicht erreichbar sind, mit stabiler ID-Deduplizierung; Refresh ist gesperrt und wird pro Request höchstens einmal wiederholt; HTTP 429 und 5xx werden begrenzt einmalig wiederholt; der Kamera-Fallback versucht den User/Device-Endpunkt nur bei Unsupported-/404-Endpunktfehlern. Zusätzlich kommen rein lesende Boolean-Statussensoren, Spec-gesteuerte Ventilator-Entitäten, validierte Integer-Ranges für Licht/Rollo/Klima und Climate-Fan-/Preset-Modi aus echten Enum-Specs hinzu.
- **Risiko:** Der Projekt-Fallback kann Geräte in Projekten hinzufügen, in denen nur der direkte Endpunkt sie sieht; Associated-User bleibt primär, Identitätsfelder bleiben unverändert. Fan- und Range-Entitäten nutzen ausschließlich gemeldete Specifications und behalten bei fehlender validierter Range das bisherige Verhalten. Der Wallbox-Schreibpfad bleibt auf `x_charge_current` begrenzt und prüft jetzt zusätzlich die Shadow-Frische.
- **Ergebnis:** 431 Tests grün, einschließlich API-Fallback, Refresh-Einzelfluss, 429/5xx, stale Shadow, Stream-Fallback, Binärsensor, Fan und Spec-Ranges. `ruff check`, `ruff format --check` und `git diff --check` sauber. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Schreibpfade bleiben unverändert.

</details>

---

## [0.4.38] - 2026-12-02

### English

- **Cause:** The live API specification and existing client had defensive gaps despite the already strong authentication and paging implementation: invalid or expired project tokens could require a manual re-authentication, HTTP 429 lacked server-delay handling, `Retry-After` was not parsed, the associated-device pagination accepted only one response shape, and known device metadata was not refreshed consistently.
- **Fix:** Five additive API-specification quickwins: (1) token refresh uses `/v1.0/token/{refresh_token}` and rotates both tokens; (2) errno 1010/1011 and HTTP 401/403 perform one locked refresh and retry, then return authentication failures if refresh is unavailable; (3) HTTP 429 reads `Retry-After` as seconds or HTTP date and retries once with a bounded delay of at most 60 seconds; (4) associated-device pagination accepts both `result.devices[]` and `result.list[]` while preserving `last_row_key` cursors; (5) each successful device-list poll refreshes category, product ID/name, UID and owner metadata without changing the stable Tuya or integration device identity.
- **Risk:** A refresh token or server-provided retry delay may change the timing of the next API call; the implementation bounds waits, retries only once and preserves the existing entity IDs, unique IDs, device identifiers and all write paths. Existing read-only, camera, shadow and charge-control behavior is unchanged.
- **Result:** API and coordinator regression tests cover token rotation, expired-token retry, `Retry-After`, both device-list shapes and metadata refresh. Full verification is green on GitHub CI before release.

<details>
<summary>Deutsch</summary>

- **Ursache:** Trotz des vorhandenen sicheren Token- und Paging-Codes bestanden bei der API-Spezifikation Abweichungen: abgelaufene oder ungültige Projekt-Tokens konnten eine manuelle Reauthentifizierung erzwingen, HTTP 429 hatte keine verzögerungsbewusste Behandlung, `Retry-After` wurde nicht ausgewertet, die Geräte-Pagination kannte nur eine Response-Form und bekannte Geräte-Metadaten wurden nicht konsistent aktualisiert.
- **Lösung:** Fünf additive API-Spezifikations-Quickwins: (1) Die Token-Erneuerung nutzt `/v1.0/token/{refresh_token}` und rotiert Access- und Refresh-Token; (2) errno 1010/1011 sowie HTTP 401/403 lösen eine einmalige gesperrte Token-Erneuerung und einen Retry aus, danach erfolgt bei fehlendem Refresh-Token eine Authentifizierungsfehler-Rückmeldung; (3) HTTP 429 liest `Retry-After` als Sekunden oder HTTP-Datum und wiederholt genau einmal mit höchstens 60 Sekunden Verzögerung; (4) die verknüpfte Geräteliste akzeptiert sowohl `result.devices[]` als auch `result.list[]` und behält `last_row_key`-Cursor bei; (5) jeder erfolgreiche Geräte-List-Poll aktualisiert Kategorie, Produkt-ID/-Name, UID und Owner-ID, ohne stabile Tuya- oder Integrations-Identitäten zu ändern.
- **Risiko:** Ein Refresh-Token oder vom Server vorgeschlagener Retry-Abstand kann den nächsten API-Zeitpunkt verschieben; die Implementierung begrenzt Wartezeiten, wiederholt höchstens einmal und erhält Entity-IDs, Unique-IDs, Device-Identifiers und alle bestehenden Schreibpfade. Lesen, Kameras, Shadow-Daten und Ladestromsteuerung bleiben unverändert.
- **Ergebnis:** API- und Coordinator-Regressionsfälle decken Token-Rotation, abgelaufenen Token, `Retry-After`, beide Geräte-Listenformen und aktualisierte Metadaten ab. Die vollständige Verifikation läuft auf GitHub-CI vor der Veröffentlichung grün.

</details>

---

## [0.4.37] - 2026-12-01

### English

- **Cause:** The public documentation policy changed: English is now the primary, directly visible language and German follows as a selectable `<details>` block. This repository still used a German `README.md` plus `README.en.md` and separate `*.en.md` document pairs, so new visitors saw German first and marketplace readers could not switch language inline.
- **Fix:** `README.md` is now English with a collapsible German section, and `README.de.md` is the standalone German version. The four document pairs (`architektur`, `machbarkeit`, `api-testplan`, `xtend-feature-matrix`) follow the same pattern: `docs/<name>.md` is English and `docs/<name>.de.md` is German. `SECURITY.md` and every changelog entry were flipped to English-first with German details, and all internal links were updated. Historical release bodies are migrated in the same way without touching tags, commit history or release assets.
- **Risk:** Old bookmarks to `README.en.md` or to the former German `docs/<name>.md` paths may need updating; GitHub usually redirects renamed files, but raw links do not follow. This is a documentation-only release: no entities, entity IDs, unique IDs, device identifiers, write paths or automations change.
- **Result:** 413 tests passing, `ruff check`, `ruff format --check`, `git diff --check`, secret scan and local link/anchor check clean. Final gate approved. The release is followed by the HACS upgrade and the catalog pull request.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Die öffentliche Dokumentationsrichtlinie wurde geändert: Englisch ist nun die primäre, direkt sichtbare Sprache; Deutsch folgt als auswählbarer `<details>`-Block. Dieses Repository hatte weiterhin ein deutsches `README.md` plus `README.en.md` sowie getrennte `*.en.md`-Dokumentpaare, sodass neue Besucher Deutsch zuerst sahen und Marketplace-Lesende die Sprache nicht direkt umschalten konnten.
- **Lösung:** `README.md` ist jetzt englisch mit einklappbarem deutschen Abschnitt, `README.de.md` ist die eigenständige deutsche Fassung. Die vier Dokumentpaare (`architektur`, `machbarkeit`, `api-testplan`, `xtend-feature-matrix`) folgen demselben Muster: `docs/<name>.md` ist englisch, `docs/<name>.de.md` deutsch. `SECURITY.md` und alle Changelog-Einträge wurden auf Englisch zuerst mit deutschen Details umgestellt, alle internen Links aktualisiert. Historische Release-Beschreibungen werden ebenso migriert, ohne Tags, Commit-Historie oder Release-Artefakte zu verändern.
- **Risiko:** Alte Lesezeichen auf `README.en.md` oder die früheren deutschen Pfade `docs/<name>.md` müssen möglicherweise aktualisiert werden; GitHub leitet umbenannte Dateien meist weiter, Rohlinks folgen jedoch nicht. Dies ist ein reines Dokumentationsrelease: keine Entitäten, Entity-IDs, Unique-IDs, Device-Identifiers, Schreibpfade oder Automationen ändern sich.
- **Ergebnis:** 413 Tests grün, `ruff check`, `ruff format --check`, `git diff --check`, Geheimnis-Scan und lokale Link-/Ankerprüfung sauber. Das Final Gate hat zugestimmt. Danach folgen HACS-Upgrade und Katalog-PR.

</details>

---

## [0.4.36] - 2026-12-01

### English

- **Cause:** The user documentation had grown historically and was hard to navigate for new users: there was no clear decision aid comparing this integration with the official Tuya integration and Xtend Tuya, the Tuya Developer Platform steps were not described end to end, and the HACS/Marketplace presentation had several compliance gaps (missing manifest categories, ambiguous minimum version and unused release ZIP).
- **Fix:** The README pair (now `README.md` and `README.de.md`) is restructured: purpose, decision aid, factual comparison, DE/EN setup including cloud project, app-account linking and API authorisation, options, entities, security, troubleshooting and limits. `manifest.json` gets the three valid categories `hubs_protocols.smart_home_hubs`, `security_safety.cameras` and `energy.ev_charging`; the `paho-mqtt` requirement remains a Hassfest-compliant minimum version `paho-mqtt>=2.1.0`. `hacs.json` raises the minimum version to 2026.8.0 and enables `zip_release` with the verified asset `tuya_project_cloud.zip`. Historical documents are labelled as such, private paths are worded generically, and the Xtend matrix now covers the charge-current target and averaged controller.
- **Risk:** The higher minimum version prevents an upgrade on installations older than 2026.8; 0.4.35 remains usable there. `zip_release` changes the install source from the tag tarball to the already verified release ZIP. Besides documentation and metadata, `utils.py` extends redaction to location fields (latitude, longitude, `location`, `gps`, exact address keys) and gains a regression test; `ip_address` intentionally stays visible. No entities are added or removed, no changes to entity IDs, unique IDs, device identifiers, write paths or automations.
- **Result:** 413 tests passing, `ruff check`, `ruff format --check`, `git diff --check` and the secret scan clean. Final gate and publication follow the usual chain, then the HACS upgrade and catalog pull request.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Die Nutzerdokumentation war historisch gewachsen und für neue Nutzer schwer einzuordnen: Die Entscheidungshilfe gegenüber der offiziellen Tuya-Integration und Xtend Tuya fehlte, die Schritte in der Tuya Developer Platform waren nicht durchgängig beschrieben, und der HACS-/Marketplace-Auftritt hatte mehrere Konformitätslücken (fehlende Manifest-Kategorien, uneindeutige Mindestversion und nicht genutztes Release-ZIP).
- **Lösung:** Das README-Paar (jetzt `README.md` und `README.de.md`) ist neu aufgebaut: Zweck, Entscheidungshilfe, sachlicher Vergleich, DE/EN-Einrichtung inklusive Cloud-Projekt, App-Konto-Verknüpfung und API-Freischaltungen, Optionen, Entitäten, Sicherheit, Fehlersuche und Grenzen. `manifest.json` erhält die drei gültigen Kategorien `hubs_protocols.smart_home_hubs`, `security_safety.cameras` und `energy.ev_charging`; das `paho-mqtt`-Requirement bleibt als von Hassfest geforderte Mindestversion `paho-mqtt>=2.1.0` erhalten. `hacs.json` setzt die Mindestversion auf 2026.8.0 und aktiviert `zip_release` mit dem geprüften Asset `tuya_project_cloud.zip`. Die historischen Dokumente sind als solche gekennzeichnet, private Pfade sind generisch formuliert, und die Xtend-Matrix enthält jetzt Ladestrom-Ziel und gemittelte Regelung.
- **Risiko:** Die höhere Mindestversion verhindert ein Upgrade auf Installationen älter als 2026.8; dort bleibt 0.4.35 nutzbar. `zip_release` ändert die Installationsquelle vom Tag-Tarball auf das bereits geprüfte Release-ZIP. Neben Dokumentation und Metadata erweitert `utils.py` die Redaktion um Standortfelder (Breite, Länge, `location`, `gps`, Adressen als exakte Keys) und erhält einen Regressionstest; `ip_address` bleibt bewusst sichtbar. Es gibt keine neuen oder entfernten Entitäten, keine geänderten Entity-IDs, Unique-IDs, Device-Identifiers und keine Änderung an Schreibpfaden oder Automatisierungen.
- **Ergebnis:** 413 Tests grün, `ruff check`, `ruff format --check`, `git diff --check` und Geheimnis-Scan sauber. Final Gate und anschließende Veröffentlichung erfolgen in der üblichen Kette; danach HACS-Upgrade und Katalog-PR.

</details>

---

## [0.4.35] - 2026-12-01

### English

- **Cause:** A review from a security and UX point of view found gaps: the local HLS proxy fetched every URL of a Tuya playlist unchecked (redirects, internal addresses, unbounded response sizes), its responses carried only some security headers, the Access Secret was typed into a plain-text field, and pasted whitespace produced confusing signature errors. The forms did not explain their fields, newer entities had no icons of their own, and a wallbox sensor was called "Work state (raw value)".
- **Fix (eight improvements, nothing removed):** (1) **Upstream check:** the proxy only fetches http(s) addresses of public hosts (local names such as `localhost`, `.local`, `.lan` private, loopback, link-local and reserved IP addresses, including IPv4-mapped IPv6 and short, numeric or hex IPv4 forms such as `127.1`, `2130706433` or `0x7f.1`, are refused). (2) **Checked redirects:** at most three, every hop is checked again. (3) **Size limits:** playlist 2 MiB, key 4 KiB, segment 32 MiB. (4) **Security headers** on all proxy responses (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`). (5) **Credentials:** the Access Secret is a masked password field without autocomplete; pasted values are trimmed, and empty values or values containing whitespace never reach the cloud and show the new error "credentials_format". (6) **Help texts:** every field of setup, re-authentication and options has an explanation (DE/EN), including where to find the values in the Tuya console and what each option changes. (7) **Icons** for all newer entities (select, charge current target, averaged control, battery, fault code, room sensor, wallbox configuration). (8) **Clearer names:** "Work state (device text)" instead of "raw value", and a new `SECURITY.md` (DE/EN) with a reporting path, security model and recommendations.
- **Risk:** A Tuya service that serves segments from a host in a private address space or with names such as `.local`/`.lan` would no longer be fetched (not observed in live probes); segments over 32 MiB and playlists over 2 MiB are discarded (about 150 KB per segment is typical). Resolved DNS names are not re-checked. Password masking only changes the input, not the storage format. The changed texts and the new name affect display and translation, not entity IDs or unique IDs.
- **Result:** 412 tests passing (48 new: upstream check, redirects, size limits, headers, credential normalization, help texts, icons), `ruff` and secret scan clean. All functions are retained; existing entity IDs, unique IDs, device identifiers and automations unchanged.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Eine Prüfung aus Sicht von Sicherheit und UX fand Lücken: Der lokale HLS-Proxy rief jede URL einer Tuya-Playlist ohne Prüfung ab (Weiterleitungen, interne Adressen, unbegrenzte Antwortgrößen), seine Antworten trugen nur teilweise Sicherheits-Header, das Access Secret wurde im Klartext-Feld eingegeben und eingefügte Leerzeichen führten zu verwirrenden Signaturfehlern. Die Formulare erklärten ihre Felder nicht, neuere Entitäten hatten keine eigenen Icons, und ein Wallbox-Sensor hieß „Arbeitszustand (Rohwert)“.
- **Lösung (acht Verbesserungen, nichts entfernt):** (1) **Upstream-Prüfung:** Der Proxy ruft nur http(s)-Adressen öffentlicher Hosts ab (lokale Namen wie `localhost`, `.local`, `.lan` private, Loopback-, Link-Local- und reservierte IP-Adressen einschließlich IPv4-mapped-IPv6 sowie verkürzte, numerische oder hexadezimale IPv4-Schreibweisen wie `127.1`, `2130706433` oder `0x7f.1` werden verweigert). (2) **Geprüfte Weiterleitungen:** höchstens drei, jede Station wird erneut geprüft. (3) **Größenlimits:** Playlist 2 MiB, Schlüssel 4 KiB, Segment 32 MiB. (4) **Sicherheits-Header** an allen Proxy-Antworten (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`). (5) **Zugangsdaten:** Access Secret als verdecktes Passwortfeld ohne Autovervollständigung; eingefügte Werte werden getrimmt, leere oder Leerzeichen enthaltende Werte erreichen die Cloud nicht und zeigen den neuen Fehler „credentials_format“. (6) **Hilfetexte:** Jedes Feld der Einrichtung, der erneuten Anmeldung und der Optionen hat einen Erklärtext (DE/EN), inklusive Hinweis, wo man die Werte in der Tuya-Konsole findet und was die Optionen ändern. (7) **Icons** für alle neueren Entitäten (Select, Ladestrom-Ziel, gemittelte Regelung, Akku, Fehlercode, Raumsensor, Wallbox-Konfiguration). (8) **Klarere Namen:** „Arbeitszustand (Klartext des Geräts)“ statt „Rohwert“ und neue `SECURITY.md` (DE/EN) mit Meldeweg, Sicherheitsmodell und Empfehlungen.
- **Risiko:** Ein Tuya-Dienst, der Segmente von einem Host in einem privaten Adressraum oder mit Namen `.local`/`.lan` liefert, würde nicht mehr abgerufen (in Live-Proben nicht beobachtet); Segmente über 32 MiB und Playlists über 2 MiB werden verworfen (üblich sind etwa 150 KB je Segment). Aufgelöste DNS-Namen werden nicht erneut geprüft. Die Passwortmaskierung ändert nur die Eingabe, nicht das Speicherformat. Die geänderten Texte und der neue Name wirken auf Anzeige und Übersetzung, nicht auf Entity-IDs oder Unique-IDs.
- **Ergebnis:** 412 Tests grün (48 neue: Upstream-Prüfung, Weiterleitungen, Größenlimits, Header, Zugangsdaten-Normalisierung, Hilfetexte, Icons), `ruff` und Geheimnis-Scan sauber. Alle Funktionen bleiben erhalten; bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.

</details>

---

## [0.4.34] - 2026-11-30

### English

- **Cause:** The `dé EV Charger` only allows 6, 8, 10, 13 and 16 A. Rounding down loses on average 0.69 kW (gaps 6→8 and 8→10 A) or 1.04 kW (10→13 and 13→16 A) at 3 phases and 230 V, at most 1.38 or 2.07 kW. Three experts (charging standard/hardware, PV-surplus charging/evcc, control engineering) were consulted. Result: below 6 A (10 % duty) IEC 61851-1 allows no analog charging; evcc rounds down to whole amperes and rejects cycling; for coarse levels, error diffusion between two neighbouring levels with a minimum dwell time, hysteresis and fail-safe is the most robust solution; level changes via the pilot signal spare the contactor, start/stop cycling does not.
- **Fix:** Two new (additive) entities per wallbox: a number "Charge current target" (6 A up to the installation maximum, 0.1 A steps) and a switch "Averaged charge control" (default **off**). Off: the target is rounded down to the next allowed level and written once (as before, with readback). On: a controller (15 s tick) alternates between the two neighbouring levels so that the time-weighted mean follows the target (error diffusion in amperes, no fixed window). Safety rules: the only write path stays `async_set_charge_current` with levels from the device's own list (installation maximum, only `x_charge_current`); a minimum dwell of 90 s per upward level change, stepping down at once when the target is lowered; a 0.15 A dead band; no write and no credit while not charging, while the device is offline or while the shadow is older than 120 s; failures back off (60/120/300 s) instead of retrying; no write when the integration loads (a restored, switched-on controller can only step down on its first tick with fresh data and a running charge). Transparency attributes on the target: controller state, lower/upper level, upper-level share, credit, remaining dwell, error.
- **Risk:** The controller periodically changes the current setpoint during a charge; the vehicle needs seconds up to about a minute after pilot changes `(unverified)`, and some vehicles react to frequent changes with pauses `(unverified)`. Grid import does not drop to zero: on average one third of the extra energy stays grid import (gap/6), the real solar gain is gap/3, so it mainly pays off with a small spread between buy and feed-in price. A target below 6 A and pausing are not part of the feature. A second automation on the "Charge current limit" would compete with the controller. The effect during a real charge is `(unverified)`; it was only checked while not charging.
- **Result:** 364 tests passing (23 new with a simulated clock: time-weighted mean follows the target within 0.25 A, minimum dwell honoured, dead band without flapping, immediate step-down, no credit without charging, bounded credit, offline/stale/lock/backoff, single write path), `ruff` and secret scan clean. Live on 2026-11-30 (HA, not charging): target 12.0 A was rounded down to 10 A and confirmed by readback, 3 A rejected, with averaging on `waiting_for_charge` without any write and with attributes (10/13 A, share 0.5), final state back at 16 A. Existing entity IDs, unique IDs, device identifiers and automations unchanged.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Der `dé EV Charger` erlaubt nur die Stufen 6, 8, 10, 13 und 16 A. Beim Abrunden gehen im Mittel 0,69 kW (Lücken 6→8 und 8→10 A) bzw. 1,04 kW (10→13 und 13→16 A) bei 3 Phasen und 230 V verloren, maximal 1,38 bzw. 2,07 kW. Drei Experten (Ladenorm/Hardware, PV-Überschussladen/evcc, Regelungstechnik) wurden befragt. Ergebnis: unter 6 A (10 % Duty) ist nach IEC 61851-1 kein analoges Laden erlaubt; evcc rundet auf ganze Ampere ab und lehnt Takten ab; für grobe Stufen ist Fehlerdiffusion zwischen zwei Nachbarstufen mit Mindestverweildauer, Hysterese und Fail-safe die belastbarste Lösung; Stufenwechsel per Pilotsignal schonen das Schütz, Start/Stop-Takten nicht.
- **Lösung:** Zwei neue Entitäten (additiv) pro Wallbox: Number „Ladestrom-Ziel“ (6 A bis Installationsmaximum, Schritt 0,1 A) und Switch „Gemittelte Ladestrom-Regelung“ (Standard **aus**). Aus: das Ziel wird auf die nächste erlaubte Stufe abgerundet und einmal geschrieben (wie bisher, mit Readback). An: ein Regler (Takt 15 s) wechselt zwischen den beiden Nachbarstufen, sodass der zeitgewichtete Mittelwert dem Ziel folgt (Fehlerdiffusion in Ampere, kein starres Fenster). Sicherheitsregeln: einziger Schreibweg bleibt `async_set_charge_current` mit Stufen aus der Geräteliste (Installationsmaximum, nur `x_charge_current`); Mindestverweildauer 90 s je Stufenwechsel nach oben, Absenken beim gesenkten Ziel sofort; Totband 0,15 A; kein Schreiben und kein Credit, solange nicht geladen wird, das Gerät offline ist oder der Shadow älter als 120 s ist; Fehler führen zu Backoff (60/120/300 s) statt Wiederholung; ohne Schreiben beim Laden der Integration (ein wiederhergestellter eingeschalteter Regler kann beim ersten Takt mit frischen Daten und laufender Ladung nur absenken). Transparenz-Attribute am Ziel: aktueller Zustand, untere/obere Stufe, Anteil der oberen Stufe, Credit, Restverweildauer, Fehler.
- **Risiko:** Der Regler ändert bei aktivem Laden periodisch den Stromsollwert; das Fahrzeug braucht nach Pilotänderungen Sekunden bis zu etwa einer Minute `(unbelegt)`, und manche Fahrzeuge reagieren auf häufige Wechsel mit Pausen `(unbelegt)`. Der Netzbezug sinkt dabei nicht auf null: im Mittel bleibt ein Drittel der Mehrenergie Netzbezug (Lücke/6), der echte Solargewinn beträgt Lücke/3, lohnt sich also vor allem bei kleiner Spanne zwischen Bezugs- und Einspeisepreis. Ein Regelziel unter 6 A und Pausieren sind nicht Teil der Funktion. Eine zweite Automation auf dem „Ladestrom-Limit“ würde mit dem Regler konkurrieren. Die Wirkung bei einer echten Ladung ist `(unbelegt)`; sie wurde nur im Zustand „nicht ladend“ geprüft.
- **Ergebnis:** 364 Tests grün (23 neue mit simulierter Uhr: zeitgewichteter Mittelwert folgt dem Ziel auf 0,25 A, Mindestverweildauer eingehalten, Totband ohne Flattern, sofortiges Absenken, kein Credit ohne Ladung, begrenzter Credit, Offline/Stale/Lock/Backoff, einziger Schreibweg), `ruff` und Geheimnis-Scan sauber. Live am 30.11.2026 (HA, nicht ladend): Ziel 12,0 A wurde auf 10 A abgerundet und per Readback bestätigt, 3 A abgelehnt, bei eingeschalteter Regelung `waiting_for_charge` ohne Schreibvorgang und mit Attributen (10/13 A, Anteil 0,5), Endzustand wieder 16 A. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.

</details>

---

## [0.4.33] - 2026-11-30

### English

- **Cause:** The 2026-11-30 API scan found seven writable enum datapoints without any control (`relay_status`, `light_mode`, `record_mode`, `motion_sensitivity`, `basic_nightvision`, `cruise_mode`, `chime_ring_tune`), and the wallbox configuration values (`x_plug_charge`, `x_nfc_cfg`, `x_earch_free_cfg`, `x_socket_cfg`, `x_product_varient`) had no display.
- **Fix:** A new `select` platform for seven datapoint kinds (unique ID `<device id>_<code>`, category "Configuration"). They exist only when the device reports the code as an enum function with at least two options; the options always come from the device, never from a fixed list, and only an offered option is ever sent. Names and states follow the original Tuya integration ("Power-on behavior", "Indicator light mode", "Record mode", "Motion detection sensitivity", "Night vision", "Cruise mode", "Chime tune"). For the wallbox there are five read-only diagnostic sensors (plug and charge, NFC authorization, earth-free option, earthing prompt action, product variant), deliberately **not** writable because these settings concern charging and earthing. In addition, ENUM shadow sensors no longer report a value outside their options.
- **Risk:** The selects change real device settings (for example the camera's record mode or a socket's behavior after a power cut). On the battery-powered door viewer the cloud accepts the command, but the reported state does not change; whether it is applied is `(unbelegt)`. The meaning of the values of `cruise_mode` and `chime_ring_tune` is `(unbelegt)`; they appear as raw values. Entity IDs and unique IDs of existing entities are unchanged.
- **Result:** 341 tests passing, `ruff check`, `ruff format --check` and secret scan clean. Live on 2026-11-30 in HA: 14 new select entities; change and restore confirmed by status readback on the socket (power-on behavior, indicator light mode) and the pan/tilt camera (record mode, motion sensitivity, night vision; night vision after about 5.6 s), all values back at their original afterwards. On the door viewer (record mode, night vision, chime tune) the command was accepted but no feedback arrived (see risk); final values unchanged.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Der API-Scan vom 30.11.2026 hatte sieben beschreibbare Aufzählungs-Datenpunkte gefunden, für die es keine Steuerung gab (`relay_status`, `light_mode`, `record_mode`, `motion_sensitivity`, `basic_nightvision`, `cruise_mode`, `chime_ring_tune`), und die Konfigurationswerte der Wallbox (`x_plug_charge`, `x_nfc_cfg`, `x_earch_free_cfg`, `x_socket_cfg`, `x_product_varient`) hatten keine Anzeige.
- **Lösung:** Neue Plattform `select` für sieben Datenpunkt-Arten (Unique-ID `<Geräte-ID>_<Code>`, Kategorie „Konfiguration“). Sie entstehen nur, wenn das Gerät den Code als Enum-Funktion mit mindestens zwei Optionen meldet; die Optionen kommen immer vom Gerät, nie aus einer festen Liste, und gesendet wird nur eine angebotene Option. Namen und Zustände nach dem Vorbild der originalen Tuya-Integration („Verhalten nach Stromausfall“, „Anzeigelicht-Modus“, „Aufnahmemodus“, „Empfindlichkeit der Bewegungserkennung“, „Nachtsicht“, „Rundgangmodus“, „Klingelton“). Für die Wallbox gibt es fünf schreibgeschützte Diagnose-Sensoren (Plug and Charge, NFC-Freigabe, Option ohne Erdung, Aktion bei Erdungsabfrage, Produktvariante), bewusst **nicht** beschreibbar, weil diese Einstellungen Laden und Erdung betreffen. Außerdem melden ENUM-Shadow-Sensoren keinen Wert mehr außerhalb ihrer Optionen.
- **Risiko:** Die Selects ändern echte Geräteeinstellungen (zum Beispiel Aufnahmemodus der Kamera oder Verhalten der Steckdose nach Stromausfall). Beim batteriebetriebenen Türspion nimmt die Cloud den Befehl an, der gemeldete Zustand ändert sich aber nicht; ob er übernommen wird, ist `(unbelegt)`. Die Bedeutung der Werte von `cruise_mode` und `chime_ring_tune` ist `(unbelegt)`; sie erscheinen als Rohwert. Entity-IDs und Unique-IDs bestehender Entitäten bleiben unverändert.
- **Ergebnis:** 341 Tests grün, `ruff check`, `ruff format --check` und Geheimnis-Scan sauber. Live am 30.11.2026 in HA: 14 neue Select-Entitäten; Änderung und Rücksetzung per Statusabgleich bestätigt bei Steckdose (Verhalten nach Stromausfall, Anzeigelicht-Modus) und Pan/Tilt-Kamera (Aufnahmemodus, Bewegungsempfindlichkeit, Nachtsicht; Nachtsicht nach etwa 5,6 s), alle Werte danach wieder auf dem Ausgangswert. Beim Türspion (Aufnahmemodus, Nachtsicht, Klingelton) wurde der Befehl angenommen, die Rückmeldung blieb aus (siehe Risiko); Endwerte unverändert.

</details>

---

## [0.4.32] - 2026-11-30

### English

- **Cause:** A comparison of all nine cloud devices (status, shadow, entities) showed unused datapoints. In addition the "Raumsensor Flur" (TH06WB3S) appeared as "Temperature (raw value 2)" with `161` and "Humidity (raw value 2)" with `55`, hidden under "Diagnostic": scaling was only applied with the opt-in `normalize_units` option. The original Tuya integration shows the same values as regular measurement sensors (16.1 °C, 55 %).
- **Fix:** `va_temperature`, `temp_current` and `humidity_value` are now part of the verified default interpretations (scale from the device specification, unit from the specification, Fahrenheit via `temp_unit_convert`). They appear with a device class and state class as regular sensors without the "Diagnostic" category and are named "Temperature" and "Humidity". Without a specification the raw value is kept and nothing is guessed. **New sensors** (purely additive, unique ID `<device id>_<code>`): `wireless_electricity` as the door viewer's battery sensor (enabled by default, diagnostic) plus `fault` (fault code of the four sockets), `temp_unit_convert` (temperature unit of the room sensor) and `sd_format_state` (SD-card format state), which start disabled. Writable datapoints found but not yet implemented (candidates for a later select platform): `relay_status`, `light_mode`, `record_mode`, `motion_sensitivity`, `basic_nightvision`, `cruise_mode`, `chime_ring_tune`.
- **Risk:** The hallway sensor's value changes from `161` to `16.1` and gains a unit and device class; dashboards and history that used the old raw value now show degrees Celsius and percent; the old raw values (161) stay in the history, and the change from "no unit" to a unit and state class can trigger a statistics repair notice in HA. The names "(channel 2)" and "(channel 3)" become "Temperature" and "Temperature (current)" (humidity accordingly); `temp_current` also belongs to thermostats, whose read-only sensors likewise move from "Diagnostic" to regular when the specification states a scale. Entity IDs and unique IDs stay the same. Scale 1 for `va_temperature` is verified on the hallway sensor against the original Tuya integration; on other devices it only applies when their specification states a scale. The meaning of the `fault` bitmap is `(unbelegt)`.
- **Result:** 327 tests passing, `ruff check`, `ruff format --check` and secret scan clean. Live on 2026-11-30 (HA): `sensor.raumsensor_flur_va_temperature` = `16.1` °C, class temperature, `sensor.raumsensor_flur_humidity_value` = `55.0` %, class humidity, both as regular sensors; new sensor `sensor.turspion_akku` = `83` %. Existing entity IDs, unique IDs, device identifiers and automations unchanged.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Ein Abgleich aller neun Cloud-Geräte (Status, Shadow, Entitäten) zeigte unbenutzte Datenpunkte. Außerdem erschien der „Raumsensor Flur“ (TH06WB3S) als „Temperatur (Rohwert 2)“ mit `161` und „Luftfeuchtigkeit (Rohwert 2)“ mit `55`, versteckt unter „Diagnose“: Die Skalierung wurde nur mit der Opt-in-Option `normalize_units` angewendet. Die originale Tuya-Integration zeigt dieselben Werte als normale Messsensoren (16,1 °C, 55 %).
- **Lösung:** `va_temperature`, `temp_current` und `humidity_value` gehören jetzt zu den verifizierten Standard-Interpretationen (Skalierung aus der Gerätespezifikation, Einheit aus der Spezifikation, Fahrenheit über `temp_unit_convert`). Sie erscheinen mit Messklasse und Zustandsklasse als normale Sensoren ohne Kategorie „Diagnose“ und heißen „Temperatur“ und „Luftfeuchtigkeit“. Ohne Spezifikation bleibt der Rohwert, es wird nichts geraten. **Neue Sensoren** (rein additiv, Unique-ID `<Geräte-ID>_<Code>`): `wireless_electricity` als Akku-Sensor des Türspions (standardmäßig aktiv, Diagnose) sowie `fault` (Fehlercode der vier Steckdosen), `temp_unit_convert` (Temperatureinheit des Raumsensors) und `sd_format_state` (Status der SD-Karten-Formatierung), die standardmäßig deaktiviert starten. Gefundene, aber noch nicht umgesetzte beschreibbare Datenpunkte (Kandidaten für eine spätere Select-Plattform): `relay_status`, `light_mode`, `record_mode`, `motion_sensitivity`, `basic_nightvision`, `cruise_mode`, `chime_ring_tune`.
- **Risiko:** Der Wert des Flur-Sensors ändert sich von `161` auf `16,1` und seine Einheit und Messklasse kommen hinzu; Dashboards und Verläufe, die den alten Rohwert nutzen, zeigen ab jetzt Grad Celsius und Prozent; die alten Rohwerte (161) bleiben im Verlauf, und der Wechsel von „ohne Einheit“ auf Einheit und Zustandsklasse kann in HA eine Statistik-Reparaturmeldung auslösen. Die Namen „(Kanal 2)“ und „(Kanal 3)“ werden zu „Temperatur“ und „Temperatur (aktuell)“ (Luftfeuchtigkeit entsprechend); `temp_current` gehört auch zu Thermostaten, deren schreibgeschützte Sensoren bei vorhandener Spezifikations-Skalierung ebenfalls von „Diagnose“ auf normal wechseln. Entity-IDs und Unique-IDs bleiben gleich. Die Skalierung 1 für `va_temperature` ist am Flur-Sensor gegen die originale Tuya-Integration belegt; bei anderen Geräten gilt sie nur, wenn deren Spezifikation einen Skalierungswert nennt. Die Bedeutung des Bitfeldes `fault` ist `(unbelegt)`.
- **Ergebnis:** 327 Tests grün, `ruff check`, `ruff format --check` und Geheimnis-Scan sauber. Live am 30.11.2026 (HA): `sensor.raumsensor_flur_va_temperature` = `16.1` °C, Klasse Temperatur, `sensor.raumsensor_flur_humidity_value` = `55.0` %, Klasse Luftfeuchtigkeit, beide als normale Sensoren; neuer Sensor `sensor.turspion_akku` = `83` %. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.

</details>

---

## [0.4.31] - 2026-11-30

### English

- **Cause:** The dé EV Charger's charging current was only visible as a sensor. The thing model reports `x_charge_current` as `rw`, `x_adjust_current` as `ro` (list of allowed levels) and `x_max_current_cfg` as the installation maximum. An earlier approval chain required an explicit write test with readback; the user explicitly commissioned current control on 2026-11-30. In addition the door-viewer diagnosis had been misread: the decoded Tuya HLS segments show only a white loading spinner (1080p, brightness 0.38), not a camera image.
- **Fix:** A new number entity "Charge current limit" (unique ID `<device id>_shadow_charge_current_control`, purely additive) with the `enable_charge_control` option (default on). `TuyaOpenApi.async_issue_shadow_property()` sends `POST /v2.0/cloud/thing/{id}/shadow/properties/issue` with a doubly serialized `properties`. `coordinator.async_set_charge_current()` writes only `x_charge_current`, only while the device is online and reports at least two levels, rounds the request down to the next allowed level (never above it), rejects values below the lowest level, caps at the installation maximum, sends nothing when the setpoint is unchanged, serializes writes and counts as successful only after a shadow readback with the new value and an advanced timestamp (8 attempts of 3 s); otherwise `charge_current_unconfirmed`. `x_do_charge`, `x_max_current_cfg` and every other code are never written. New DE/EN translations and error texts.
- **Risk:** The charging current of a real wallbox can now be changed from HA and automations; a wrong value stays limited to the device-reported levels and the installation maximum. A cloud `success` proves no device effect, hence the readback; the readback proves the reported property, not the measured phase current. The effect during an active charge is `(unverified)` because the test ran while plugged in but not charging. Automations should keep write rates low (per the official Tuya docs `issue` is limited to 4 requests per second; not measured on the device). The door viewer is still **not** fixed; an MQTT wake (`m/w/<id>`), a 40 s held HLS window and the uid allocation changed nothing, and the real resolution is unknown (assumed about 640×…).
- **Result:** 323 tests passing, `ruff check`, `ruff format --check` and secret scan clean. Live on 2026-11-30 (HA, `loaded`): entity `number.de_ev_charger_ladestrom_limit` with range 6–16 A; 16 → 13 → 10 → 16 A each confirmed by readback in about 3.2–3.4 s and mirrored by the "Charge current" sensor; a 12 A request was rounded down to 10 A, 3 A was rejected without writing. Final state back at 16 A. Existing entity IDs, unique IDs, device identifiers and automations unchanged.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Der Ladestrom des `dé EV Charger` war nur als Sensor sichtbar. Das Thing-Modell meldet `x_charge_current` als `rw`, `x_adjust_current` als `ro` (Liste erlaubter Stufen) und `x_max_current_cfg` als Installationsmaximum. Eine frühere Freigabekette verlangte ausdrücklich einen Schreibtest mit Readback; der Nutzer hat die Regelung des Ladestroms am 30.11.2026 ausdrücklich beauftragt. Zusätzlich war die Türspion-Diagnose falsch gedeutet: die dekodierten Tuya-HLS-Segmente zeigen nur einen weißen Lade-Spinner (1080p, Helligkeit 0,38), kein Kamerabild.
- **Lösung:** Neue Number-Entität „Ladestrom-Limit“ (Unique-ID `<Geräte-ID>_shadow_charge_current_control`, rein additiv) mit der Option `enable_charge_control` (Standard an). `TuyaOpenApi.async_issue_shadow_property()` sendet `POST /v2.0/cloud/thing/{id}/shadow/properties/issue` mit doppelt serialisiertem `properties`. `coordinator.async_set_charge_current()` schreibt ausschließlich `x_charge_current`, nur wenn das Gerät online ist und mindestens zwei Stufen meldet, rundet die Anfrage auf die nächste erlaubte Stufe ab (nie darüber), lehnt Werte unter der niedrigsten Stufe ab, begrenzt auf das Installationsmaximum, sendet nichts bei unverändertem Sollwert, serialisiert Schreibzugriffe und gilt erst nach Shadow-Readback mit neuem Wert und fortgeschrittenem Zeitstempel (8 Versuche à 3 s) als erfolgreich; sonst `charge_current_unconfirmed`. `x_do_charge`, `x_max_current_cfg` und alle anderen Codes werden nie geschrieben. Neue Übersetzungen DE/EN und Fehlertexte.
- **Risiko:** Der Ladestrom einer realen Wallbox lässt sich damit aus HA und Automationen ändern; ein falscher Wert bleibt auf die vom Gerät gemeldeten Stufen und das Installationsmaximum begrenzt. Ein Cloud-`success` beweist keine Gerätewirkung, daher der Readback; der Readback beweist die gemeldete Property, nicht den gemessenen Phasenstrom. Die Wirkung während eines aktiven Ladevorgangs ist `(unbelegt)`, weil der Test im Zustand „angesteckt, nicht ladend“ lief. Eine Automation sollte Schreibraten klein halten (laut offizieller Tuya-Doku ist `issue` auf 4 Anfragen pro Sekunde begrenzt; am Gerät nicht gemessen). Der Türspion ist weiterhin **nicht** behoben; ein MQTT-Wake (`m/w/<id>`), ein 40-s-gehaltenes HLS-Fenster und die uid-Allokation änderten nichts, die echte Auflösung ist unbekannt (Vermutung etwa 640×…).
- **Ergebnis:** 323 Tests grün, `ruff check`, `ruff format --check` und Geheimnis-Scan sauber. Live am 30.11.2026 (HA, `loaded`): Entität `number.de_ev_charger_ladestrom_limit` mit Bereich 6–16 A; 16 → 13 → 10 → 16 A jeweils per Readback in rund 3,2–3,4 s bestätigt und vom Sensor „Ladestrom“ gespiegelt; Anfrage 12 A wurde auf 10 A abgerundet, 3 A wurde abgelehnt, ohne zu schreiben. Endzustand wieder 16 A. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.

</details>

---

## [0.4.30] - 2026-11-30

### English

- **Cause:** Native frontend verification after 0.4.29 showed a black 1920x1080 HLS main stream for the mains-powered pan/tilt camera, while the same camera delivered a bright 640x360 image with an advancing timestamp over RTSP. The old low-power check combined `device.status` and `device.functions`; mains-powered cameras report the low-power codes only as capabilities. For the battery camera the proxy log showed `candidates=7, best=7, next=0`, and only after timeout the same 1080p configuration – Tuya's HLS stream therefore contains no changing sub-stream for that camera. The earlier claim of a clean picture was therefore demonstrably false.
- **Fix:** `_prefers_hls()` now decides solely from reported status values; non-HLS cameras use RTSP directly without the proxy. Renewal allocates a fresh RTSP source for these cameras. In addition, the source is renewed proactively every 240 s, before the observed roughly 300 s lifetime of the signed RTSP URL; battery cameras keep their stable HLS proxy without a renewal timer, and the timer is cancelled when the entity is removed. `stream_proxy.py` remains unchanged against 0.4.29; an interim rule waiting for a sub-stream majority was fully reverted after the live log disproved it.
- **Risk:** Direct RTSP URLs are signed and expire. The renewal path allocates a fresh source and hands it to the stream worker; a 7-minute and a 12-minute foreground soak across two renewal and several expiry intervals showed no resets or stalls. The final `404` came from the old source shortly before the restart; afterwards proactive renewal is logged and the following debug soak produced no further `404`. A PTZ movement test remains `(unbelegt)`. The battery camera's live image remains black and is explicitly not claimed as fixed. Entity IDs, unique IDs, device identifiers and automations are unchanged; the wallbox stays read-only.
- **Result:** 311 tests passing, `ruff check`, `ruff format --check`, `git diff --check` and the secret scan clean. Pan/tilt in the native frontend: 640x360, `readyState=4`, advancing time 12.15 → 20.24 s, image brightness 118.65/118.67, timestamp region 125.71/125.36 and 12.07 % changed pixels. The 7-minute soak ran from 8.00 to 421.74 s with no resets or stalls (brightness 107.93–113.61), and the RTSP snapshot was 1280x720 with brightness 117.18; no PTZ movement was executed. The 12-minute soak reached 35/36 video samples at 640x360 and `readyState=4`, time 13.78 → 694.52 s (680.74 s progress over 681 s wall time), 0 resets, 0 stalls, brightness 121.44–124.11; proactive renewal was logged at 12:19:53, and the final `404` came from the old source at 12:15:53. Battery camera: 1920x1080, brightness 0.4, timestamp region 0.0; the direct-RTSP experiment produced no video at all. Before approval, no push, tag, ZIP or release had been made. The first final gate rejected a stable release; after the soak it gave **APPROVE (conditional)** for a pan/tilt-only patch. With explicit user approval and a repeated final gate, that patch was published as `v0.4.30`. Known limits: Tuya's cloud allocation offers only `rtsp`/`hls` and no HD/SD choice; the pan/tilt's 640x360 is the delivered RTSP variant, while the 1280x720 snapshot comes from a separate allocation. HD would only be reachable through the deliberately disabled WebRTC path. The battery door viewer remains black at 1920x1080 and brightness 0.4 although a lower resolution is expected there; it is not fixed. A real PTZ movement remains `(unverified)`.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Die native Frontend-Prüfung nach 0.4.29 zeigte für die netzgebundene Pan-Tilt-Kamera einen schwarzen 1920x1080-HLS-Mainstream, während dieselbe Kamera über RTSP ein helles 640x360-Bild mit laufendem Zeitstempel lieferte. Die alte Low-Power-Prüfung kombinierte `device.status` und `device.functions`; netzgebundene Kameras melden die Low-Power-Codes aber nur als Fähigkeit. Für die Batteriekamera zeigte das Proxy-Log `candidates=7, best=7, next=0` und erst nach Ablauf des Timeouts dieselbe 1080p-Konfiguration – der Tuya-HLS-Stream enthält dort also keinen wechselnden Substream. Die zuvor behauptete saubere Wiedergabe war damit belegt falsch.
- **Lösung:** `_prefers_hls()` entscheidet ausschließlich anhand gemeldeter Statuswerte; Nicht-HLS-Kameras nutzen direkt RTSP und keinen Proxy. Die Erneuerung übernimmt für diese Kameras eine frische RTSP-Allokation. Zusätzlich wird die Quelle alle 240 s proaktiv erneuert, bevor der etwa 300 s gültige signierte RTSP-URL abläuft; Batteriekameras behalten ihren stabilen HLS-Proxy ohne Renewal-Timer, und der Timer wird beim Entfernen der Entität abgebrochen. `stream_proxy.py` bleibt gegenüber 0.4.29 unverändert; eine zwischenzeitlich getestete Sonderregel für eine Substream-Mehrheit wurde nach der Widerlegung durch das Live-Log vollständig zurückgenommen.
- **Risiko:** Direkte RTSP-URLs sind signiert und laufen ab. Der Renewal-Pfad holt eine neue Allokation und übergibt sie dem Streamworker; ein 7-Minuten-Soak und ein 12-Minuten-Soak über zwei Erneuerungs- und mehrere Ablaufintervalle blieben ohne Rücksetzer oder Stalls. Der letzte `404` kam von der alten Quelle kurz vor dem Neustart; danach ist die proaktive Erneuerung im Log belegt und im anschließenden Debug-Soak folgte kein weiterer `404`. Ein PTZ-Bewegungstest bleibt `(unbelegt)`. Für die Batteriekamera bleibt das Livebild schwarz; das wird ausdrücklich nicht als behoben ausgegeben. Entity-IDs, Unique-IDs, Device-Identifiers und Automationen sind unverändert; die Wallbox bleibt read-only.
- **Ergebnis:** 311 Tests grün, `ruff check`, `ruff format --check`, `git diff --check` und Geheimnis-Scan sauber. Pan-Tilt im nativen Frontend: 640x360, `readyState=4`, laufende Zeit 12,15 → 20,24 s, Bildhelligkeit 118,65/118,67, Zeitstempelregion 125,71/125,36 und 12,07 % geänderte Pixel. Der 7-Minuten-Soak lief von 8,00 bis 421,74 s ohne Rücksetzer oder Stalls (Helligkeit 107,93–113,61), der RTSP-Snapshot war 1280x720 mit Helligkeit 117,18; eine PTZ-Bewegung wurde nicht ausgeführt. Der 12-Minuten-Soak erreichte 35/36 Video-Proben bei 640x360 und `readyState=4`, Zeit 13,78 → 694,52 s (680,74 s Fortschritt bei 681 s Wandzeit), 0 Rücksetzer, 0 Stalls, Helligkeit 121,44–124,11; die proaktive Erneuerung wurde um 12:19:53 geloggt, der letzte `404` stammte von der alten Quelle um 12:15:53. Batteriekamera: 1920x1080, Bildhelligkeit 0,4, Zeitstempelregion 0,0; der Optionsversuch mit direktem RTSP lieferte gar kein Video. Vor der Freigabe erfolgten kein Push, Tag, ZIP oder Release. Das erste Final Gate lehnte einen stabilen Release ab; nach dem Soak gab es **APPROVE (bedingt)** für einen reinen Pan-Tilt-Patch. Nach ausdrücklicher Nutzerfreigabe und erneutem Final Gate wurde dieser Patch als `v0.4.30` veröffentlicht. Bekannte Grenzen: Die Tuya-Cloud-Allokation bietet nur `rtsp`/`hls` und keine HD/SD-Wahl; die 640x360 des Pan-Tilt ist die von Tuya gelieferte RTSP-Variante, der 1280x720-Snapshot stammt aus einer separaten Allokation. HD wäre nur über den bewusst deaktivierten WebRTC-Pfad erreichbar. Der Türspion bleibt bei 1920x1080 und Helligkeit 0,4 schwarz, obwohl dort eine geringere Auflösung erwartet wird; er ist nicht behoben. Eine echte PTZ-Bewegung bleibt `(unbelegt)`.

</details>

---

## [0.4.29] - 2026-11-30

### English

- **Cause:** The original Tuya integration removes stale registry devices, discovers late-appearing devices dynamically, supplies structured entity metadata and separates transport from device errors. Our integration showed unreadable names for CJK input, exposed extra countdown channels only as raw codes, had no icons for new translation keys and offered no read-only service. Xtend Tuya contains additional charger shadow fields whose scaling and state texts could be reused without adopting its user-bound authentication.
- **Fix:** `readable_label()` and `has_unreadable_text()` produce CJK-free device, product and model names with a localized category fallback. A shared `DynamicEntityAdder` adds new entities on sensor, switch, number, light, climate, cover and camera platforms without touching existing unique IDs. `countdown_2` through `countdown_8` get indexed names; `icons.json` and DE/EN texts were added. `command_failed` was split into `command_rejected` and `send_command_failed`. `async_cleanup_device_registry()` removes only own devices no longer reported, and only after a successful, non-empty refresh. Diagnostics now include aggregate entity metadata and the new option flags, still without secrets or raw IDs. New opt-in options `use_entity_categories` and `normalize_units`, additional presence-driven charger shadow sensors with ENUM states, and the read-only `get_device_status` service with redaction complete the change.
- **Risk:** Registry cleanup could delete devices after a temporarily empty cloud response – hence the guard against empty data and failed updates. Categorization and unit normalization change how existing entities are displayed – hence the `false` defaults. New shadow sensors could be scaled wrongly on an unknown device model – hence presence-driven creation, a unit cross-check and `(unverified)` for manufacturer-unconfirmed `x_*` scaling. The service must never write; a test asserts the command client is untouched. The wallbox stays read-only; `x_charge_current`, `x_max_current_cfg` and `x_do_charge` are not added as controls.
- **Result:** 308 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Existing entity IDs, unique IDs, device identifiers and automations are unchanged. No tokens, access ID/secret values, `local_key`, UID, stream URLs or raw device IDs in code, docs or logs. The wallbox stays read-only; no write command was sent. Publication as `v0.4.29` only after a passed final gate, without force-push and without moving a tag.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Ursache:** Die Original-Tuya-Integration bereinigt verwaiste Registry-Geräte, ergänzt später erscheinende Geräte dynamisch, liefert strukturierte Entitätsmetadaten und trennt Transport- von Gerätefehlern. Unsere Integration zeigte bei CJK-Namen unlesbare Gerätebezeichnungen, kannte zusätzliche Countdown-Kanäle nur als Rohcode, hatte keine Icons für neue Übersetzungskeys und bot keinen lesenden Service. Xtend Tuya enthält zusätzliche Charger-Shadow-Felder, deren Skalierung und Zustandstexte ohne die benutzergebundene Authentifizierung übernommen werden konnten.
- **Lösung:** `readable_label()` und `has_unreadable_text()` erzeugen CJK-freie Geräte-, Produkt- und Modellnamen mit lokalisiertem Kategorie-Fallback. Ein gemeinsamer `DynamicEntityAdder` ergänzt neue Entitäten auf Sensor, Switch, Number, Light, Climate, Cover und Camera, ohne bestehende Unique-IDs zu berühren. `countdown_2` bis `countdown_8` erhalten indizierte Namen; `icons.json` und DE/EN-Texte wurden ergänzt. `command_failed` wurde in `command_rejected` und `send_command_failed` geteilt. `async_cleanup_device_registry()` entfernt nur eigene, nicht mehr gemeldete Geräte und nur nach erfolgreicher, nicht leerer Aktualisierung. Diagnostics enthalten nun aggregierte Entity-Metadaten und die neuen Options-Flags, weiterhin ohne Geheimnisse oder Roh-IDs. Neu sind die Opt-in-Optionen `use_entity_categories` und `normalize_units`, zusätzliche präsenzgesteuerte Charger-Shadow-Sensoren mit ENUM-Zuständen und der rein lesende Service `get_device_status` mit Redaction.
- **Risiko:** Registry-Bereinigung könnte bei einer vorübergehend leeren Cloud-Antwort Geräte löschen – deshalb der Guard gegen leere Daten und fehlgeschlagene Aktualisierung. Kategorisierung und Einheits-Normalisierung verändern die HA-Darstellung bestehender Entitäten – deshalb Standard `false`. Neue Shadow-Sensoren könnten bei unbekanntem Gerätemodell falsch skaliert werden – deshalb präsenzgesteuerte Erzeugung, Unit-Gegencheck und `(unbelegt)` für nicht herstellerseitig bestätigte `x_*`-Skalierung. Der Service darf nie schreiben; ein Test prüft, dass der Command-Client unangetastet bleibt. Die Wallbox bleibt read-only; `x_charge_current`, `x_max_current_cfg` und `x_do_charge` werden nicht als Steuerungen ergänzt.
- **Ergebnis:** 308 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen sind unverändert. Keine Tokens, Access-ID/-Secret-Werte, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Code, Doku oder Logs. Wallbox read-only; kein Schreibbefehl gesendet. Veröffentlichung als `v0.4.29` erst nach bestandenem Final Gate, ohne Force-Push und ohne Tag-Verschieben.

</details>

---

## [0.4.28] - 2026-11-29

### English

- **HLS throughput fixed:** The cause was the takeover logic on allocation changes. The proxy kept only `PLAYLIST_WINDOW - 1` old segments and admitted at most one fresh segment per refresh; with a full four-segment window that amounts to roughly one quarter of real time. In addition, the stale branch set `state.last_new` to "now" even when the forced new allocation delivered no new segments, masking the freeze as progress. Fix: all fresh segments of an allocation enter the same sliding window. Identity is the signature-free segment path, so a refreshed signature is not treated as new media. Known names are suppressed across the **previous** allocation; older names deliberately expire because Tuya reuses names across longer sessions and an overly long dedup starves the window. `last_new` is only set when a fresh segment actually lands in the emitted window. Frozen-playlist detection drops from 30 s to 2 s, and forced renewals are spaced at least 2 s apart. Risk: the shorter detection raises the allocation rate; letting older segment names return could duplicate media on genuine replays. The four-segment window, discontinuity marker and DTS rebasing keep the timeline bounded; both long probes showed no time resets and no worker restarts. Result: three new regression tests, 291 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Two nine-minute foreground soaks with active PAN playback reached 1.627x and 1.686x real-time progress, 0.23 and 0.0 stalls/min, `readyState=4` in 92.4 % and 96.6 % of samples, zero time resets, zero HTTP 404/429/5xx and zero console errors. An intermediate state with 30 s stale detection and one segment per allocation was rejected at ~0.26x; an intermediate state with three-generation dedup stayed at 0.792x and 3.61 stalls/min and was rejected as well. Entity IDs, unique IDs, device identifiers and automations are unchanged; the wallbox stays read-only. No tokens, `local_key`, UID, stream URLs or raw device IDs in code, docs or logs.

<details>
<summary>Deutsch</summary>

### Deutsch

- **HLS-Durchsatz behoben:** Ursache war die Übernahmelogik bei einem Allokationswechsel. Der Proxy behielt nur `PLAYLIST_WINDOW - 1` alte Segmente und übernahm höchstens ein einziges frisches Segment pro Refresh; bei gefülltem Vier-Segment-Fenster entsprach das rechnerisch etwa einem Viertel der Echtzeit. Zusätzlich setzte der Stale-Zweig `state.last_new` auch dann auf „jetzt“, wenn die erzwungene neue Allokation gar keine neuen Segmente lieferte; der Stillstand wurde damit als Fortschritt maskiert. Lösung: Alle frischen Segmente einer Allokation werden in das gleitende Fenster übernommen. Die Identität ist der signaturfreie Segmentpfad, damit eine neue Signatur nicht als neues Medium gilt. Bekannte Namen werden über die **vorherige** Allokation hinweg ausgeschlossen; ältere Namen laufen bewusst ab, weil Tuya Namen über längere Sitzungen wiederverwendet und eine zu lange Dedup das Fenster aushungert. `last_new` wird nur gesetzt, wenn ein frisches Segment tatsächlich im gesendeten Fenster landet. Die Erkennung einer erstarrten Playlist geht von 30 s auf 2 s zurück, erzwungene Erneuerungen haben mindestens 2 s Abstand. Risiko: Die kürzere Erkennung erhöht die Allokationsrate; ein Wiederkommen älterer Segmentnamen könnte bei echten Replays doppelte Medien bedeuten. Demgegenüber begrenzen das Vier-Segment-Fenster, die Diskontinuitätsmarkierung und die DTS-Rebasierung die Zeitachse; die beiden langen Proben zeigten keine Zeit-Rücksprünge und keine Worker-Neustarts. Ergebnis: Drei neue Regressionstests, 291 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Zwei 9-Minuten-Vordergrund-Soaks mit aktiver PAN-Wiedergabe erreichten 1,627× und 1,686× Echtzeitfortschritt, 0,23 bzw. 0,0 Stalls/min, `readyState=4` in 92,4 % bzw. 96,6 % der Proben, 0 Zeit-Rücksetzer, 0 HTTP-404/429/5xx und 0 Konsolenfehler. Ein Zwischenstand mit 30-s-Stale und nur einem Segment pro Allokation wurde mit ~0,26× verworfen; ein Zwischenstand mit dreigenerationiger Dedup blieb bei 0,792× und 3,61 Stalls/min und wurde ebenfalls verworfen. Entity-IDs, Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only. Keine Tokens, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Code, Doku oder Logs.

</details>

---

## [0.4.27] - 2026-11-29

### English

- **Xtend streaming path reviewed, not adopted directly:** Xtend Tuya achieves the continuous pan-camera image through native HA WebRTC with a **user-bound** Tuya token and the matching `uid` in the IPC MQTT hub; its HLS proxy is only a fallback. Our integration intentionally stays with `accessid`/`secret` login from the Tuya Developer Platform. Adding a user-password, QR or code login at runtime would change the authentication model with new secrets and a different device context; that is excluded. Based on code comparison, the most likely cause of the missing answer is exactly this token/hub context (`rc=0` only confirms local paho hand-off, not device delivery). WebRTC is therefore still not issued as a stable pan-camera path; the HLS proxy remains the effective main path.
- **WebRTC quickwins from Xtend adopted:** the offer header omits the two empty fields `sub_dev_id` and `tid`, matching Xtend's asynchronous IPC path; candidate, resolution and disconnect messages keep their existing shape. IPC MQTT config validity now follows the server-provided `expire_time` instead of a fixed 300 s assumption, with a 30 s guard and bounds of 60 to 3600 s; missing or invalid values fall back to the proven default. Risk: a parser expecting the empty fields could reject the offer, but Xtend's own asynchronous path argues against that, and WebRTC stays experimental and off by default. Result: two new regression tests, 288 tests passing, `stream_proxy.py` unchanged, no change to entity/unique IDs or automations.
- **Charging current of the dé EV charger investigated, no write command sent:** v0.4.26 exposes `x_charge_current` and `x_max_current_cfg` as shadow sensors only. The charger rejects `/status`, `/functions` and `/specifications` with `2003`/`2009`, so no writable number entity is created. Xtend defines `x_charge_current` as a number but has no confirmation DPS for current; only `x_do_charge` has readback via `x_work_state=300`. A cloud `success` proves DPS acceptance, not a changed current at the device. No explicit `change` command was found in code `(unbelegt)`. The wallbox therefore stays read-only. Condition for a later write path: within one test, cloud success **and** readback with an advanced timestamp **and** a plausibly directed change of the measured phase current while charging. The draft of that test (lower step from `x_adjust_current`, alarm/state checks, restore) was prepared and **not executed**.
- Quality: 288 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Three foreground short probes (door viewer/pan/door viewer, 90 s each) ran with playing video, no time resets, no HTTP 404 and no console errors. An initial shorter 45 s pan probe showed three HTTP 404s during stream setup; the following 90 s run was clean. That matches the known go2rtc preload limitation and is not a `stream_proxy` fault. The offer change is not tested against a real device; `enable_webrtc` stays off by default. No tokens, `local_key`, UID, stream URLs or raw device IDs in code, docs or logs.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Xtend-Streampfad geprüft, nicht direkt übernommen:** Xtend Tuya erreicht das kontinuierliche PAN-Bild über nativen HA-WebRTC mit einem **benutzergebundenen** Tuya-Token und einer zugehörigen `uid` im IPC-MQTT-Hub; der HLS-Proxy ist dort nur Fallback. Unsere Integration bleibt bewusst bei der Anmeldung über `accessid`/`secret` aus der Tuya Developer Platform. Ein Benutzer-Passwort-, QR- oder Code-Login zur Laufzeit einzuführen, wäre ein Auth-Wechsel mit neuen Geheimnissen und anderem Gerätekontext; das ist ausgeschlossen. Ursache der beobachteten Antwortlosigkeit ist nach Codevergleich am wahrscheinlichsten genau dieser Token-/Hub-Kontext (`rc=0` bestätigt nur die lokale paho-Übergabe, keine Gerätezustellung). Deshalb wird WebRTC weiterhin nicht als stabiler PAN-Pfad ausgegeben; der HLS-Proxy bleibt der wirksame Hauptpfad.
- **WebRTC-Quickwins aus Xtend übernommen:** Der Offer-Header lässt die beiden leeren Felder `sub_dev_id` und `tid` weg, entsprechend Xtends asynchronem IPC-Pfad; Kandidaten-, Auflösungs- und Disconnect-Nachrichten behalten ihre bisherige Form. Die Gültigkeit der IPC-MQTT-Konfiguration folgt jetzt dem vom Server gelieferten `expire_time` statt einer festen 300-s-Annahme, mit 30-s-Sicherheitsabstand und Grenzen von 60 bis 3600 s; fehlende oder ungültige Werte fallen auf den bewährten Standard zurück. Risiko: Ein Parser, der die leeren Felder erwartet, könnte den Offer ablehnen – dagegen spricht jedoch Xtends eigener asynchroner Pfad, und der WebRTC-Pfad bleibt experimentell und standardmäßig aus. Ergebnis: zwei neue Regressionstests, 288 Tests grün, `stream_proxy.py` unverändert, keine Änderung an Entitäts-/Unique-IDs oder Automationen.
- **Ladestrom des dé EV Chargers untersucht, kein Schreibbefehl gesendet:** Unsere `v0.4.26` zeigt `x_charge_current` und `x_max_current_cfg` nur als Shadow-Sensoren. Der Charger lehnt `/status`, `/functions` und `/specifications` mit `2003`/`2009` ab, daher entsteht keine schreibbare Number-Entity. Xtend definiert `x_charge_current` als Number, aber ohne Bestätigungs-DPS für die Stromstärke; lediglich `x_do_charge` hat mit `x_work_state=300` eine Lesebestätigung. Ein Cloud-`success` beweist nur DPS-Annahme, nicht eine geänderte Stromstärke am Gerät. Ein expliziter `change`-Befehl ist im Code nicht gefunden `(unbelegt)`. Deshalb bleibt die Wallbox read-only. Freigabebedingung für einen späteren Schreibpfad: im selben Test Cloud-Erfolg **und** Readback mit fortgeschrittenem Zeitstempel **und** plausibel gerichtete Änderung des gemessenen Phasenstroms bei aktivem Laden. Der Entwurf dieses Tests (niedrigere Stufe aus `x_adjust_current`, Alarm-/Zustandsprüfung, Rücksetzung) wurde erstellt und **nicht ausgeführt**.
- Qualität: 288 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Drei Vordergrund-Kurzproben (Türspion/PAN/Türspion, je 90 s) liefen mit laufendem Video, ohne Zeit-Rücksetzer, HTTP-404 oder Konsolenfehler. Eine erste kürzere 45-s-PAN-Probe zeigte dreimal HTTP 404 beim initialen Streamaufbau; der anschließende 90-s-Lauf war fehlerfrei. Das entspricht der bekannten go2rtc-Preload-Einschränkung und ist kein `stream_proxy`-Fehler. Die Offer-Änderung ist nicht gegen ein reales Gerät getestet; `enable_webrtc` bleibt standardmäßig aus. Keine Tokens, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Code, Doku oder Logs.

</details>

---

## [0.4.26] - 2026-11-29

### English

- **Core point (HLS proxy):** the local HLS proxy remains the supported and effective main path for the live image. All changes in this version – device-type sensor, Xtend camera detection and the optional WebRTC hardening – leave that path unchanged; `stream_proxy.py` is unchanged against `origin/main`. The native WebRTC path is experimental and off by default.
- Version assignment: `v0.4.25` is already published on GitHub as a pure CodeQL maintenance release (removal of unused `_LOGGER` definitions, 248 tests). Those changes are carried over here; this state is therefore tracked as `0.4.26` and is not published under the already assigned number.
- Device description: the integration reads `product_name` from the device list and uses it for `model`, matching the official HA Tuya integration; `model_id` remains `product_id`. A new diagnostic sensor "Device type" shows the official Tuya category code and a DE/EN readable label (e.g. `sp` → "Camera"). It remains available even when a device is offline. Existing entity IDs, unique IDs, device identifiers and automations are unchanged; the new unique ID is `{device.id}_device_type`.
- Xtend mapping: all relevant Xtend Tuya capabilities are prioritized in the new DE/EN [feature matrix](docs/xtend-feature-matrix.md). Cause of the gap: Xtend recognizes video-capable devices not only via `sp` but also via `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` and IPC DPS codes. Fix: `camera.py` checks those categories and six DPS codes additively; risky Xtend features (auth-disabling HTTP debug view, raw diagnostics with `local_key`, cloud DP mutation, multi-account) remain deliberately excluded. Risk: devices with an IPC code gain an additional camera entity; existing entity IDs, unique IDs, device identifiers and automations remain unchanged. Result: 12 new regression tests, complete DE/EN matrix, HLS main path unchanged.
- WebRTC: experimental native HA WebRTC path using `accessid`/`secret` login, cloud WebRTC configuration, IPC MQTT hub and SDP helpers derived from the official documentation, `webrtc-demo-go` and Xtend Tuya. The path is **off by default** from 0.4.26 (`enable_webrtc` option), so the HLS proxy remains the effective main path. An answer timeout now emits `WebRTCError` so HA can fall back to HLS; MQTT preparation runs in the background instead of blocking camera setup. Browser and camera candidates are buffered separately instead of being echoed to the wrong side. Live probe with the option enabled: Xtend's reference camera answers with `answer=1`, `candidate=12`; our offers reach the MQTT hub (`rc=0`, `topic count=1`, `failures=0`) but no SDP answer and no IPC downlink arrive. `stream_type=1` as a cause probe changed nothing. The officially documented user/device endpoint (`/v1.0/users/{uid}/devices/{id}/webrtc-configs`) was also tested live and rejected for this custom project (`TuyaApiError`, no code); the device endpoint remains the only working one. The answer timeout was delivered live as `WebRTCError("Tuya did not answer")` instead of leaving the player hanging. Therefore no continuous pan-camera approval; the WebRTC path is not approved as stable.
- WebRTC delegation: the overridden HA hooks `async_handle_async_webrtc_offer`, `async_on_webrtc_candidate` and `close_webrtc_session` now call the HA base implementation when Tuya signalling is disabled or not prepared. Before the fix our camera blocked every go2rtc offer with `Tuya WebRTC is not available`; afterwards this error no longer appeared. Two regression tests cover delegation.
- Risk: the WebRTC path has no effect while Tuya does not answer; go2rtc can still show a 500 preload for cameras without an active WebRTC path. A 10.5-minute soak with a CDP tab left in the background, initially read as a stream regression, lost the player from about 111 s onward and then returned 404 for the masked HA HLS playlist. That was a measurement artifact rather than a proxy fault; the corrected foreground soak passed (see the separate "Continuous operation" item). Continuous PAN approval remains tied to the final gate. The device model depends on whether the project supplies `product_name`; otherwise `product_id` is the fallback. The wallbox stays read-only; no write commands are sent.
- Continuous operation (0.4.26, diagnosis without code change): the earlier dropouts were caused by a CDP harness without `Page.bringToFront`: the tab stayed in the background, the browser throttled playback, and HA's `OUTPUT_IDLE_TIMEOUT = 30` stopped the stream worker after inactivity; the subsequent 404 came from the expired playlist. Fix: the probe now brings the tab to the front, sets focus and visibility, and plays actively; the HA log levels (`tuya_project_cloud`, `stream`) were reset to `DEFAULT` after the probe. Risk: a background or unfocused browser remains a real use case that HA regulates via its idle timeout; the integration cannot force it. Result: a 10.5-minute soak with 125 ticks, continuously `visibilityState="visible"` and `focus=true`, `withVideo=125`, `playingTicks=125`, `timeResets=0`, `maxTime=151.81 s`, no 404 and no console errors. A five-minute playlist probe with a manually kept-alive `fetch(inst.url)` additionally confirmed 57/57 ticks with HTTP 200, `seq` 6→39, `dseq=0` and `discontinuities=0`. `stream_proxy.py` is unchanged against `origin/main`; the local WebRTC/device-type changes do not affect the HLS main path.
- Quality: 286 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. New tests cover device description, Xtend camera detection, API, WebRTC signalling, the opt-in default, the HLS fallback capability, delegation to HA's provider and SDP helpers. The `claude-sonnet-5-5` final gate rejected a stable release with WebRTC enabled by default; the blocking points (opt-in, candidate buffer, timeout error, background setup, version range for `paho-mqtt`, capability flag) are now addressed. An old MQTT client is also stopped before a rebuild, and a late disconnect callback from an old client is ignored. Masked live diagnostics contain no tokens, `local_key`, UID, stream URLs or raw device IDs in logs/docs.

<details>
<summary>Deutsch</summary>

### Deutsch

- **Kernpunkt (HLS-Proxy):** Der lokale HLS-Proxy bleibt der unterstützte und wirksame Hauptpfad für das Livebild. Alle Änderungen dieser Version – Gerätetyp-Sensor, Xtend-Kameraerkennung und die optionalen WebRTC-Härtungen – lassen diesen Pfad unverändert; `stream_proxy.py` ist gegenüber `origin/main` nicht geändert. Der native WebRTC-Pfad ist experimentell und standardmäßig aus.
- Versionszuordnung: `v0.4.25` ist auf GitHub bereits als reines CodeQL-Wartungsrelease veröffentlicht (Entfernung ungenutzter `_LOGGER`-Definitionen, 248 Tests). Diese Änderungen sind hier übernommen; der vorliegende Stand wird deshalb als `0.4.26` geführt und nicht unter der bereits vergebenen Nummer veröffentlicht.
- Gerätebeschreibung: Die Integration liest `product_name` aus der Geräteliste und setzt damit `model` wie die offizielle HA-Tuya-Integration; `model_id` bleibt `product_id`. Ein neuer diagnostischer Sensor „Gerätetyp“ zeigt den offiziellen Tuya-Kategorie-Code und eine DE/EN-Lesebezeichnung (z. B. `sp` → „Kamera“). Er bleibt auch bei offline-Geräten verfügbar. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen sind unverändert; neue Unique-ID `{device.id}_device_type`.
- Xtend-Abbildung: Alle relevanten Xtend-Tuya-Fähigkeiten sind in der neuen DE/EN-[Feature-Matrix](docs/xtend-feature-matrix.md) priorisiert. Ursache der Lücke: Xtend erkennt videofähige Geräte nicht nur über `sp`, sondern auch über `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` und IPC-DPS-Codes. Lösung: `camera.py` prüft diese Kategorien und sechs DPS-Codes rein additiv; riskante Xtend-Funktionen (auth-deaktivierender HTTP-Debug-View, Rohdiagnostik mit `local_key`, Cloud-DP-Mutation, Multi-Account) bleiben bewusst ausgeschlossen. Risiko: Geräte mit IPC-Code erhalten zusätzlich eine Kamera-Entität; bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen bleiben unverändert. Ergebnis: 12 neue Regressionstests, vollständige DE/EN-Matrix, HLS-Hauptpfad unverändert.
- WebRTC: Experimenteller nativer HA-WebRTC-Pfad mit `accessid`/`secret`-Anmeldung, Cloud-WebRTC-Config, IPC-MQTT-Hub und SDP-Helper nach offizieller Doku, `webrtc-demo-go` und Xtend Tuya. Der Pfad ist ab 0.4.26 **standardmäßig aus** (Option `enable_webrtc`); der HLS-Proxy bleibt damit der wirksame Hauptpfad. Der Answer-Timeout meldet jetzt einen `WebRTCError`, damit HA auf HLS zurückfallen kann; die MQTT-Vorbereitung läuft im Hintergrund und blockiert den Kamerasetup nicht. Browser- und Kamera-Kandidaten werden getrennt gepuffert, statt in die jeweils falsche Richtung gespiegelt zu werden. Live-Probe mit aktivierter Option: Die Referenzkamera von Xtend antwortet mit `answer=1`, `candidate=12`; unsere Offers erreichen den MQTT-Hub (`rc=0`, `topic count=1`, `failures=0`), aber es kommt keine SDP-Antwort und kein IPC-Downlink zurück. `stream_type=1` als Ursachenprobe änderte nichts. Auch der offiziell dokumentierte User/Device-Endpunkt (`/v1.0/users/{uid}/devices/{id}/webrtc-configs`) wurde live geprüft und für dieses Custom-Projekt verworfen (`TuyaApiError`, kein Code); der Device-Endpunkt bleibt der einzige funktionierende. Der Answer-Timeout wurde live als `WebRTCError("Tuya did not answer")` an Home Assistant geliefert, statt den Player hängen zu lassen. Deshalb keine Dauerfreigabe für PAN; der WebRTC-Pfad ist nicht als stabil freigegeben.
- WebRTC-Delegation: Die überschriebenen HA-Hooks `async_handle_async_webrtc_offer`, `async_on_webrtc_candidate` und `close_webrtc_session` rufen bei deaktivierter oder nicht vorbereiteter Tuya-Signalisierung jetzt die HA-Basisimplementierung auf. Vorher blockierte unsere Kamera jeden go2rtc-Offer mit `Tuya WebRTC is not available`; nach dem Fix traten keine derartigen Fehler mehr auf. Zwei Regressionstests sichern die Delegation.
- Risiko: Der WebRTC-Pfad ist wirkungslos, solange Tuya nicht antwortet; go2rtc kann bei Kameras ohne aktiven WebRTC-Pfad weiterhin einen 500er-Preload anzeigen. Ein zunächst als Stream-Regression gedeuteter 10,5-Minuten-Soak mit im Hintergrund liegendem CDP-Tab verlor den Player ab ~111 s und lieferte danach 404 auf die maskierte HA-HLS-Playlist. Das war ein Messartefakt, kein Proxy-Fehler; der korrigierte Vordergrund-Soak lief fehlerfrei durch (eigener Punkt „Dauerbetrieb“). Die PAN-Dauerfreigabe bleibt an den Final Gate gebunden. Das Gerätemodell hängt davon ab, ob das Projekt `product_name` liefert; sonst gilt `product_id` als Fallback. Die Wallbox bleibt read-only; es werden keine Schreibbefehle gesendet.
- Dauerbetrieb (0.4.26, Diagnose ohne Code-Änderung): Ursache der früheren Abbrüche war ein CDP-Harness ohne `Page.bringToFront`: Der Tab lief im Hintergrund, der Browser drosselte die Wiedergabe, und HAs `OUTPUT_IDLE_TIMEOUT = 30` beendete den Streamworker nach Inaktivität; die anschließenden 404 kamen von der abgelaufenen Playlist. Lösung: Die Sonde öffnet den Tab im Vordergrund, setzt Fokus und Sichtbarkeit und spielt aktiv ab; die HA-Logstufen (`tuya_project_cloud`, `stream`) wurden nach der Probe auf `DEFAULT` zurückgesetzt. Risiko: Ein im Hintergrund liegender oder nicht fokussierter Browser bleibt ein realer Anwendungsfall, den HA selbst über den Idle-Timeout regelt; die Integration kann ihn nicht erzwingen. Ergebnis: 10,5-Minuten-Soak mit 125 Proben, durchgehend `visibilityState="visible"`, `focus=true`, `withVideo=125`, `playingTicks=125`, `timeResets=0`, `maxTime=151,81 s`, keine 404, keine Konsolenfehler. Eine 5-Minuten-Playlist-Sonde mit manuell wach gehaltenem `fetch(inst.url)` bestätigte zusätzlich 57/57 Proben mit HTTP 200, `seq` 6→39, `dseq=0`, `discontinuities=0`. `stream_proxy.py` ist gegenüber `origin/main` unverändert; die lokalen WebRTC-/Gerätetyp-Änderungen haben keinen Einfluss auf den HLS-Hauptpfad.
- Qualität: 286 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Neue Tests für Gerätebeschreibung, Xtend-Kameraerkennung, API, WebRTC-Signalisierung, Opt-in-Standard, HLS-Fallback-Capability, Delegation an den HA-Provider und SDP-Helper. Drei UX-Runden mit aktivem HLS-Player waren grün. Der Final Gate mit `claude-sonnet-5-5` lehnte ein stabiles Release mit standardmäßig aktivem WebRTC ab; die blockierenden Punkte (Opt-in, Kandidatenpuffer, Timeout-Fehler, Hintergrund-Setup, Versionsbereich für `paho-mqtt`, Capability-Flag) sind jetzt umgesetzt. Zusätzlich wird ein alter MQTT-Client vor dem Neuaufbau gestoppt und ein verspäteter Disconnect-Callback eines alten Clients ignoriert. Maskierte Live-Diagnosen ohne Tokens, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Logs/Doku.

</details>

---

## [0.4.25] - 2026-11-29

### English

- Maintenance release with no change to entities, stream path, encryption or automations: the unused `_LOGGER` definitions in `api.py` and `config_flow.py` were removed together with the now redundant `import logging` lines. This resolves two CodeQL `note` alerts.
- The third alert (`coordinator.py`: `DataUpdateCoordinator` allegedly unused) is a false positive: the symbol is the generic base class of the class in the same file. It is documented with a short comment; the symbol remains unchanged.
- Quality: `ruff check`, `ruff format --check` and `git diff --check` clean, 248 tests passing. No runtime behaviour changed, no live/hardware access in this release.

<details>
<summary>Deutsch</summary>

### Deutsch

- Wartungsrelease ohne Änderung an Entitäten, Streampfad, Verschlüsselung oder Automatisierungen: Die ungenutzten `_LOGGER`-Definitionen in `api.py` und `config_flow.py` wurden samt der dann überflüssigen `import logging`-Zeilen entfernt. Damit sind zwei CodeQL-`note`-Alerts behoben.
- Der dritte Alert (`coordinator.py`: `DataUpdateCoordinator` angeblich ungenutzt) ist ein False Positive: Das Symbol ist die generische Basisklasse der Klasse in derselben Datei. Er ist mit einem Kurzkommentar dokumentiert; das Symbol bleibt unverändert.
- Qualität: `ruff check`, `ruff format --check` und `git diff --check` sauber, 248 Tests grün. Kein Laufzeitverhalten geändert, kein Live-/Hardwarezugriff in diesem Release.

</details>

---

## [0.4.24] - 2026-11-29

### English

- The eight-minute soak after 0.4.23 showed recurring 15-second stalls from about 260 s onward; the quality gate withheld release approval. Code cause: the majority check already accepted two identical fragments out of three known segments (`2 * 2 > 3`). Tuya starts an allocation with up to two 1920x1080 main-stream fragments before the 640x360 sub-stream segments follow, so the wrong format could be pinned by the worker. In addition, the 10-second fallback only stopped waiting without setting the target format, leaving format filtering permanently inactive.
- Fix: a target format is now accepted either when all known fragments share one format (at least two) or when one format occurs at least three times, outranks every other format and is also the newest fragment. After 10 seconds the newest readable format is always selected, even when segments are already in the window. Segments without a readable PMT video entry remain unadvertised. Token routes, encryption, audio removal, rebase logic, entity/unique IDs, device identifiers and automations are unchanged; the wallbox stays read-only.
- Risk: a start with two main-stream and one sub-stream fragment waits up to 10 seconds for further sub-stream segments. A genuine provider format switch is adopted only after a new majority forms. A segment with a temporarily unreadable PMT is skipped until the next poll.
- Quality: new regression tests `test_two_main_stream_fragments_do_not_pin_video_format`, `test_format_timeout_resolves_to_latest_readable_segment` and `test_unknown_video_config_segment_is_not_advertised`. 248 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Short UI samples and three UX rounds passed; the eight-minute soak, however, remained worse than 0.4.23 with 19/47 stalled intervals and `readyState=4` in 11/48. The quality gate withheld approval; a subsequent throughput measurement located the remaining throttling in the HA stream/HLS path. A single-camera follow-up measured 101 distinct proxy segments in 180 s against 24 published HA sequences; DTS chains stayed continuous and there were no worker restarts. No further changes were made. All results are documented in DE/EN release notes.

<details>
<summary>Deutsch</summary>

### Deutsch

- Der 8-Minuten-Soak nach 0.4.23 zeigte wiederkehrende 15-s-Stalls ab etwa 260 s; das Quality Gate lehnte die Dauerfreigabe ab. Ursache im Code: Die Mehrheitsprüfung akzeptierte bereits zwei gleiche Fragmente bei drei bekannten Segmenten (`2 * 2 > 3`). Tuya startet eine Allokation aber mit bis zu zwei 1920×1080-Mainstream-Fragmenten, bevor die 640×360-Substream-Segmente folgen. Damit konnte das falsche Format als Ziel gesetzt und vom Worker dauerhaft gehalten werden. Zusätzlich beendete der 10-s-Fallback nur das Warten, ohne das Zielformat zu setzen; die Formatfilterung blieb dann dauerhaft inaktiv.
- Lösung: Ein Zielformat gilt jetzt entweder, wenn alle bekannten Fragmente dasselbe Format haben (mindestens zwei), oder wenn ein Format mindestens dreimal vorkommt, häufiger als jedes andere ist und zugleich das neueste Fragment ist. Nach Ablauf von 10 s wird immer das neueste lesbare Format gesetzt – auch wenn bereits Segmente im Fenster liegen. Segmente ohne lesbaren PMT-Videoeintrag werden weiterhin nicht bekannt gegeben. Token-Routen, Verschlüsselung, Audioentfernung, Rebase-Logik, Entity-/Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Bei einem Start mit zwei Mainstream- und einem Substream-Fragment wartet der Proxy bis zu 10 s auf weitere Substream-Segmente. Ein echter Anbieterformatwechsel wird erst nach neuer Mehrheit übernommen. Ein Segment mit vorübergehend unlesbarem PMT wird bis zum nächsten Poll übersprungen.
- Qualität: Neue Regressionstests `test_two_main_stream_fragments_do_not_pin_video_format`, `test_format_timeout_resolves_to_latest_readable_segment` und `test_unknown_video_config_segment_is_not_advertised`. 248 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-Kurzproben und drei UX-Runden grün; der 8-Minuten-Soak blieb jedoch mit 19/47 Stall-Intervallen und `readyState=4` in 11/48 hinter 0.4.23 zurück. Das Quality Gate lehnte die Freigabe ab; die anschließende Durchsatzmessung grenzte die Drosselung im HA-Stream-/HLS-Pfad ein. Die Einzelkamera-Nachmessung ergab 101 verschiedene Segmente in 180 s aus dem Proxy gegen 24 veröffentlichte HA-Sequenzen; DTS-Ketten blieben kontinuierlich, es gab keine Worker-Neustarts. Weitere Änderungen erfolgten nicht. Alle Ergebnisse DE/EN in den Release Notes.

</details>

---

## [0.4.23] - 2026-11-29

### English

- Live verification after 0.4.22 showed that the majority check requiring three known segments can be too late for the **first** playlist window: at the start of an allocation Tuya sometimes serves only a single 1920x1080 main-stream fragment. FFmpeg adopts it as the first video stream object; the following 640x360 sub-stream segments do arrive, but HA keeps demuxing the frozen `streams.video[0]`. The PMT fingerprint reliably separates the formats (`fd03698c` = sub stream, `395eac75` = main stream), but it became effective only after advertising.
- Fix: while the first window has no clear format majority, the proxy serves an empty live playlist and marks the first real segment as a discontinuity. As soon as two segments share a format or the established three-segment majority applies, the target format is set. Segments with a different fingerprint are then removed from the window. A 10-second fallback prevents a permanently tiny window from blocking the stream. Token routes, encryption, audio removal, rebase logic, entity/unique IDs, device identifiers and automations are unchanged; the wallbox stays read-only.
- Risk: stream start can be delayed by up to 10 seconds when Tuya serves only one format fragment. During that time the playlist is empty but valid. A genuine provider format switch is adopted only after a new majority forms.
- Quality: new regression tests `test_first_playlist_waits_for_clear_video_format` and `test_known_wrong_format_segment_leaves_the_window`. 245 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Short UI samples of the pan camera and door viewer were green; the eight-minute soak, however, showed 15-second stalls from about 260 s and `readyState=4` in only 10/32 samples. The `claude-sonnet-5-5` quality gate withheld release approval; details are in the release notes.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Live-Prüfung nach 0.4.22 zeigte, dass die Mehrheitsprüfung ab drei bekannten Segmenten für das **erste** Playlist-Fenster zu spät sein kann: Tuya liefert zu Beginn einer Allokation gelegentlich nur ein einzelnes 1920×1080-Mainstream-Fragment. FFmpeg übernimmt dieses als erstes Video-Stream-Objekt; die anschließenden 640×360-Substream-Segmente erscheinen zwar, HA demuxt aber weiterhin das eingefrorene `streams.video[0]`. Der PMT-Fingerprint trennt die Formate zuverlässig (`fd03698c` = Substream, `395eac75` = Mainstream), wurde aber erst nach dem Advertising wirksam.
- Lösung: Solange im ersten Fenster noch keine klare Format-Mehrheit vorliegt, gibt der Proxy eine leere Live-Playlist heraus und markiert das erste echte Segment als Diskontinuität. Sobald zwei Segmente dasselbe Format zeigen oder die bewährte Drei-Segment-Mehrheit greift, wird das Zielformat gesetzt. Segmente mit abweichendem Fingerprint werden danach aus dem Fenster entfernt. Ein 10-Sekunden-Fallback verhindert, dass ein dauerhaft kleines Fenster den Stream blockiert. Token-Routen, Verschlüsselung, Audioentfernung, Rebase-Logik, Entity-/Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Der Stream-start verzögert sich um bis zu 10 Sekunden, wenn Tuya nur ein Formatfragment liefert. In dieser Zeit ist die Playlist leer, aber gültig. Ein echter Formatwechsel des Anbieters wird erst nach erneuter Mehrheitsbildung übernommen.
- Qualität: Neue Regressionstests `test_first_playlist_waits_for_clear_video_format` und `test_known_wrong_format_segment_leaves_the_window`. 245 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-Kurzproben von PAN und Türspion grün; der 8-Minuten-Soak zeigte jedoch 15-s-Stalls ab ~260 s und `readyState=4` nur in 10/32 Proben. Das Quality Gate mit `claude-sonnet-5-5` lehnte die Dauerfreigabe ab; Details stehen in den Release Notes.

</details>

---

## [0.4.22] - 2026-11-29

### English

- Forensics after 0.4.21 exposed a second video-stream layer: every new Tuya allocation starts with a 1920x1080/29.97 fps main-stream fragment, followed by 640x360/15 fps sub-stream segments. The proxy mixed both formats in one window. FFmpeg created a second video-stream object, while HA keeps the `streams.video[0]` object captured at worker start and then demuxes only that one. The result was a frozen HA playlist at three segments and a pan player without a picture.
- Fix: the proxy reads the PMT video entry of each newly visible segment once and caches it per signed URL. As soon as a clear majority exists in the four-segment window, segments with a different video format are excluded from the local playlist. The very first advertised window therefore contains only the format HA will keep demuxing. Token routes, encryption, audio removal, rebase logic, entity/unique IDs, device identifiers and automations are unchanged; the wallbox stays read-only.
- Risk: fewer than four segments may be visible temporarily; the playlist is shorter but consistent. A provider switching formats would not advertise the new format until it becomes the majority. The extra read per new segment is one-off and cached.
- Quality: new regression tests cover PMT fingerprints and a main-stream fragment hidden already in the first window. 243 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. UI, demux, stream and soak results are documented in the release notes after installation.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Forensik nach 0.4.21 zeigte eine zweite Video-Stream-Ebene: Jede neue Tuya-Allokation startet mit einem 1920×1080/29,97-fps-Mainstream-Fragment, danach folgen 640×360/15-fps-Substream-Segmente. Der Proxy mischte beide Formate in einem Fenster. FFmpeg legte dafür ein zweites Video-Stream-Objekt an; HA merkt sich beim Worker-Start aber `streams.video[0]` und demuxte danach nur noch dieses. Ergebnis war eine eingefrorene HA-Playlist bei drei Segmenten und ein PAN-Player ohne Bild.
- Lösung: Der Proxy liest den PMT-Videoeintrag jedes frisch sichtbaren Segments einmalig und cachet ihn pro signierter URL. Sobald eine klare Mehrheit im Vier-Segment-Fenster vorliegt, werden Segmente mit abweichendem Videoformat aus der lokalen Playlist ausgeschlossen. Damit enthält schon das erste ausgelieferte Fenster ausschließlich das Format, das HA anschließend demuxt. Token-Routen, Verschlüsselung, Audioentfernung, Rebase-Logik, Entity-/Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Zeitweise sind weniger als vier Segmente sichtbar; die Playlist bleibt dadurch kürzer, aber konsistent. Ein formatwechselnder Anbieter würde bis zur erneuten Mehrheitsbildung keine Segmente des neuen Formats anbieten. Der zusätzliche Lesevorgang pro neuem Segment ist einmalig und gecacht.
- Qualität: Neue Regressionstests für PMT-Fingerprints und für ein bereits im ersten Fenster ausgeblendetes Mainstream-Fragment. 243 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-, Demux-, Stream- und Soak-Ergebnis werden nach Installation in den Release Notes dokumentiert.

</details>

---

## [0.4.21] - 2026-11-28

### English

- Live verification of 0.4.20 confirmed the mixed DTS bases but exposed the next layer: the offset stayed cached per allocation. The first segment of a generation correctly started at `target` (`9755427`), while a later segment of the same generation with raw DTS `0` started at the offset itself (`9617907`) – a 1.07 s regression. The pan player still only reached `readyState=2` and then `hls:false`.
- Fix: the rebase offset is no longer cached per generation; it is computed **per segment** from that segment's own raw DTS and a monotonic target. The target is the maximum of the playlist reference, DTS measured in the window and the global counter, plus one frame. The per-generation offset cache and the skip for older generations are removed; cached segment bodies stay deterministic.
- Risk: recomputing the target per segment can create small forward gaps; those are harmless for HA while backwards jumps are excluded. The extra calculation per segment is negligible. Token routes, encryption, audio removal, entity/unique IDs and automations are unchanged; the wallbox stays read-only.
- Quality: new regression test `test_rebase_uses_per_segment_delta_for_mixed_raw_bases` for raw DTS bases `137520` and `0` in the same generation. 240 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. UI, stream and soak results are documented in the release notes after installation.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Live-Prüfung von 0.4.20 bestätigte die gemischten DTS-Basen, zeigte aber die nächste Ebene: Der Offset blieb pro Allokation gecacht. Das erste Segment einer Generation startete korrekt bei `target` (`9755427`), ein späteres Segment derselben Generation mit rohem DTS `0` jedoch beim Offset selbst (`9617907`) – ein Rücksprung von 1,07 s. Der PAN-Player erreichte weiterhin nur `readyState=2` und danach `hls:false`.
- Lösung: Der Rebase-Offset wird nicht mehr pro Generation gecacht, sondern **pro Segment** aus dessen eigenem rohen DTS und einem monotonen Ziel berechnet. Das Ziel ist das Maximum aus Playlist-Referenz, im Fenster gemessenen DTS und globalem Zähler plus ein Frame. Der generationsweise Offset-Cache und das Überspringen älterer Generationen entfallen; zwischengespeicherte Segment-Bodies bleiben deterministisch.
- Risiko: Durch die erneute Zielberechnung je Segment können kleine Vorwärtslücken entstehen; die sind für HA harmlos, Rücksprünge werden ausgeschlossen. Die zusätzliche Berechnung pro Segment ist vernachlässigbar. Token-Routen, Verschlüsselung, Audioentfernung, Entity-/Unique-IDs und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Neuer Regressionstest `test_rebase_uses_per_segment_delta_for_mixed_raw_bases` für rohe DTS-Basen `137520` und `0` in derselben Generation. 240 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-, Stream- und Soak-Ergebnis werden nach Installation in den Release Notes dokumentiert.

</details>

---

## [0.4.20] - 2026-11-28

### English

- Live forensics after 0.4.19 identified the real trigger of the DTS regressions: the offset of a new allocation was derived from the **first requested segment**. Tuya often serves that fragment with PCR but before any video PES exists (`first=137520`), while the completed video segments of the same allocation start at raw DTS `0`. The cached offset therefore shifted the finished segment exactly `137520` ticks too low; HA measured two regressions per 90 s and the pan player never became stable.
- Fix: `pes_timestamps()` separates real PES DTS values from the PCR fallback. The rebase offset is now calculated only from the first video DTS; PCR-only fragments are refetched up to six times at 0.4 s intervals and are never cached. Verification of the patched segment still uses `timestamps()` so the delivered timeline remains monotonic. Token routes, encryption, audio removal, entity/unique IDs and automations are unchanged; the wallbox stays read-only.
- Risk: an incomplete segment delays the response by at most 2.4 s; if it still has no video PES after all attempts it stays unpatched and uncached. That is preferable to a permanently wrong offset for the whole allocation.
- Quality: new regression tests `test_pes_timestamps_ignores_pcr_only_fragments` and `test_rebase_retries_pcr_only_segment_before_setting_offset`. 239 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean.
- Live-Ergebnis / Live result: ❌ Der Offset blieb generationsweise gecacht; Segment 50 startete bei `9755427`, Segment 53 derselben Allokation bei `9617907` (Rücksprung 1,07 s). PAN-Player: `readyState=2`, `currentTime≈6 s`, danach `hls:false`. Forensik führte zu 0.4.21.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Live-Forensek nach 0.4.19 zeigte den eigentlichen Auslöser der DTS-Rücksprünge: Der Offset einer neuen Allokation wurde aus dem **ersten angeforderten Segment** berechnet. Tuya liefert dieses Segment oft als unvollständiges Fragment mit PCR, aber noch ohne Video-PES (`first=137520`), während die vollständigen Videosegmente derselben Allokation roh bei DTS `0` beginnen. Der gecachte Offset verschob das fertige Segment deshalb um genau `137520` Ticks zu tief; HA zählte pro 90 s zwei Rücksprünge und der PAN-Player blieb ohne stabiles Bild.
- Lösung: `pes_timestamps()` trennt echte PES-DTS-Werte vom PCR-Fallback. Der Rebase-Offset wird ausschließlich aus dem ersten Video-DTS berechnet; PCR-only-Fragmente werden bis zu sechsmal im Abstand von 0,4 s erneut geholt und nie gecacht. Die Prüfung des gepatchten Segments bleibt bei `timestamps()`, damit die ausgelieferte Timeline weiterhin monotonic ist. Token-Routen, Verschlüsselung, Audioentfernung, Entity-/Unique-IDs und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Ein unvollständiges Segment verzögert die Antwort um maximal 2,4 s; enthält es nach allen Versuchen weiterhin kein Video-PES, bleibt es ungepatcht und wird nicht gecacht. Das ist besser als ein dauerhaft falscher Offset für die gesamte Allokation.
- Qualität: Neue Regressionstests `test_pes_timestamps_ignores_pcr_only_fragments` und `test_rebase_retries_pcr_only_segment_before_setting_offset`. 239 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-, Stream- und Soak-Ergebnis werden nach Installation in den Release Notes dokumentiert.

</details>

---

## [0.4.19] - 2026-11-28

### English

- The 0.4.18 clamp against `state.next_dts` never fired live: that counter lagged behind DTS already served from other positions of the four-segment window. The new DEBUG evidence showed `reference` consistently below actually served DTS, and the demux measurement still found three ~1.45 s regressions per 90 s.
- Fix: the offset of a new allocation is now clamped against the **maximum of all DTS measured in the window** plus one frame (`first_dts`, `last_dts` and `next_dts`, compared across the 33-bit wrap). The playlist reference is only used when it is higher. The DEBUG record now also reports `next_dts` and `highest` — still numbers only, no URLs or tokens.
- Quality: new regression test `test_rebase_uses_sibling_window_dts_not_only_counter`. 237 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean.
- Live result: ❌ the demux still counted two regressions per 90 s (`~(28.83|59.84)s`, delta `1_463_280` ticks). The pan player only reached `readyState=2` at `currentTime≈6 s`, then `hls:false` and WebRTC without video. Forensics traced the offset error to exactly `137520` ticks; this led to 0.4.20.

<details>
<summary>Deutsch</summary>

### Deutsch

- Der 0.4.18-Clamp gegen `state.next_dts` griff live nie: Der Zähler blieb hinter den DTS zurück, die bereits aus anderen Positionen des vier Segmente breiten Fensters ausgeliefert worden waren. Der neue DEBUG-Nachweis zeigte `reference` stets unterhalb der tatsächlich geservten DTS; die Demux-Messung fand weiterhin drei Rücksprünge von ~1,45 s pro 90 s.
- Lösung: Der Offset einer neuen Allokation wird jetzt gegen das **Maximum aller im Fenster gemessenen DTS** plus ein Frame abgesichert (`first_dts`, `last_dts` und `next_dts`, 33-Bit-vergleichbar). Die Playlist-Referenz wird nur übernommen, wenn sie höher liegt. Der DEBUG-Eintrag enthält nun zusätzlich `next_dts` und `highest` – weiterhin reine Zahlen ohne URLs oder Tokens.
- Qualität: Neuer Regressionstest `test_rebase_uses_sibling_window_dts_not_only_counter`. 237 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber.
- Live-Ergebnis: ❌ Der Demux zählte weiterhin zwei Rücksprünge pro 90 s (`~(28.83|59.84)s`, Differenz `1_463_280` Ticks). Der PAN-Player erreichte nur `readyState=2` bei `currentTime≈6 s`, danach `hls:false` und WebRTC ohne Video. Die Forensik wies den Offset-Fehler um genau `137520` Ticks nach; daraus entstand 0.4.20.

</details>

---

## [0.4.18] - 2026-11-28

### English

- Measuring the live served segments showed that 0.4.17 did not remove the DTS regressions: at every allocation boundary the first segment of the new generation started 1.5–7.5 s too low and all following segments continued from that value. Cause: the offset is computed once per generation from the playlist reference of the first segment. That reference can trail the global maximum DTS already delivered to HA because HA skips segments, so their `last_dts` is never measured.
- Fix: before computing a new per-generation offset, the reference is clamped against `state.next_dts` (highest actually served DTS plus one frame). A lagging playlist reference is replaced by that global maximum; a segment whose raw DTS is already ahead keeps an offset of zero. A new DEBUG record reports generation, position, reference, raw DTS, target and offset — numbers only, no URLs or tokens.
- Quality: new regression test `test_rebase_never_drops_below_served_maximum` covers a reference behind the maximum. 236 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean.
- Live result: ❌ the clamp against `state.next_dts` never fired; the demux measurement found three ~1.45 s regressions per 90 s. The pan player never obtained a stable HLS picture.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Messung der live ausgelieferten Segmente zeigte, dass 0.4.17 die DTS-Rücksprünge nicht beseitigt: An jeder Allokationsgrenze startete das erste Segment der neuen Generation 1,5–7,5 s zu tief, alle folgenden liefen dann von diesem zu tiefen Wert weiter. Ursache: Der Offset wird pro Generation nur einmal aus der Playlist-Referenz des ersten Segments berechnet. Diese Referenz kann hinter dem global bereits an HA ausgelieferten Maximal-DTS zurückbleiben, weil HA Segmente überspringt und deren `last_dts` daher nie gemessen wird.
- Lösung: Bevor ein neuer generationsweiser Offset berechnet wird, wird die Referenz gegen `state.next_dts` (höchster tatsächlich ausgelieferter DTS plus ein Frame) abgesichert. Liegt die Playlist-Referenz dahinter, gewinnt das globale Maximum; liegt die Roh-DTS des Segments bereits darüber, bleibt der Offset null. Ein neuer DEBUG-Eintrag dokumentiert Generation, Position, Referenz, Roh-DTS, Ziel und Offset – ausschließlich Zahlen, ohne URLs oder Tokens.
- Qualität: Neuer Regressionstest `test_rebase_never_drops_below_served_maximum` für eine hinter dem Maximum liegende Referenz. 236 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber.
- Live-Ergebnis: ❌ Der Clamp gegen `state.next_dts` griff nicht; die Demux-Messung fand drei Rücksprünge von etwa 1,45 s pro 90 s. Der PAN-Player blieb ohne stabiles HLS-Bild.

</details>

---

## [0.4.17] - 2026-11-28

### English

- Live verification of 0.4.16 showed the approach did not work: the proxy playlist advanced cleanly (`MEDIA-SEQUENCE` 7 → 36), but a 90 s DTS measurement still found three backwards jumps at discontinuity boundaries (dseq 4→5, 5→6, 6→7) and the pan player switched from HLS to WebRTC without video after ~40 s. Cause: the 0.4.16 reference was read at playlist generation time from segments the client had never fetched. Their `last_dts` was `None`, so the reference came from an older, already fetched segment and lagged behind the visible playlist.
- Fix: every segment now carries a reference derived from **playlist order**: the previous segment's measured last DTS plus one frame, otherwise the position predicted from `#EXTINF`. During rebase the measured DTS of the immediately preceding segment takes precedence. The reference is therefore independent of whether the client skips, caches or never fetches segments; small gaps are harmless while backwards jumps are excluded. Token routes, encryption, audio removal and entity/device identities are unchanged; the wallbox stays read-only.
- Quality: two regression tests cover the skipped segment block and a never-fetched segment. 235 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean.
- Live result: ❌ the playlist advanced cleanly (`MEDIA-SEQUENCE` 7 → 36), but the 90 s DTS measurement found three regressions at every discontinuity (1.5–7.5 s); the pan player switched to WebRTC without video after ~40 s.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Live-Prüfung von 0.4.16 zeigte, dass der Ansatz nicht greift: Die Proxy-Playlist lief zwar sauber (`MEDIA-SEQUENCE` 7 → 36), aber die DTS-Messung über 90 s fand weiterhin drei Rücksprünge an den Diskontinuitätsgrenzen (dseq 4→5, 5→6, 6→7), und der PAN-Player wechselte nach ~40 s von HLS zu WebRTC ohne Video. Ursache: Der 0.4.16-Referenzwert wurde beim Erzeugen der Playlist aus Segmenten gelesen, die der Client noch nie abgerufen hatte. Ihr `last_dts` war `None`, sodass die Referenz von einem älteren, bereits abgerufenen Segment stammte und hinter der sichtbaren Playlist zurückblieb.
- Lösung: Jedes Segment trägt jetzt eine Referenz aus der **Playlist-Reihenfolge**: gemessener letzter DTS des vorherigen Segments plus ein Frame, andernfalls die aus `#EXTINF` vorhergesagte DTS-Position. Beim Rebase wird zusätzlich der gemessene DTS des direkt vorangehenden Segments bevorzugt. Damit ist die Referenz unabhängig davon, ob der Client Segmente überspringt, cacht oder nie abruft; produzierte Lücken sind harmlos, Rücksprünge ausgeschlossen. Token-Routen, Verschlüsselung, Audioentfernung und Entity-/Device-Identitäten bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Zwei Regressionstests decken den übersprungenen Segmentblock und ein nie abgerufenes Segment ab. 235 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber.
- Live-Ergebnis: ❌ Die Playlist lief sauber (`MEDIA-SEQUENCE` 7 → 36), aber die 90-s-DTS-Messung fand drei Rücksprünge an allen Diskontinuitäten (1,5–7,5 s); der PAN-Player wechselte nach ~40 s zu WebRTC ohne Video.

</details>

---

## [0.4.16] - 2026-11-28

### English

- 0.4.15 kept the HLS token and worker alive across a reload, but the pan player still disappeared after roughly 40 seconds. Live diagnostics showed a frozen HA playlist (`MEDIA-SEQUENCE:0`, three segments, no new parts) while the local Tuya playlist kept advancing. The HA worker logged `Packet corrupt` and DTS jumps of 3–5 s backwards. Cause: the proxy rebased new segments against a global `next_dts` counter that was only updated when a segment was actually fetched. When the client skipped segments or a refresh removed them from the window, the reference lagged behind the visible playlist and the next allocation's segment received a too-low DTS. HA discards packets with non-monotonic DTS, produces no new fMP4 segment, the playlist freezes, the 30 s idle timer sets `access_token = None` and the browser loses the player.
- Fix: every served segment now remembers the DTS of the last segment in the playlist window at the time the playlist was generated. The rebase offset of a new allocation is calculated against that reference instead of the fetch counter. DTS stays monotonic in playlist order even when segments are skipped or cached. Audio removal, token routes, encryption and entity/device identities are unchanged; the wallbox stays read-only.
- Quality: a new regression test simulates a skipped segment block and verifies that the next generation is not rebased below the playlist's last DTS. 234 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. UI and long-running stream verification after installation is documented in the release notes.

<details>
<summary>Deutsch</summary>

### Deutsch

- 0.4.15 hielt den HLS-Token und den Worker über einen Reload hinweg am Leben, der PAN-Player verschwand aber weiterhin nach etwa 40 Sekunden. Die Live-Diagnose zeigte eine eingefrorene HA-Playlist (`MEDIA-SEQUENCE:0`, drei Segmente, keine neuen Parts), während die lokale Tuya-Playlist normal weiterlief. Im HA-Worker traten `Packet corrupt` und DTS-Rücksprünge von 3–5 s auf. Ursache: Der Proxy rebasierte neue Segmente gegen einen globalen `next_dts`-Zähler, der nur beim tatsächlichen Abruf eines Segments aktualisiert wurde. Wenn der Client Segmente übersprang oder ein Refresh sie aus dem Fenster entfernte, hinkte die Referenz hinter der sichtbaren Playlist her und das nächste Allokationssegment erhielt einen zu niedrigen DTS. HA verwirft Pakete mit nicht monotonem DTS, erzeugt kein neues fMP4-Segment, die Playlist friert ein, der 30-s-Idle-Timer setzt `access_token = None` und der Browser verliert den Player.
- Lösung: Jedes ausgelieferte Segment merkt sich die DTS des letzten Segments aus der zum Zeitpunkt der Playlist-Erzeugung sichtbaren Fensters. Der Rebase-Offset einer neuen Allokation wird gegen diese Referenz berechnet, nicht gegen den Abrufzähler. Damit bleibt die DTS-Folge in Playlist-Reihenfolge monoton, auch wenn Segmente übersprungen oder gecacht werden. Die ferngesteuerte Audioentfernung, Token-Routen, Verschlüsselung und Entity-/Device-Identitäten bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Ein neuer Regressionstest simuliert einen übersprungenen Segmentblocks und prüft, dass die nächste Generation nicht unter den letzten DTS der Playlist rebast. 234 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.

</details>

---

## [0.4.15] - 2026-11-28

### English

- After 0.4.14, the frontend immediately received an HLS URL after a config-entry reload, but the local proxy answered the matching playlist with `404 not found`. Cause: during unload `unregister_coordinator()` removed every token route although an already running HLS worker kept requesting its old local playlist URL. In addition, HA called `Stream.stop()` without a timeout when the player became idle; a worker blocked on the upstream playlist held HA's stream lock, so the next `camera/stream` request hung until a reload.
- Fix: the proxy assigns one stable opaque token per device and re-registers it with the fresh coordinator after a reload; `restore()` revives a route still used by a worker. The integration enables HA's own `preload_stream` preference for its cameras so HA does not tear down the HLS provider through the blocking `Stream.stop()` path when playback goes idle. Masked DEBUG messages only show a token hash and the failure stage of playlist retrieval – no URL, token or key.
- Risks: `preload_stream` can start streams earlier at HA startup and keep them alive longer after reloads (slightly more CPU and network use). The preference is set when the entity is added and overrides a manual disable on every reload. Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.
- Quality: three new regression tests cover preload, route restoration and stable tokens across a reload; the existing redaction test additionally verifies that the token is not logged. 233 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. UI and long-running stream verification after installation is documented in the release notes.

<details>
<summary>Deutsch</summary>

### Deutsch

- Nach 0.4.14 erhielt das Frontend nach einem Integrations-Reload zwar sofort eine HLS-URL, der lokale Proxy lieferte die dazugehörige Playlist aber mit `404 not found`. Ursache: Beim Unload entfernte `unregister_coordinator()` alle Token-Routen, obwohl ein bereits laufender HLS-Worker seine alte lokale Playlist-URL weiter abfragte. Zusätzlich rief HA beim Inaktivwerden des Players `Stream.stop()` ohne Timeout auf; ein an der Upstream-Playlist blockierter Worker hielt das HA-Stream-Lock, sodass die nächste `camera/stream`-Anfrage bis zum Reload hängte.
- Lösung: Der Proxy vergibt je Gerät einen stabilen opaken Token und registriert ihn nach dem Reload mit dem frischen Coordinator erneut; `restore()` stellt eine noch von einem Worker genutzte Route wieder her. Die Integration aktiviert für ihre Kameras HA's eigenen `preload_stream`-Pref, damit HA den HLS-Provider beim Inaktivwerden nicht über den blockierenden `Stream.stop()`-Pfad abbaut. Maskierte DEBUG-Meldungen zeigen nur einen Token-Hash und die Abbruchstufe der Playlist-Ermittlung – keine URL, kein Token, kein Key.
- Risiken: `preload_stream` kann Streams bei HA-Start und nach Reloads früher starten und länger halten (etwas mehr CPU und Netzwerk). Der Pref wird beim Hinzufügen der Entität gesetzt und überschreibt eine manuelle Abschaltung bei jedem Neuladen. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Drei neue Regressionstests sichern Preload, Routen-Wiederherstellung und stabile Tokens über einen Reload hinweg; zusätzlich prüft der bestehende Redaction-Test, dass der Token nicht geloggt wird. 233 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.

</details>

---

## [0.4.14] - 2026-11-28

### English

- Live diagnostics from 0.4.13 showed `sync=47, packet_aligned=False`: Tuya adds 4, 8 or 12 bytes of PKCS7 padding to the AES-CBC ciphertext so its length is a multiple of 16. An MPEG-TS packet is 188 bytes, so the received 155856/162064-byte segments were not divisible by 188 and `strip_audio()` rejected them entirely. HA's FFmpeg discards the padding while decrypting; the proxy did not and reported `no audio found`.
- Fix: the proxy removes the PKCS7 padding after decryption, applies PMT/audio cleanup to the TS packets and re-appends the unchanged padding bytes before re-encryption. Length, packet count and the AES chain stay intact. Three existing regression tests now cover padding; 230 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. The UI and long-running stream verification after installation is documented in the release notes.
- Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Live-Diagnose aus 0.4.13 zeigte `sync=47, packet_aligned=False`: Tuya ergänzt den AES-CBC-Ciphertext um 4, 8 oder 12 Byte PKCS7-Padding, damit die Länge ein Vielfaches von 16 ist. Ein TS-Paket ist aber 188 Byte, sodass die empfangenen 155856-/162064-Byte-Segmente nicht durch 188 teilbar waren und `strip_audio()` sie vollständig ablehnte. HA's FFmpeg verwirft das Padding beim Entschlüsseln; der Proxy tat es nicht und meldete `no audio found`.
- Lösung: Der Proxy entfernt das PKCS7-Padding nach dem Entschlüsseln, wendet die PMT-/Audio-Bereinigung auf die TS-Pakete an und hängt die unveränderten Padding-Bytes vor dem Wiederverschlüsseln wieder an. Länge, Paketanzahl und AES-Kette bleiben erhalten. Drei bestehende Regressionstests wurden um das Padding erweitert; 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.

</details>

---

## [0.4.13] - 2026-11-28

### English

- The live diagnostics from 0.4.12 showed `HLS audio cleanup: no audio found` although fresh pan segments demonstrably contain audio. The proxy decrypted with the key/IV from allocation metadata while the client uses the key line of the playlist it is currently reading. When the allocated signature differs, the proxy decrypts garbage and `strip_audio()` sees no TS structure.
- Fix: the segment's local key line now takes priority; allocation metadata is only a fallback. DEBUG logging additionally reports the decrypted sync byte and packet alignment. No change to entity IDs, unique IDs, automations, device identifiers or write paths; the wallbox stays read-only. 230 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. The UI verification after installation is documented in the release notes.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Live-Diagnose aus 0.4.12 zeigte `HLS audio cleanup: no audio found`, obwohl frische PAN-Segmente nachweislich Audio enthalten. Der Proxy entschlüsselte mit dem Key/IV der Allokationsmetadaten, während der Client die Key-Zeile der gerade ausgelieferten Playlist verwendet. Weicht die allokierte Signatur ab, entschlüsselt der Proxy Müll und `strip_audio()` erkennt keine TS-Struktur.
- Lösung: Die lokale Key-Zeile des Segments hat jetzt Vorrang; Allokationsmetadaten dienen nur noch als Fallback. Zusätzlich protokolliert der Proxy bei DEBUG die entschlüsselte Sync-Byte- und Paketausrichtung. Keine Änderung an Entity-IDs, Unique-IDs, Automationen, Device-Identifiers oder Schreibpfaden; die Wallbox bleibt read-only. 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI-Prüfung nach Installation wird in den Release Notes dokumentiert.

</details>

---

## [0.4.12] - 2026-11-28

### English

- The partial AES handling from 0.4.11 is proven locally but still has no effect on the live pan stream. To narrow this down, the proxy adds masked `DEBUG` messages: received segment length, TS synchronisation, metadata availability, every exit point of audio removal and skipped timestamp rebasing. There is no behaviour change and no new secret or logging risk; messages only appear with debug logging enabled.
- 230 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die partielle AES-Behandlung aus 0.4.11 ist lokal nachgewiesen, greift im Live-PAN-Stream aber weiterhin nicht. Zur Eingrenzung ergänzt der Proxy maskierte `DEBUG`-Meldungen: empfangene Segmentlänge, TS-Synchronisation, Metadatenverfügbarkeit, jeder Abbruchpunkt der Audioentfernung und das Überspringen des Timestamp-Rebase. Es gibt keine Verhaltensänderung und keine neuen Geheimnis- oder Log-Risiken; die Meldungen erscheinen nur bei aktiviertem Debug-Log-Level.
- 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.

</details>

---

## [0.4.11] - 2026-11-28

### English

- 0.4.10 removed audio from every served encrypted segment but still had no effect on the live pan stream. Cause: an MPEG-TS packet is 188 bytes, so a segment is only AES-block aligned when its packet count is divisible by four. The old `decrypt()` guard rejected every other length, leaving exactly those segments untouched. A leading `0x47` in the ciphertext could additionally disguise an encrypted segment as clear.
- Fix: the proxy now detects encryption via full 188-byte packet synchronisation. `decrypt_segment()`/`encrypt_segment()` process every complete AES block and keep an incomplete 4-, 8- or 12-byte tail byte-for-byte; `strip_audio()` skips packets without a sync byte and preserves that tail. Packet count, length and the AES chain stay intact; PMT rewriting now works for 829- and 862-packet segments as well. Seven new regression tests cover partial blocks, sync detection and the cipher tail. 230 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. The UI and long-running stream verification after installation is documented in the release notes.
- Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.

<details>
<summary>Deutsch</summary>

### Deutsch

- 0.4.10 entfernte Audio zwar beim Ausliefern jedes verschlüsselten Segments, blieb im PAN-Livestream aber weiterhin wirkungslos. Ursache: Ein MPEG-TS-Paket ist 188 Byte und damit nur bei einer durch vier teilbaren Paketanzahl AES-Block-aligned. Die bisherige `decrypt()`-Prüfung lehnte alle anderen Längen ab, sodass genau die betroffenen Segmente unberührt blieben. Zusätzlich konnte ein führendes `0x47` im Ciphertext ein verschlüsseltes Segment als unverschlüsselt maskieren.
- Lösung: Der Proxy erkennt Verschlüsselung jetzt über die vollständige 188-Byte-Paketsynchronisation. `decrypt_segment()`/`encrypt_segment()` verarbeiten alle vollständigen AES-Blöcke und lassen einen unvollständigen 4-, 8- oder 12-Byte-Rest bytegleich stehen; `strip_audio()` überspringt Pakete ohne Syncbyte und behält diesen Rest unverändert. Paketanzahl, Länge und AES-Kette bleiben erhalten; der PMT-Rewrite funktioniert jetzt auch bei 829- oder 862-Paket-Segmenten. Sieben neue Regressionstests sichern partielle Blöcke, Sync-Erkennung und den Cipher-Tail. 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.

</details>

---

## [0.4.10] - 2026-11-28

### English

- 0.4.9 rewrote the PMT using the PAT mapping but still had no effect on the running pan stream: a fresh proxy excerpt (19:15) still contained audio packets and a PMT with an audio entry. The cause was coupling audio removal to timestamp rebasing: segments from older allocations are intentionally skipped by the rebase and therefore kept their audio track. HA kept reporting `ADTS AAC detected`, `Packet corrupt` and `Error muxing stream (Invalid argument)`; the more-info dialog stayed without a player.
- Fix: the proxy now removes audio when serving **every** encrypted segment, independent of rebasing. It decrypts with the matching key, applies the PAT-based PMT cleanup and re-encrypts with the same key; if allocation metadata is missing, it uses the playlist's local key line instead. Packet count, AES-CBC alignment and rebasing remain unchanged. Two new regression tests cover skipped rebasing and missing segment metadata. 223 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. The UI and long-running stream verification after installation is documented in the release notes.
- Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.

<details>
<summary>Deutsch</summary>

### Deutsch

- 0.4.9 bereinigte die PMT dank PAT-Zuordnung, blieb im laufenden PAN-Stream aber weiterhin wirkungslos: Ein frischer Proxy-Auszug (19:15 Uhr) enthielt noch immer Audiopakete und eine PMT mit Audioeintrag. Die Ursache war die Kopplung der Audioentfernung an den Timestamp-Rebase: Segmente aus älteren Allokationen werden vom Rebase bewusst übersprungen und behielten dadurch ihre Audiospur. HA meldete weiterhin `ADTS AAC detected`, `Packet corrupt` und `Error muxing stream (Invalid argument)`; der More-info-Dialog blieb ohne Player.
- Lösung: Der Proxy entfernt Audio jetzt beim Ausliefern **jedes** verschlüsselten Segments, unabhängig vom Rebase. Er entschlüsselt mit dem zugehörigen Schlüssel, wendet die PAT-gestützte PMT-Bereinigung an und verschlüsselt mit demselben Schlüssel neu; fällt die Allokationsmetadaten aus, nutzt er die lokale Key-Zeile der Playlist. Paketanzahl, AES-CBC-Ausrichtung und Rebasing bleiben unverändert. Zwei neue Regressionstests sichern das Überspringen des Rebase und das Fehlen von Segmentmetadaten. 223 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.

</details>

---

## [0.4.9] - 2026-11-28

### English

- 0.4.8 already removed audio from the pan HLS stream but had no effect: a real decrypted Tuya segment shows structurally valid PAT/PMT sections with invalid CRCs. The proxy trusted the CRC and changed nothing; HA then reported `sample rate not set` and `Error muxing stream (Invalid argument)`, leaving the more-info dialog without a player.
- Fix: the proxy takes the PMT PID from the PAT program table, tolerates Tuya's broken CRC and rewrites the PMT without audio entries with a fresh CRC. Audio packets are still replaced by null packets; packet count, AES-CBC alignment and timestamp rebasing remain unchanged. On the real excerpt (843 TS packets) 24 packets change, the new PMT has a valid CRC and no audio entry. The UI and long-running stream verification after installation is documented in the release notes.
- Quality: four new regression tests cover PAT-based PMT detection, broken CRC, null packets, CRC regeneration and video-only segments. 221 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.

<details>
<summary>Deutsch</summary>

### Deutsch

- 0.4.8 entfernte Audio bereits aus dem PAN-HLS-Stream, blieb aber wirkungslos: Ein echter, entschlüsselter Tuya-Segmentauszug zeigt strukturell gültige PAT/PMT-Sektionen mit ungültiger CRC. Der Proxy vertraute der CRC und änderte nichts; HA meldete daraufhin `sample rate not set` und `Error muxing stream (Invalid argument)`. Der More-info-Dialog blieb ohne Player.
- Lösung: Der Proxy ermittelt die PMT-PID aus der PAT-Programmtabelle, toleriert dabei die defekte Tuya-CRC und schreibt die PMT ohne Audioeintrag mit frischer CRC neu. Audio-Pakete werden weiterhin durch Null-Pakete ersetzt; Paketanzahl, AES-CBC-Ausrichtung und Timestamp-Rebasing bleiben unverändert. Am realen Auszug (843 TS-Pakete) ändern sich 24 Pakete, die neue PMT hat eine gültige CRC und keinen Audioeintrag mehr. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Qualität: Vier neue Regressionstests sichern PAT-gestützte PMT-Erkennung, defekte CRC, Null-Pakete, CRC-Neuberechnung und video-only-Segmente. 221 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.

</details>

---

## [0.4.8] - 2026-11-28

### English

- After the 0.4.7 proxy switch, the pan/tilt camera still showed no picture in the UI. Redacted HA logs show `Error parsing ADTS frame header!` from `libav.aac_adtstoasc` and `Error muxing stream (Invalid data found when processing input)`; the stream worker then restarted every ten seconds. Tuya sends malformed ADTS AAC audio frames in this camera's HLS stream. HA detects the ADTS pattern on the first packet, enables the `aac_adtstoasc` filter and aborts while muxing.
- Fix: the local HLS proxy removes audio entries from the PMT and replaces audio packets with null packets. The number of 188-byte packets stays unchanged so AES-CBC alignment and timestamp rebasing remain intact; clear segments are cleaned as well. Video-only streams stay byte-identical. The UI and long-running stream verification after installation is documented in the release notes.
- Quality: three new regression tests cover the PMT rewrite, CRC validation, null packets and untouched video-only segments. 220 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.

<details>
<summary>Deutsch</summary>

### Deutsch

- Nach dem Proxy-Wechsel in 0.4.7 lieferte die PAN-Kamera im UI noch kein Bild. Die maskierten HA-Logs zeigen `Error parsing ADTS frame header!` aus `libav.aac_adtstoasc` und `Error muxing stream (Invalid data found when processing input)`; der Streamworker startete daraufhin im Zehn-Sekunden-Takt neu. Tuya sendet im HLS-Stream dieser Kamera fehlerhafte ADTS-AAC-Audioframes. HA erkennt das ADTS-Muster am ersten Paket, aktiviert den `aac_adtstoasc`-Filter und bricht beim Muxen ab.
- Lösung: Der lokale HLS-Proxy entfernt Audiospuren aus der PMT und ersetzt Audio-Pakete durch Null-Pakete. Die Anzahl der 188-Byte-Pakete bleibt unverändert, damit AES-CBC-Ausrichtung und Timestamp-Rebasing erhalten bleiben; unverschlüsselte Segmente werden ebenso bereinigt. Video-only-Streams bleiben bytegleich. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Qualität: Drei neue Regressionstests sichern PMT-Rewrite, CRC-Prüfung, Null-Pakete und die Unversehrtheit video-only-Segmente. 220 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.

</details>

---

## [0.4.7] - 2026-11-28

### English

- Pan/tilt stability: an 8-minute UI soak on 2026-11-28 showed the mains-powered camera's WebRTC player disappearing after about five minutes while Home Assistant still reported `streaming`. The signed RTSP URL allocated at stream start expires after roughly five minutes; go2rtc keeps its own copy of that URL, which `Stream.update_source()` cannot replace. Logs show a 404 on the running source and `i/o timeout` messages on signed URLs (documented in redacted form only).
- Fix: every camera now uses the proven local HLS reverse proxy for video. It serves one stable local `index.m3u8` and renews the upstream allocation in the background, so HA and go2rtc never see an expiring signed URL. Still images continue to use the directly allocated source, and the direct fallback chain remains in place without a proxy route. Entity IDs, unique IDs, automations, device identifiers and write paths are unchanged; the wallbox stays read-only.
- Quality: camera regression tests now cover the stable proxy for both cameras, the direct RTSP fallback without a proxy and renewal through the same local URL. 217 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. The UI and long-running stream verification after installation is documented in the release notes.

<details>
<summary>Deutsch</summary>

### Deutsch

- PAN-Stabilität: Ein 8-Minuten-UI-Soak am 28.11.2026 zeigte, dass der WebRTC-Player der netzversorgten Kamera nach etwa fünf Minuten verschwand, obwohl Home Assistant weiter `streaming` meldete. Die bei Streamstart frisch allokierte signierte RTSP-URL läuft nach rund fünf Minuten ab; go2rtc behält seine eigene Kopie dieser URL, die `Stream.update_source()` nicht ersetzen kann. Die Logs zeigen dazu einen 404 auf der laufenden Quelle und `i/o timeout`-Meldungen auf den signierten URLs (ausschließlich maskiert dokumentiert).
- Lösung: Alle Kameras nutzen für das Video jetzt den bewährten lokalen HLS-Re-Proxy. Er hält eine stabile lokale `index.m3u8` und erneuert die Allokation im Hintergrund; damit sehen HA und go2rtc keine ablaufende signierte URL mehr. Stillbilder nutzen weiterhin die direkt allokierte Quelle, und ohne Proxy-Route bleibt die direkte Fallback-Kette erhalten. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade sind unverändert; die Wallbox bleibt read-only.
- Qualität: Die Kamera-Regressionstests prüfen jetzt den stabilen Proxy für beide Kameras, den direkten RTSP-Fallback ohne Proxy und das Renewal über dieselbe lokale URL. 217 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach der Installation wird in den Release Notes dokumentiert.

</details>

---

## [0.4.6] - 2026-11-28

### English

- Live view of the door viewer: Tuya returns values such as `Content-Type: video/mp2t; charset=binary` for segments and keys. aiohttp rejects parameters in the `content_type` argument of `web.Response` (`ValueError: charset must not be in content_type argument`), so the proxy returned an error instead of the video data and the more-info dialog stayed at its loading spinner. All upstream MIME types are now normalised to the bare media type, with the safe defaults `video/mp2t` and `application/octet-stream`.
- Startup path: an already failed Home Assistant stream worker is stopped before a fresh source is handed over, so an old worker cannot keep retrying an expired URL in parallel. The stop is limited to two seconds: a blocked worker must not hold HA's start/stop lock and stall the frontend's `camera/stream` request. The player therefore receives a stream URL again even after a longer run.
- Quality: three new regression tests cover `video/mp2t; charset=binary`, `application/octet-stream; charset=binary` and a deliberately blocked worker stop; 216 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Entity IDs, unique IDs, automations and write paths are unchanged; the wallbox stays read-only. All CI runs for `184d16e` and `v0.4.6` are green (Release ZIP, Validate, Tests, CodeQL).
- UI evidence after installation: in a fresh browser tab with an active HA WebSocket, `more-info-camera` renders an `<ha-camera-stream>`; the door viewer reaches `readyState=4`, 1920×1080, `paused=false`, `error=null`, and `currentTime` advances from 31.17 to 37.19 s over six seconds — visible video instead of a loading spinner, with no network or console errors. Earlier probes had navigated the same tab into the Back-Forward Cache (`Page entered Back-Forward Cache`, failed dynamic module import), leaving the camera component empty; that test artefact is fixed. The pan/tilt camera also delivers video via `ha-web-rtc-player` (`readyState=4`, 640×360, advancing time). Repeated `i/o timeout` messages on short-lived signed Tuya RTSP URLs of the direct path remain under stability investigation. No signature, URL, token or device ID appears in this documentation.

<details>
<summary>Deutsch</summary>

### Deutsch

- Livebild des Türspions: Tuya liefert für Segmente und Keys unter anderem `Content-Type: video/mp2t; charset=binary`. aiohttp lehnt Parameter im `content_type`-Argument von `web.Response` ab (`ValueError: charset must not be in content_type argument`); der Proxy gab dadurch statt der Videodaten einen Fehler zurück und der More-info-Dialog blieb in der Ladeanimation. Alle Upstream-MIME-Typen werden jetzt auf den nackten Medientyp normalisiert, mit den sicheren Defaults `video/mp2t` und `application/octet-stream`.
- Startpfad: Ein bereits fehlgeschlagener HA-Streamworker wird vor der frischen Quelle gestoppt, damit kein alter Worker mit abgelaufener URL parallel retryt. Das Stoppen wird auf zwei Sekunden begrenzt: Ein blockierter Worker darf HA's Start/Stop-Lock nicht halten und die Frontend-Anfrage `camera/stream` nicht hängen lassen. Damit bekommt der Player auch nach einem längeren Lauf wieder eine Stream-URL.
- Qualität: Drei neue Regressionstests sichern `video/mp2t; charset=binary`, `application/octet-stream; charset=binary` und einen absichtlich hängenden Worker-Stop; 216 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only. Alle CI-Läufe für `184d16e` und `v0.4.6` sind grün (Release ZIP, Validate, Tests, CodeQL).
- UI-Evidenz nach Installation: In einem frischen Browser-Tab mit aktivem HA-WebSocket rendert `more-info-camera` einen `<ha-camera-stream>`; der Türspion erreicht `readyState=4`, 1920×1080, `paused=false`, `error=null`, und `currentTime` steigt über sechs Sekunden von 31,17 auf 37,19 s – sichtbares Video statt Ladeanimation, ohne Netzwerk- oder Konsolenfehler. Frühere Proben hatten denselben Tab per `Page.navigate` in den Back-Forward Cache geschickt (`Page entered Back-Forward Cache`, fehlgeschlagener dynamischer Modul-Import), wodurch die Kamera-Komponente leer blieb; dieser Testfehler ist behoben. Die PAN-Kamera liefert über `ha-web-rtc-player` ebenfalls Video (`readyState=4`, 640×360, laufende Zeit); wiederholte `i/o timeout`-Meldungen auf kurzlebigen signierten Tuya-RTSP-URLs des direkten Pfads bleiben Gegenstand der laufenden Stabilitätsprüfung. Keine Signatur, URL, Token oder Geräte-ID in dieser Dokumentation.

</details>

---

## [0.4.5] - 2026-11-28

### English

- Safety: the destructive `sd_format` switch ("Format SD card (erases all data)") is disabled by default for new installations (`entity_registry_enabled_default=False`). Existing installations keep their registry state and the switch can still be enabled manually. Assist and automations can no longer trigger it accidentally on a fresh setup.
- Uniqueness: `basic_device_volume` and `volume` shared the display name "Volume"; the former is now "Volume (basic setting)". Unique IDs stay bound to the DPS code and are unchanged.
- Docs: README and architecture now describe the local HLS reverse proxy correctly as the main path for battery-powered cameras (since 0.4.1) instead of the final fallback; the German text consistently uses "Geräte-API".
- Quality: two further regression tests guard the disabled SD-format default and the wallbox read-only guarantee; the uniqueness test now checks actual entity descriptions instead of only translation keys. 213 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. Stream code, entity IDs, unique IDs, automations, device identifiers and write paths unchanged; the wallbox stays read-only.
- Evidence: the corrected hash evidence refers to 0.4.4: the published release asset `tuya_project_cloud.zip` has SHA-256 `1e3f64ed…b317092c`, while the locally built ZIP with `af250cd5…` is byte-identical file by file and differs only in ZIP timestamps. The value `af250cd5…` is no longer cited as the release hash; the 0.4.5 asset hash is recorded separately after the release.

<details>
<summary>Deutsch</summary>

### Deutsch

- Sicherheit: Der destruktive Schalter `sd_format` („Speicherkarte formatieren (löscht alle Daten)“) ist bei neuen Installationen standardmäßig deaktiviert (`entity_registry_enabled_default=False`). Bestehende Installationen behalten ihren Registry-Zustand; der Schalter bleibt manuell aktivierbar. Assist und Automationen können ihn frisch eingerichtete Systeme nicht versehentlich auslösen.
- Eindeutigkeit: `basic_device_volume` und `volume` teilten den Anzeigenamen „Lautstärke“; ersterer heißt jetzt „Lautstärke (Grundeinstellung)“. Die Unique-IDs bleiben an den DPS-Code gebunden und sind unverändert.
- Doku: Der lokale HLS-Re-Proxy wird in README und Architektur jetzt korrekt als Hauptpfad für batteriebetriebene Kameras beschrieben (seit 0.4.1), statt als letzter Fallback. Der deutsche Text benutzt durchgängig „Geräte-API“.
- Qualität: Zwei weitere Regressionstests sichern das deaktivierte SD-Format-Default und die Read-only-Garantie der Wallbox; der Eindeutigkeitstest prüft jetzt die tatsächlichen Entity-Descriptions statt nur der Übersetzungsschlüssel. 213 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Stream-Code, Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade unverändert; die Wallbox bleibt read-only.
- Evidenz: Die korrigierte Hash-Evidenz bezieht sich auf 0.4.4: Das veröffentlichte Release-Asset `tuya_project_cloud.zip` hat SHA-256 `1e3f64ed…b317092c`, das lokal gebaute ZIP mit `af250cd5…` ist dateiweise bytegleich und unterscheidet sich nur in den ZIP-Zeitstempeln. Der Wert `af250cd5…` wird nicht mehr als Release-Hash zitiert; der 0.4.5-Asset-Hash wird nach dem Release separat belegt.

</details>

---

## [0.4.4] - 2026-11-28

### English

- UX audit of every visible entity and text: DPS aliases that share one name across several codes now have distinct display names (`Humidity (raw value 2)`, `Temperature (raw value 2/3)`, `CO₂ (raw value 2)`, `PM2.5 (raw value 2)`, `Voltage (raw value 2)`, `Current (raw value 2)`, `Energy (raw value 2)`). No device shows two entities with the same name any more. Unknown DPS codes are now explicitly labelled as codes (`Tuya value (code: …)`) instead of appearing as bare raw values.
- Descriptive names instead of jargon: `humanoid_filter` is now "Human-only filter" (a filter for detected people, not a switch that enables detection), `sd_format` explicitly warns that all data is erased, and `enable`/`record`/`pir_switch`/`doorbell_active` are named as actions. "Energy (meter reading)" is now distinct from the shadow sensor "Total energy"; "Device status (raw value)", "Heartbeat (connection check)", "Power-saving mode (level)" and "Expose live streams (HLS)" are immediately clear to regular users. Diagnostics replaces `sha256-prefix (12 chars)` with `pseudonymized device ID`.
- German and English stay fully identical in keys and placeholders, including four new regression tests for unique names, labelled codes and the safety warnings. Entity IDs, unique IDs, automations, entity categories, write paths and stream code are unchanged; the wallbox stays read-only.
- Quality: 211 tests passing (four new UX regression tests), `ruff check`, `ruff format --check` and `git diff --check` clean. After upgrading in Home Assistant both cameras stayed `streaming` for 140 s, snapshots of both cameras succeeded, and the door viewer had 0 stream errors. The pan/tilt camera showed one initial RTSP 404 that the existing resilience immediately resolved via `Stream.update_source()` with a fresh allocation (`Started stream`, `Updating stream source`, then 46 s without further errors). No DEBUG overrides active.

<details>
<summary>Deutsch</summary>

### Deutsch

- UX-Audit aller sichtbaren Entitäten und Texte: DPS-Aliase mit mehreren Codes pro Namen erhalten jetzt eigene Anzeigenamen (`Luftfeuchtigkeit (Rohwert 2)`, `Temperatur (Rohwert 2/3)`, `CO₂ (Rohwert 2)`, `PM2,5 (Rohwert 2)`, `Spannung (Rohwert 2)`, `Strom (Rohwert 2)`, `Energie (Rohwert 2)`). Damit zeigt kein Gerät zwei Entitäten mit identischem Namen mehr. Unbekannte DPS-Codes erscheinen nur noch klar als Code gekennzeichnet (`Tuya-Wert (Code: …)`) statt als nackter Rohwert.
- Beschreibende Namen statt Fachchinesisch: `humanoid_filter` heißt jetzt „Nur-Personen-Filter“ (ein Filter für erkannte Personen, kein Schalter für die Erkennung), `sd_format` warnt ausdrücklich vor dem Löschen aller Daten, `enable`/`record`/`pir_switch`/`doorbell_active` sind als Aktionen benannt. „Energie (Zählerstand)“ unterscheidet sich jetzt vom Schatten-Sensor „Gesamtenergie“; „Gerätestatus (Rohwert)“, „Heartbeat (Verbindungsüberwachung)“, „Energiesparmodus (Stufe)“ und „Livestreams bereitstellen (HLS)“ sind für Normalnutzer sofort verständlich. Diagnostics ersetzt `sha256-prefix (12 chars)` durch `pseudonymized device ID`.
- DE und EN bleiben vollständig key- und platzhaltergleich, inklusive der neuen Regressionstests für eindeutige Namen, gekennzeichnete Codes und die Sicherheitshinweise. Entity-IDs, Unique-IDs, Automationen, Entity-Kategorien, Schreibpfade und Stream-Code sind unverändert; die Wallbox bleibt read-only.
- Qualität: 211 Tests grün (vier neue UX-Regressionstests), `ruff check`, `ruff format --check` und `git diff --check` sauber. Nach dem Upgrade in Home Assistant: beide Kameras 140 s durchgehend `streaming`, Stillbilder beider Kameras erfolgreich, 0 Stream-Fehler beim Türspion. Die PAN-Kamera zeigte einen einzelnen initialen RTSP-404, den die bestehende Resilienz sofort durch `Stream.update_source()` mit frischer Allokation behob (`Started stream`, `Updating stream source`, danach 46 s ohne weitere Fehler). Keine DEBUG-Overrides aktiv.

</details>

---

## [0.4.3] - 2026-11-28

### English

- The door viewer's local HLS reverse proxy now rebases timestamps on every fresh Tuya allocation. A controlled FFmpeg 7 test showed that neither `EXT-X-DISCONTINUITY` nor `EXT-X-PROGRAM-DATE-TIME` corrects the roughly 30 s DTS reset; Home Assistant's stream validator reported `Timestamp discontinuity detected`. The proxy decrypts each AES-128 segment in memory with the key/IV it already holds, shifts PCR, PTS and DTS onto the running timeline, and encrypts the segment with the same key again. Keys, IVs and signed URLs stay in memory only and never appear in logs, state or diagnostics.
- A 91.7 s PyAV soak with Home Assistant's exact DTS validation against the live Tuya source produced 2734 frames/packets, 3 allocations, 0 jumps, 0 errors and empty stderr. The lab soak verifies the door viewer's continuous stream across allocation changes. HA live verification after installing this version succeeded: 140 s continuously `streaming`, 0 `Timestamp discontinuity detected`, 0 `Failed to reload playlist`, 0 `Packet corrupt` and 0 `Stream ended; no additional packets`; entity IDs, unique IDs and automations are unchanged. The pan/tilt camera's direct RTSP path, low-power detection, fallback chain and still-image path via `ffmpeg` remain unchanged.
- Quality: 207 tests passing (new: TS timestamps including PTS/DTS prefixes and PCR reserved bits, 33-bit wraparound in the generation state too, AES roundtrip, bounded caches, error paths and allocation changes), `ruff check`, `ruff format --check` and `git diff --check` clean. Entity IDs, unique IDs, automations and write paths are unchanged; the wallbox stays read-only. No new Python dependency was added; `cryptography` already ships with Home Assistant.

<details>
<summary>Deutsch</summary>

### Deutsch

- Der lokale HLS-Re-Proxy des Türspions rebasiert die Zeitstempel bei jeder frischen Tuya-Allokation. Ein kontrollierter FFmpeg-7-Test zeigte, dass weder `EXT-X-DISCONTINUITY` noch `EXT-X-PROGRAM-DATE-TIME` den DTS-Reset von etwa 30 s korrigieren; Home Assists Stream-Validator meldete daraufhin `Timestamp discontinuity detected`. Der Proxy entschlüsselt jedes AES-128-Segment im Speicher mit dem ohnehin vorhandenen Key/IV, verschiebt PCR, PTS und DTS auf die laufende Zeitleiste und verschlüsselt das Segment mit demselben Key wieder. Key, IV und signierte URLs bleiben nur im Speicher und erscheinen nicht in Logs, State oder Diagnostics.
- Ein 91,7-s-PyAV-Soak mit der HA-exakten DTS-Validierung gegen die live Tuya-Quelle ergab 2734 Frames/Pakete, 3 Allokationen, 0 Sprünge, 0 Fehler und eine leere Stderr. Der Laborsoak belegt den Dauerstream des Türspions über Allokationswechsel hinweg. Die HA-Live-Verifikation nach Installation dieser Version ist erfolgreich: 140 s durchgehend `streaming`, 0 `Timestamp discontinuity detected`, 0 `Failed to reload playlist`, 0 `Packet corrupt` und 0 `Stream ended; no additional packets`; Entity-IDs, Unique-IDs und Automationen bleiben unverändert. Der direkte RTSP-Pfad der Pan/Tilt-Kamera, die Low-Power-Erkennung, die Fallback-Kette und der Stillbildpfad über `ffmpeg` bleiben unverändert.
- Qualität: 207 Tests grün (neu: TS-Zeitstempel inklusive PTS/DTS-Präfix und PCR-Reserved-Bits, 33-Bit-Wraparound auch in der Generationslogik, AES-Roundtrip, begrenzte Caches, Fehlerpfade und Allokationswechsel), `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unberührt; die Wallbox bleibt read-only. Es wurde keine neue Python-Abhängigkeit hinzugefügt; `cryptography` ist bereits Teil von Home Assistant.

</details>

---

## [0.4.2] - 2026-11-28

### English

- The door viewer's local HLS reverse proxy now serves a conventional live HLS window: at most four segments, an `EXT-X-MEDIA-SEQUENCE` that advances with every segment leaving the window, and stable local segment and key URIs per logical segment. Tuya previously grew its segment list while keeping sequence 0; HA then reported `Failed to reload playlist 0`, repeated `Packet corrupt` warnings and `Stream ended; no additional packets`. On reallocation already advertised segments stay in the window, exactly one `EXT-X-DISCONTINUITY` marks the first segment of the new session, and the playlist declares version 6 with a matching `EXT-X-DISCONTINUITY-SEQUENCE`.
- A reachable but frozen playlist is renewed after 30 s, and the allocation cache drops from 120 s to 30 s because the Tuya session stopped delivering new segments after roughly 40 s in live probes. The local URL stays stable, so go2rtc needs no new registry entry.
- A 92 s PyAV soak of the real proxy code against the live Tuya source produced 2842 frames without errors or Libav warnings. The direct path for mains-powered cameras (RTSP), low-power detection, the fallback chain and the still-image path via `ffmpeg` remain unchanged. Entity IDs, unique IDs, automations and write paths are unchanged; the wallbox stays read-only.
- Hardened: unknown proxy tokens no longer create state, late requests with an older allocation return the last valid playlist, an empty first playlist of a new session keeps the pending discontinuity, and discontinuity counting is per camera. An unchanged AES key keeps its local URI.
- Quality: 191 tests passing, `ruff check`, `ruff format --check` and `git diff --check` clean. No secret, token, URL or raw device ID values in docs, tests or logs.

<details>
<summary>Deutsch</summary>

### Deutsch

- Der lokale HLS-Re-Proxy des Türspions liefert jetzt ein konventionelles Live-HLS-Fenster: höchstens vier Segmente, eine mit jedem aus dem Fenster fallenden Segment steigende `EXT-X-MEDIA-SEQUENCE` und stabile lokale Segment- und Key-URIs pro logischem Segment. Bisher wuchs Tuya's Segmentliste bei konstanter Sequenz 0; HA meldete daraufhin `Failed to reload playlist 0`, wiederholte `Packet corrupt`-Warnungen und `Stream ended; no additional packets`. Bei einer frischen Allokation bleiben bereits ausgelieferte Segmente im Fenster, der erste neue Abschnitt erhält genau ein `EXT-X-DISCONTINUITY`, und die Playlist deklariert Version 6 mit passender `EXT-X-DISCONTINUITY-SEQUENCE`.
- Eine erreichbare, aber erstarrte Playlist wird nach 30 s erneuert; die Allokationscache-Zeit sinkt ebenfalls von 120 s auf 30 s, weil die Tuya-Sitzung in Live-Proben nach etwa 40 s keine neuen Segmente mehr lieferte. Die lokale URL bleibt dabei stabil, sodass go2rtc keine neue Registry braucht.
- Ein 92-s-PyAV-Soak mit dem echten Proxycode gegen die live Tuya-Quelle ergab 2842 Frames ohne Fehler oder Libav-Warnungen. Der direkte Pfad für netzversorgte Kameras (RTSP), die Low-Power-Erkennung, die Fallback-Kette und der Stillbildpfad über `ffmpeg` bleiben unverändert. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unberührt; die Wallbox bleibt read-only.
- Gehärtet: Unbekannte Proxy-Tokens erzeugen keinen Zustand mehr, verspätete Anfragen mit älterer Allokation geben die letzte gültige Playlist zurück, eine leere erste Playlist einer neuen Sitzung behält die ausstehende Diskontinuität, und die Diskontinuitätszählung läuft pro Kamera. Ein unveränderter AES-Key behält seine lokale URI.
- Qualität: 191 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Keine Geheimnis-, Token-, URL- oder Rohgeräte-ID-Werte in Doku, Tests oder Logs.

</details>

---

## [0.4.1] - 2026-11-28

### English

- The battery-powered door viewer (`wireless_lowpower=true`) gets its video from the local HLS reverse proxy again. The direct HLS allocation from 0.4.0 decodes in a read-only PyAV probe (911 frames in 61 s) but stopped after a few packets during HA playback (`Stream ended; no additional packets`). The proxy keeps serving a stable local `index.m3u8` to HA and go2rtc and allocates a fresh signed upstream URL in the background on every (re)start.
- Mains-powered cameras keep the fresh RTSP allocation on every stream start; low-power detection, the fallback chain and the 10 s minimum interval for `Stream.update_source()` are unchanged. On a worker failure the door viewer drops the cached proxy allocation and reconnects through the same local URL, keeping the go2rtc stream registry stable.
- Still images continue to use the directly allocated fresh source via `ffmpeg`, so the previously fixed HTTP 500 without an active stream stays fixed. Entity IDs, unique IDs, automations and write paths are unchanged; the wallbox stays read-only.
- Quality: 183 tests passing (four new camera tests for the proxy source, proxy renewal, a second client and the offline case), `ruff check`, `ruff format --check` and `git diff --check` clean. No secret, token, URL or raw device ID values in docs, tests or logs.

<details>
<summary>Deutsch</summary>

### Deutsch

- Der Türspion (batteriebetrieben, `wireless_lowpower=true`) bekommt sein Video wieder über den lokalen HLS-Re-Proxy aus 0.3.0. Die direkte HLS-Allokation aus 0.4.0 dekodiert zwar in einer rein lesenden PyAV-Probe (911 Frames in 61 s), brach aber in der HA-Wiedergabe nach wenigen Paketen ab (`Stream ended; no additional packets`). Der Proxy bietet HA und go2rtc weiterhin eine stabile lokale `index.m3u8` und allokiert bei jedem (Neu)Start im Hintergrund eine frische signierte Quelle.
- Netzversorgte Kameras behalten die frische RTSP-Allokation pro Streamstart; die Low-Power-Erkennung, die Fallback-Kette und der 10-s-Mindestabstand bei `Stream.update_source()` bleiben unverändert. Bei einem Worker-Fehler verwirft die Kamera beim Türspion die zwischengespeicherte Proxy-Allokation und verbindet sich über dieselbe lokale URL neu, damit die go2rtc-Registry stabil bleibt.
- Stillbilder nutzen weiterhin die direkt allokierte frische Quelle über `ffmpeg`; damit bleibt der zuvor behobene HTTP-500-Fehler ohne aktiven Stream behoben. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: 183 Tests grün (vier neue Kamera-Tests für Proxy-Quelle, Proxy-Renewal, zweiten Client und Offline-Fall), `ruff check`, `ruff format --check` und `git diff --check` sauber. Keine Geheimnis-, Token-, URL- oder Rohgeräte-ID-Werte in Doku, Tests oder Logs.

</details>

---

## [0.4.0] - 2026-11-28

### English

- Camera live view now uses a freshly allocated RTSP source on every stream start – the same path Home Assistant's own Tuya integration and Xtend Tuya use. The previous local HLS reverse proxy remains but is only a fallback.
- Battery-powered cameras are detected from `wireless_lowpower=true` or the pair `wireless_awake` + `wireless_powermode` and use HLS (a single power code is not enough): a read-only PyAV probe on 2026-11-28 delivered 911 frames in 61 s there, while RTSP produced only one packet after 30 s. The pan/tilt camera reached 884 frames in 60 s over RTSP but only 239 frames in 622 s over HLS.
- If the preferred allocation fails, the other stream type is tried automatically and the local proxy is the final fallback. When HA's stream worker reports an unusable source, `Stream.update_source()` installs a freshly allocated source (10 s minimum interval). Still images use the same fresh source, fixing the previous HTTP 500 without an active stream.
- Stream URLs, tokens, AES keys and device identifiers still never appear in state, attributes, integration logs, recorder or diagnostics. All existing entity IDs, unique IDs and automations remain unchanged; no device write commands are introduced and the wallbox stays read-only.
- Still images load Home Assistant's `ffmpeg` component as a manifest dependency; the call signature matches the built-in Tuya camera code and is available since HA 2025.8. Quality: 179 tests passing, Ruff and formatting clean, `git diff --check` clean. Independent pre-review by Claude Sonnet 5.5 returned "APPROVED WITH CONDITIONS"; all conditions (test patch, stricter low-power heuristic, image path without stream detach and ffmpeg dependency) were addressed before the release.

<details>
<summary>Deutsch</summary>

### Deutsch

- Das Kamera-Livebild nutzt jetzt – wie Home Assistants eigene Tuya-Integration und Xtend Tuya – eine bei jedem Streamstart frisch allokierte RTSP-Quelle. Der bisherige lokale HLS-Re-Proxy bleibt erhalten, wird aber nur noch als Fallback verwendet.
- Batteriebetriebene Kameras werden über `wireless_lowpower=true` oder das Paar `wireless_awake` + `wireless_powermode` erkannt und nutzen HLS (ein einzelner Power-Code genügt nicht): Eine rein lesende PyAV-Probe am 28.11.2026 lieferte dort 911 Frames in 61 s, während RTSP nach 30 s erst ein Packet brachte. Die Pan/Tilt-Kamera erreichte über RTSP 884 Frames in 60 s, über HLS nur 239 Frames in 622 s.
- Scheitert die bevorzugte Allokation, wird automatisch der andere Stream-Typ und danach der lokale Proxy versucht. Meldet der HA-Stream-Worker eine unbrauchbare Quelle, setzt `Stream.update_source()` eine neu allokierte Quelle ein (Mindestabstand 10 s). Stillbilder verwenden dieselbe frische Quelle und beheben damit die bisherige HTTP-500-Meldung ohne aktiven Stream.
- Stream-URLs, Tokens, AES-Keys und Gerätekennungen erscheinen weiterhin nicht in State, Attributen, eigenen Logs, Recorder oder Diagnostics. Alle bestehenden Entity-IDs, Unique-IDs und Automationen bleiben unverändert; es werden keine Geräte-Schreibbefehle eingeführt, die Wallbox bleibt read-only.
- Für Stillbilder wird Home Assistants `ffmpeg`-Komponente als Manifest-Abhängigkeit geladen; die Signature entspricht dem eingebauten Tuya-Camera-Code und ist seit HA 2025.8 verfügbar. Qualität: 179 Tests grün, Ruff und Formatierung sauber, `git diff --check` sauber. Unabhängige Vorabprüfung durch Claude Sonnet 5.5 mit „FREIGABE MIT AUFLAGEN“; alle Auflagen (Test-Patch, engere Low-Power-Heuristik, Bildpfad ohne Stream-Detach und ffmpeg-Dependency) wurden vor dem Release eingearbeitet.

</details>

---

## [0.3.1] - 2026-11-28

### English

- **Historical 0.3.1 behavior, superseded by 0.4.45:** Devices from `tuya_project_cloud` appeared in Home Assistant's "Linked devices" section together with entries from the original `tuya` integration and Xtend Tuya, starting with Home Assistant 2026.8. Previously the registry entries carried only the integration's own `tuya_project_cloud` identifier, while the other two integrations share the `tuya` identifier.
- **Historical 0.3.1 behavior, superseded by 0.4.45:** `tuya_device_info()` added `("tuya", <device ID>)` alongside the existing `("tuya_project_cloud", <device ID>)`. From 2026.8 on, HA links registry entries that share an identifier or connection; on older versions the shared identifier can merge registry entries from different Tuya integrations. Entity IDs, unique IDs, automations and device write commands remain unchanged; the wallbox stays read-only.
- Quality: 169 tests passing, Ruff and formatting clean. After a HACS upgrade and confirmed restart, 17/17 live checks passed: 8 devices, 85 entities, unchanged entity/unique ID hashes, every device with linked registry entries, the sample device linked to both `tuya` and `xtend_tuya`, 0 `unavailable`, 0 `unknown`, 0 repairs, 0 automations and no new stream errors. Independent approval by Claude Sonnet 5.5 with no remaining blockers.

<details>
<summary>Deutsch</summary>

### Deutsch

- Geräte aus `tuya_project_cloud` erscheinen ab Home Assistant 2026.8 in Home Assistants Abschnitt „Verknüpfte Geräte“ gemeinsam mit den Einträgen der Original-`tuya`-Integration und von Xtend Tuya. Ursache war, dass die Registry-Einträge bisher nur den eigenen Identifier `tuya_project_cloud` trugen, während die beiden anderen Integrationen den gemeinsamen Identifier `tuya` verwenden.
- **Historisches Verhalten ab 0.3.1, ab 0.4.45 aufgehoben:** `tuya_device_info()` ergänzte `("tuya", <Geräte-ID>)` zusätzlich zum bestehenden `("tuya_project_cloud", <Geräte-ID>)`. HA verknüpft Registry-Einträge ab 2026.8 über gemeinsame Identifier beziehungsweise Connections; auf älteren Versionen kann der gemeinsame Identifier Registry-Einträge verschiedener Tuya-Integrationen zusammenführen. Entity-IDs, Unique-IDs, Automationen und Geräte-Schreibbefehle bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: 169 Tests grün, Ruff und Formatierung sauber. Nach HACS-Upgrade und bestätigtem Neustart 17/17 Live-Checks grün: 8 Geräte, 85 Entitäten, unveränderte Entity-/Unique-ID-Hashes, alle Geräte mit verknüpften Registry-Einträgen, das Beispielgerät mit `tuya` und `xtend_tuya`, 0 `unavailable`, 0 `unknown`, 0 Repairs, 0 Automationen, keine neuen Stream-Fehler. Unabhängige Freigabe durch Claude Sonnet 5.5 ohne verbleibende Blocker.

</details>

---

## [0.3.0] - 2026-11-27

### English

- Camera live view now runs through a local HLS reverse proxy. Home Assistant and go2rtc see one stable local `index.m3u8` per camera; short-lived signed Tuya URLs, AES keys and media segments stay in proxy memory only.
- The proxy registers each camera under an opaque token, rewrites key and segment URLs to local `.ts`/`.key` paths and renews an allocation after 120 seconds or when a playlist request fails. If HA's stream worker reports an unusable source, the allocation is dropped and `Stream.update_source()` is called with the same local URL. The go2rtc stream registry therefore does not need to be re-registered.
- Stream URLs, tokens and AES keys still never appear in state, attributes, integration logs, recorder, diagnostics or the config entry. The local proxy paths are opaque and contain no Tuya secrets; the 144-bit path token nevertheless acts like a bearer for the live stream and should not be shared publicly. All token routes and proxy state are removed when the config entry is unloaded; the three HA views stay registered and answer with 404 without a valid token. No device write commands are introduced; the wallbox stays read-only.
- All existing entity IDs, unique IDs and automations remain unchanged. WebRTC is still not offered (`device not supports`); the signed RTSP alternative produced no frames in the probe and is not used.
- Quality: 168 tests passing, Ruff and formatting clean. An end-to-end probe of both cameras ran for 180 seconds each through the proxy – with PyAV and ffmpeg (go2rtc-compatible) – without errors. An additional 10-minute soak per camera across the full `RESOURCE_TTL` (600 s) also finished with `exit=0` and empty error lists. Independent approval by Claude Sonnet 5.5 with no remaining blockers.

<details>
<summary>Deutsch</summary>

### Deutsch

- Das Kamera-Livebild läuft jetzt über einen lokalen HLS-Re-Proxy. Home Assistant und go2rtc sehen pro Kamera eine stabile lokale `index.m3u8`; die kurzlebigen signierten Tuya-URLs, AES-Keys und Mediensegmente bleiben ausschließlich im Proxy-Speicher.
- Der Proxy registriert jede Kamera unter einem opaken Token, schreibt Key- und Segment-URLs auf lokale Pfade mit `.ts`/`.key` um und erneuert eine Allokation automatisch nach 120 Sekunden oder bei einer fehlgeschlagenen Playlist. Meldet der HA-Stream-Worker eine unbrauchbare Quelle, wird die Allokation verworfen und `Stream.update_source()` mit derselben lokalen URL aufgerufen. Die go2rtc-Stream-Registry muss dadurch nicht neu registriert werden.
- Stream-URLs, Tokens und AES-Keys erscheinen weiterhin nicht in State, Attributen, eigenen Logs, Recorder, Diagnostics oder Config Entry. Die lokalen Proxy-Pfade sind opak und enthalten keine Tuya-Geheimnisse; der 144-Bit-Pfad-Token wirkt aber wie ein Bearer-Zugang zum Livestream und sollte nicht öffentlich geteilt werden. Beim Entladen des Config Entries werden alle Token-Routen und Proxy-Zustände entfernt; die drei HA-Views bleiben registriert und antworten ohne gültigen Token mit 404. Es werden keine Geräte-Schreibbefehle eingeführt; die Wallbox bleibt read-only.
- Alle bestehenden Entity-IDs, Unique-IDs und Automationen bleiben unverändert. WebRTC wird weiterhin nicht angeboten (`device not supports`); die signierte RTSPS-Alternative lieferte in der Probe keine Frames und wird nicht verwendet.
- Qualität: 168 Tests grün, Ruff und Formatierung sauber. Eine End-to-End-Probe beider Kameras lief je 180 Sekunden über den Proxy – PyAV und ffmpeg (go2rtc-kompatibel) – ohne Fehler. Ein zusätzlicher 10-Minuten-Soak je Kamera über die volle `RESOURCE_TTL` (600 s) endete ebenfalls mit `exit=0` und leeren Fehlerlisten. Unabhängige Freigabe durch Claude Sonnet 5.5 ohne verbleibende Blocker.

</details>

---

## [0.2.8] - 2026-11-27

### English

- Fixes the live view stopping after a short time, followed by `mpegts: wrong sync byte` and `DESCRIBE failed: 404` in the UI. The cause was not WebRTC but an expired signed HLS URL: HA's stream worker retries a failed source indefinitely with exactly the same URL and does not call `stream_source()` again.
- The camera now observes the availability change reported by HA's stream worker and replaces an unusable source with a newly allocated signed URL via the public `Stream.update_source()` API. A ten-second minimum interval avoids repeated allocations for closely spaced failures; no URL is requested while the device is offline or stale.
- Signed URLs still stay in memory only. The integration does not write them to state, attributes, its own logs, recorder or diagnostics; its error messages use pseudonymized device identifiers.
- All existing entity IDs, unique IDs and automations remain unchanged. No device write commands are introduced; the wallbox stays read-only. WebRTC is still not offered (`device not supports`); the local 404 was a follow-up error caused by invalid HLS data.
- Quality: 152 tests passing, Ruff and formatting clean. Independent code approval after verification against the HA sources, with no remaining blockers.

<details>
<summary>Deutsch</summary>

### Deutsch

- Behebt das Problem, dass ein Kamera-Livebild nach kurzer Zeit stehen blieb und die Oberfläche danach `mpegts: wrong sync byte` sowie `DESCRIBE failed: 404` meldete. Ursache war nicht WebRTC, sondern eine abgelaufene signierte HLS-URL: Der HA-Stream-Worker retryt eine fehlgeschlagene Quelle unbegrenzt mit exakt derselben URL, ohne `stream_source()` erneut aufzurufen.
- Die Kamera verfolgt jetzt den vom HA-Stream-Worker gemeldeten Verfügbarkeitswechsel und ersetzt eine unbrauchbar gewordene Quelle über die öffentliche API `Stream.update_source()` durch eine neu allokierte signierte URL. Ein Mindestabstand von 10 Sekunden verhindert wiederholte Allokationen bei kurz aufeinanderfolgenden Fehlern; bei offline- oder veraltetem Gerät wird keine URL angefordert.
- Signierte URLs bleiben weiterhin nur im Speicher. Die Integration schreibt sie nicht in State, Attribute, eigene Logs, Recorder oder Diagnostics; ihre Fehlermeldungen nutzen pseudonymisierte Gerätekennungen.
- Alle bestehenden Entity-IDs, Unique-IDs und Automationen bleiben unverändert. Es werden keine Geräte-Schreibbefehle eingeführt; die Wallbox bleibt read-only. WebRTC wird weiterhin nicht angeboten (`device not supports`); der lokale 404 war ein Folgefehler der ungültigen HLS-Daten.
- Qualität: 152 Tests grün, Ruff und Formatierung sauber. Unabhängige Code-Freigabe nach Gegenprüfung der HA-Quellen ohne verbleibende Blocker.

</details>

---

## [0.2.7] - 2026-11-27

### English

- The four verified integer DPS codes are now interpreted from the device specifications: `value / 10**scale` with the device's `scale` and fixed, live-confirmed units plus matching device/state classes. The display matches the original `tuya` integration without a guessed fixed factor.
- For the balcony power meter, `cur_power` appears in W (`power`/`measurement`), `cur_voltage` in V (`voltage`/`measurement`), `cur_current` in mA with a suggested display unit of A (`current`/`measurement`) and `add_ele` in kWh (`energy`/`total_increasing`). These sensors use readable names without "(raw value)" and keep their existing entity IDs.
- Unknown codes, calibration values such as `power_coe`, temperature, humidity and battery codes, and missing or invalid specifications remain raw. The interpretation is captured at setup; specifications arriving or changing later take effect only after a reload. Command paths for switch, number, light, climate and cover were untouched; the wallbox stays read-only.
- All existing unique IDs, entity IDs and automations remain stable. `add_ele` is added when the device reports the code – as a raw value without a valid specification and as a measurement sensor with one. `cur_power`, `cur_voltage` and `cur_current` keep their entity IDs and gain units/classes only with a valid specification.
- Diagnostics still omit specification metadata; redaction, pseudonymization and the DE/EN translations were extended and verified accordingly.
- Quality: 142 tests passing, Ruff and formatting clean. Independent code approval after three review rounds with no remaining blockers.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die vier verifizierten DPS-Integer-Codes werden anhand der Geräte-Specifications ausgelegt: `Wert / 10**scale` mit dem `scale` des Geräts und fest hinterlegten, live bestätigten Einheiten sowie passenden Device-/State-Classes. Damit gleicht die Anzeige der Original-`tuya`-Integration, ohne einen geratenen festen Faktor.
- Für das Balkonkraftwerk erscheinen `cur_power` in W (`power`/`measurement`), `cur_voltage` in V (`voltage`/`measurement`), `cur_current` in mA mit empfohlener Anzeige in A (`current`/`measurement`) und `add_ele` in kWh (`energy`/`total_increasing`). Diese Sensoren tragen lesbare Namen ohne „(Rohwert)“ und behalten ihre bisherigen Entity-IDs.
- Unbekannte Codes, Kalibrierungswerte wie `power_coe`, Temperatur-, Feuchte- und Akku-Codes sowie fehlende oder ungültige Specifications bleiben unverändert roh. Die Auslegung wird beim Setup eingefroren; später eintreffende oder geänderte Specifications wirken erst nach einem Reload. Die Befehlspfade für Switch, Number, Light, Climate und Cover wurden nicht angefasst; die Wallbox bleibt read-only.
- Alle bestehenden Unique-IDs, Entity-IDs und Automationen bleiben stabil. Neu hinzu kommt `add_ele`, sofern das Gerät den Code meldet – ohne gültige Specification als Rohwert, mit gültiger Specification als Messsensor. `cur_power`, `cur_voltage` und `cur_current` behalten ihre Entity-IDs und erhalten nur bei gültiger Specification Einheiten und Classes.
- Diagnostics geben weiterhin keine Specifications-Metadaten aus; Redaction, Pseudonymisierung und die DE/EN-Übersetzungen wurden entsprechend erweitert und geprüft.
- Qualität: 142 Tests grün, Ruff und Formatierung sauber. Unabhängige Code-Freigabe nach drei Prüfrunden ohne verbleibende Blocker.

</details>

---

## [0.2.6] - 2026-11-27

### English

- Fixes an issue where the `dé EV Charger` was shown as unavailable despite the presence of fresh IoT Core thing-shadow data. Tuya rejects the legacy `status`, `functions` and `specifications` endpoints for this device with errno `2003`/`2009` ("function not support" / "not support this device"), while the thing shadow keeps returning current values.
- Response codes `2003`/`2009` are now recognized as an expected trait of IoT Core-only devices. A rejected legacy status no longer marks the device as failed, raises repairs or changes any existing entity IDs, automations or configurations.
- Thing-shadow sensors base their availability on the actually present, successfully refreshed shadow data instead of the legacy status. The 16 charger sensors therefore become available as soon as the shadow returns values; genuine shadow failures and offline devices remain `unavailable`.
- A failed or denied shadow refresh now explicitly marks the sensors as stale; old values are no longer reported as available. When the legacy status is unsupported, a previously stored status is discarded so old DPS values cannot appear as current. Genuine IoT Core permission errors still raise a repair.
- Diagnostics now reports both freshness flags (`last_update_success`, `shadow_last_update_success`) per device; no sensitive values are included. Real errors (authorization, network, rate limits, invalid responses) are still detected; redaction and pseudonymization remain intact. No translation keys were changed.
- Quality: 117 tests passing, Ruff and formatting clean. Independent approval by Claude Sonnet 5.5 with no remaining blockers.

<details>
<summary>Deutsch</summary>

### Deutsch

- Behebt einen Fehler, durch den der `dé EV Charger` trotz vorhandener IoT-Core-Shadow-Daten als unverfügbar angezeigt wurde. Tuya lehnt die klassischen Endpunkte `status`, `functions` und `specifications` für dieses Gerät mit den errno `2003`/`2009` („function not support“ bzw. „not support this device“) ab; die Werte liegen jedoch weiterhin frisch im Thing-Shadow vor.
- Die Antwortcodes `2003`/`2009` werden nun als erwartetes Merkmal von IoT-Core-only-Geräten erkannt. Ein fehlgeschlagener Legacy-Status markiert das Gerät nicht mehr als Fehler, löst keine Repairs aus und verändert keine bestehenden Entity-IDs, Automationen oder Konfigurationen.
- Sensoren aus dem Thing-Shadow richten ihre Verfügbarkeit nach den tatsächlich vorhandenen und erfolgreich aktualisierten Shadow-Daten statt nach dem Legacy-Status. Damit bleiben die 16 Lader-Sensoren verfügbar, sobald der Shadow Werte liefert; echte Shadow-Fehler und offline-Geräte bleiben weiterhin `unavailable`.
- Ein fehlgeschlagener oder abgelehnter Shadow-Abruf markiert die Sensoren jetzt ausdrücklich als nicht aktuell; veraltete Werte bleiben nicht `available`. Wird der Legacy-Status nicht unterstützt, wird ein zuvor gespeicherter Status verworfen, damit keine alten DPS-Werte als aktuell erscheinen. Echte IoT-Core-Berechtigungsfehler lösen weiterhin einen Repair aus.
- Diagnostics weist nun beide Aktualisierungsstatusse (`last_update_success`, `shadow_last_update_success`) pro Gerät aus; ohne sensible Werte. Echte Fehler (Autorisierung, Netzwerk, Rate-Limits, ungültige Antworten) werden unverändert erkannt; Redaction und Pseudonymisierung bleiben intakt. Es wurden keine Übersetzungsschlüssel geändert.
- Qualität: 117 Tests grün, Ruff und Formatierung sauber. Unabhängige Freigabe durch Claude Sonnet 5.5 ohne verbleibende Blocker.

</details>

---

## [0.2.5] - 2026-11-27

### English

- UX: Known DPS codes now get readable, localized DE/EN names instead of technical codes. Because scaling can differ per device, all DPS values are explicitly marked as raw values; no units, device classes or statistics are invented.
- Duplicate brightness controls are prevented only when the light actually uses the same code. Otherwise `bright_value_v2` stays available as a number as in 0.2.4. All 73 existing entity IDs, automations and configurations remain unchanged.
- Existing switches keep their place on the device card; no entity categories are changed retroactively. `work_state_debug` is now diagnostic, and firmware from the shadow is shown as the device firmware. State translations exist only for live-observed values (`101` = standby, `300` = charging); a few shadow sensor display names were clarified (e.g. "Configured maximum current") while their entity IDs stay the same.
- Errors and repairs use fully localized sentences instead of raw English messages. Command failures other than code 1106 are also reported as a friendly `HomeAssistantError`; debug logs keep error codes but no sensitive raw text.
- The camera now follows the same availability logic as the other platforms; the stream URL is still never stored or logged. Region names avoid nested parentheses, and unnamed devices get a friendly fallback instead of the internal ID.
- All platforms declare `PARALLEL_UPDATES`. The minimum version rises to Home Assistant 2025.8.0 because `OptionsFlowWithReload` was introduced there.
- Quality: 109 tests passing, Ruff and formatting clean. Two independent review rounds by Claude Sonnet 5.5, ending with no remaining release blockers.

<details>
<summary>Deutsch</summary>

### Deutsch

- UX: Bekannte DPS-Codes erhalten lesbare, de/en-lokalisierte Namen statt technischer Codes. Da die Skalierung pro Gerät unterschiedlich sein kann, bleiben alle DPS-Werte ausdrücklich als Rohwerte gekennzeichnet; es werden keine Einheiten, Device-Classes oder Statistiken erfunden.
- Der doppelten Helligkeitssteuerung wird nur vorgebeugt, wenn die Light tatsächlich denselben Code nutzt. Andernfalls bleibt `bright_value_v2` wie in 0.2.4 als Number verfügbar. Alle 73 bestehenden Entity-IDs, Automationen und Konfigurationen bleiben unverändert.
- Bestehende Switches behalten ihre Platzierung auf der Gerätekarte; es werden keine Entity-Kategorien nachträglich geändert. `work_state_debug` ist nun als Diagnose gekennzeichnet, und die Firmware aus dem Shadow erscheint als Geräte-Firmware. Zustandsübersetzungen gibt es nur für live belegte Werte (`101` = Bereitschaft, `300` = Lädt); die Anzeigenamen einiger Shadow-Sensoren wurden präzisiert (z. B. „Configured maximum current“), ihre Entity-IDs bleiben gleich.
- Fehler und Repairs nutzen vollständig lokalisierte Sätze statt englischer Rohmeldungen. Auch andere Befehlsfehler als Code 1106 werden als verständlicher `HomeAssistantError` gemeldet; Debug-Logs behalten Fehlercodes, aber keine sensiblen Rohtexte.
- Die Kamera folgt jetzt derselben Verfügbarkeitslogik wie die übrigen Plattformen; die Stream-URL wird weiterhin nie gespeichert oder protokolliert. Regionsnamen vermeiden doppelte Klammern, Geräte ohne Namen erhalten einen freundlichen Platzhalter statt der internen ID.
- Alle Plattformen deklarieren `PARALLEL_UPDATES`. Die Mindestversion steigt auf Home Assistant 2025.8.0, weil `OptionsFlowWithReload` dort eingeführt wurde.
- Qualität: 109 Tests grün, Ruff und Formatierung sauber. Zwei unabhängige Review-Runden durch Claude Sonnet 5.5, abschließend ohne verbleibende Release-Blocker.

</details>

---

## [0.2.4] - 2026-11-27

### English

- Quality audit without feature loss: all existing platforms, entities, services, automations, dashboards and configurations are preserved.
- API hardening: HTTP statuses are checked (401/403/429/5xx), token refresh is protected against parallel requests, short token lifetimes are clamped and device listing supports pagination.
- Coordinator: shadow values refresh every 60 seconds and are retried immediately on empty or failed responses; new charger sensors appear dynamically once data arrives. Failed status reads mark the affected devices as unavailable.
- Setup errors are correctly reported as `ConfigEntryNotReady`/`ConfigEntryAuthFailed`; repairs are throttled and deleted when the entry is removed. A rejected command (1106) creates a repair and a localized `ServiceValidationError`.
- Privacy: redaction and pseudonymization for tokens, secrets, Access ID/Secret values, device IDs, UIDs, stream URLs and `m3u8`; diagnostics still contain no confidential values.
- Stable entity IDs: light and cover DPS codes are selected in a fixed order. The switch filter deliberately retains all observed Boolean, Enum, Integer and String codes and only excludes duplicate light codes.
- UX/DE/EN: localized region selector, reauth without revalidating old data, corrected option text for disabled entities and more precise sensor names. The docs now state clearly that no app login is needed at runtime only.
- Tests/CI: 81 tests passing, `pytest.ini` with `strict-markers`/`strict-config`, `validate.yml` with concurrency and timeouts, Ruff and formatting clean.

<details>
<summary>Deutsch</summary>

### Deutsch

- Qualitäts-Audit der Integration ohne Funktionsverlust: alle bestehenden Plattformen, Entitäten, Services, Automationen, Dashboards und Konfigurationen bleiben erhalten.
- API-Härtung: HTTP-Status werden geprüft (401/403/429/5xx), Token-Refresh ist gegen parallele Requests abgesichert, kurze Token-Laufzeiten werden begrenzt und die Geräteliste unterstützt Pagination.
- Coordinator: Shadow-Werte werden alle 60 Sekunden aktualisiert und bei leerer oder fehlgeschlagener Antwort sofort erneut versucht; neue Lader-Sensoren erscheinen dynamisch, sobald Daten eintreffen. Fehlgeschlagene Statuslesevorgänge markieren betroffene Geräte als unverfügbar.
- Setup-Fehler werden korrekt als `ConfigEntryNotReady`/`ConfigEntryAuthFailed` gemeldet; Repairs werden gedrosselt und beim Entfernen des Eintrags gelöscht. Ein abgelehnter Befehl (1106) erzeugt einen Repair und eine lokalisierte `ServiceValidationError`.
- Datenschutz: Redaction und Pseudonymisierung für Tokens, Secrets, Access-ID/Secret-Werte, Geräte-IDs, UIDs, Stream-URLs und `m3u8`; Diagnostics enthalten weiterhin keine vertraulichen Werte.
- Stabilität der Entity-IDs: Light- und Cover-DPS-Codes werden in fester Reihenfolge gewählt. Der Switch-Filter behält bewusst alle live beobachteten Boolean-, Enum-, Integer- und String-Codes bei und schließt nur doppelte Light-Codes aus.
- UX/DE/EN: lokalisierte Regionsauswahl, Reauth ohne erneute Validierung alter Daten, korrekte Options-Texte zu deaktivierten Entitäten und präzisere Sensorbezeichnungen. Die Doku beschreibt jetzt eindeutig, dass nur zur Laufzeit kein App-Login nötig ist.
- Tests/CI: 81 Tests grün, `pytest.ini` mit `strict-markers`/`strict-config`, `validate.yml` mit Concurrency und Timeouts, Ruff und Formatierung sauber.

</details>

---

## [0.2.3] - 2026-11-27

### English

- The climate entity now uses `native_current_temperature`, `native_target_temperature` and `_attr_native_temperature_unit`, removing deprecation warnings that would become errors in Home Assistant 2027.11.
- Removed a duplicate `TARGET_TEMPERATURE` feature assignment for devices with a `mode` DPS.
- Version and documentation updated to 0.2.3; 49 tests passing, Ruff clean.

<details>
<summary>Deutsch</summary>

### Deutsch

- Die Climate-Entity nutzt jetzt `native_current_temperature`, `native_target_temperature` und `_attr_native_temperature_unit`. Damit verschwinden die Deprecation-Warnungen, die ab Home Assistant 2027.11 zum Fehler würden.
- Ein doppelt gesetztes `TARGET_TEMPERATURE`-Feature bei Geräten mit `mode`-DPS wurde entfernt.
- Version und Dokumentation auf 0.2.3 nachgezogen; 49 Tests grün, Ruff sauber.

</details>

---

## [0.2.2] - 2026-11-27

### English

- Live fix: Tuya sometimes returns integer function `values` as a JSON string. The client now normalizes such values into a dictionary; the `number` platform skips invalid or incomplete ranges instead of failing setup.
- Two new regression tests (JSON-string normalization and robust number setup); 49 tests passing, Ruff clean.
- Version and documentation updated to 0.2.2.

<details>
<summary>Deutsch</summary>

### Deutsch

- Live-Fix: Tuya liefert `values` von Integer-Funktionen teilweise als JSON-String. Der Client normalisiert solche Werte jetzt zu einem Dictionary; die `number`-Plattform überspringt ungültige oder unvollständige Bereiche statt beim Setup abzubrechen.
- Zwei neue Regressionstests (JSON-String-Normalisierung und robustes Number-Setup); insgesamt 49 Tests grün, Ruff sauber.
- Version und Dokumentation auf 0.2.2 nachgezogen.

</details>

---

## [0.2.1] - 2026-11-27

### English

- CI: The automatic reauth flow is suppressed during teardown of the auth-failure test, so all 47 tests also pass on the GitHub runner.
- HACS metadata: repository topics and local brand assets (`icon.png`, `icon@2x.png`) added; HACS validation is now fully green.
- Documentation and version updated to 0.2.1.

<details>
<summary>Deutsch</summary>

### Deutsch

- CI: Der Autostart der Reauth-Flows wird im Auth-Fehler-Test während der Teardown-Phase unterdrückt; damit laufen alle 47 Tests auch auf dem GitHub-Runner sauber.
- HACS-Metadaten: Repository-Topics und eigene Brand-Assets (`icon.png`, `icon@2x.png`) ergänzt; die HACS-Validierung ist damit vollständig grün.
- Dokumentation und Version auf 0.2.1 nachgezogen.

</details>

---

## [0.2.0] - 2026-11-27

### English

- Thing shadow client (`GET /v2.0/cloud/thing/{id}/shadow/properties`) with 16 flat charger sensors for voltage, current, power, energy, charge current and firmware.
- `camera` platform using short-lived HLS URLs from `POST /v1.0/devices/{id}/stream/actions/allocate`; no URL in state, attributes, logs, recorder or diagnostics.
- Coordinator loads shadow data once per device, reports missing IoT Core authorization as a repair and starts reauth on authentication failures.
- Options for shadow data and camera; `OptionsFlowWithReload` reloads the entry after saving.
- Redaction extended to `stream_url`, `url`, `m3u8` and `token`; diagnostics contain shadow codes only, not values.
- 47 tests passing, Ruff check and format clean, live probe with 8 devices and 23 shadow properties successful.
- Added test dependency `PyTurboJPEG`: HA imports `turbojpeg` when loading the camera platform.

<details>
<summary>Deutsch</summary>

### Deutsch

- Thing-Shadow-Client (`GET /v2.0/cloud/thing/{id}/shadow/properties`) mit 16 flachen Lader-Sensoren für Spannung, Strom, Leistung, Energie, Ladestrom und Firmware.
- `camera`-Plattform mit kurzlebigen HLS-URLs aus `POST /v1.0/devices/{id}/stream/actions/allocate`; keine URL in State, Attributen, Logs, Recorder oder Diagnostics.
- Coordinator lädt Shadow-Daten einmal pro Gerät, meldet fehlende IoT-Core-Autorisierung als Repair und startet bei Auth-Fehlern den Reauth-Flow.
- Optionen für Shadow und Kamera; `OptionsFlowWithReload` lädt den Eintrag nach dem Speichern neu.
- Redaction um `stream_url`, `url`, `m3u8` und `token` erweitert; Diagnostics enthalten nur Shadow-Codes, keine Werte.
- 47 Tests grün, Ruff-Prüfung und Formatierung sauber, Live-Probe mit 8 Geräten und 23 Shadow-Properties erfolgreich.
- Testabhängigkeit `PyTurboJPEG` ergänzt: HA importiert `turbojpeg` beim Laden der Kamera-Plattform.

</details>

---

## [0.1.0] - 2026-11-27

### English

- Live feasibility proof for project token only (Access ID/Secret), no app login.
- Config flow with Access ID, Access Secret and region; reauth and interval options.
- Async OpenAPI client with HMAC-SHA256, token cache and error classes.
- `DataUpdateCoordinator` for device list, status, functions and specifications.
- Dynamic entities: switch, sensor, number, light, climate, cover.
- Diagnostics with redaction and repairs for API/region problems.
- Unit tests and documentation (de/en).

<details>
<summary>Deutsch</summary>

### Deutsch

- Live-Machbarkeitsbeweis für reinen Projekt-Token (Access ID/Secret) ohne App-Login.
- Config Flow mit Access ID, Access Secret und Region; Reauth und Intervall-Optionen.
- Async OpenAPI-Client mit HMAC-SHA256, Token-Cache und Fehlerklassen.
- `DataUpdateCoordinator` für Geräteliste, Status, Funktionen und Spezifikationen.
- Dynamische Entitäten: Switch, Sensor, Number, Light, Climate, Cover.
- Diagnostics mit Redaction und Repairs für API-/Regionsprobleme.
- Unit-Tests und Dokumentation (de/en).

</details>
