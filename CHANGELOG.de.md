# Changelog / Änderungen

> Nachträgliche Einordnung (29.11.2026): Die Einträge 0.4.8 bis 0.4.21 beschreiben die jeweils damals erreichte Erkenntnis; die live gemessenen Ergebnisse einschließlich der widerlegten Hypothesen stehen in den zugehörigen GitHub-Release-Notes und im Architektur-Log. 0.4.22 schließt die Kette mit dem nachgewiesenen Streamwechsel ab; 0.4.23 härtet die Filterung gegen ein einzelnes Mainstream-Fragment im ersten Fenster ab; 0.4.24 korrigiert eine zu früh akzeptierte 2:1-Mehrheit und den wirkungslosen Zeitfallback; 0.4.25 entfernt zwei ungenutzte Logger und dokumentiert den dritten CodeQL-Befund als False Positive.


---

## [0.4.45] - 2026-12-16

- Geräte-Registry-Ownership-Kollision aus dem HACS-Default-Review behoben (`hacs/default#15359`): Geräte-Identifier verwenden nur noch `(tuya_project_cloud, <Geräte-ID>)` und ergänzen keinen Core-Tuya-Identifier mehr. Stale-Device-Cleanup löst nur noch die Config-Entry-Zuordnung dieser Integration, statt einen gemeinsamen Geräte-Registry-Eintrag zu löschen.
- Upgrade-Migration ergänzt, die den Legacy-Identifier `(tuya, <Geräte-ID>)` bei bestehenden Geräten entfernt und fremde Config-Entry-Zuordnungen erhält. Live-HA-Registry-Verifikation bestätigte und schloss den Migration-Bedarf ab.
- Regressionstests und Doku auf den Own-Identifier-Only-Vertrag aktualisiert.

<details>
<summary>English</summary>

- Fixed a device-registry ownership collision reported in HACS default review (`hacs/default#15359`): device identifiers now use only `(tuya_project_cloud, <device id>)` and no longer add the core Tuya identifier. Stale-device cleanup detaches only this integration's config entry instead of deleting a shared device registry entry.
- Added an upgrade migration that removes the legacy `(tuya, <device id>)` identifier from existing devices while preserving foreign config-entry associations. Live HA registry verification confirmed and corrected the migration need.
- Regression tests and docs updated to reflect the own-identifier-only contract.

</details>

## [0.4.44] - 2026-12-14

- **Wartung:** Ruff wurde für Test- und Lint-Umgebung von 0.17.6 auf 0.17.7 aktualisiert.
- **Dokumentation:** Ein wiederverwendbarer MAI-2-Flash-Maintainer-Prompt für Issue-, PR-, Release- und öffentliche Kommentarabläufe wurde ergänzt.
- **Dokumentation:** Beschädigte Satzfragmente in beiden Architektur-Dokumenten wurden korrigiert.
- **Bekannte externe Grenze:** Issue #20 zu Akku-Kameras bleibt offen. Tuya hat bestätigt, dass die Cloud bei mindestens einem stromsparenden Türspion keine Medien erhält; Repository-Änderungen können kein Bild erzeugen, solange das Gerät keine Medien sendet.

## [0.4.43] - 2026-12-14

- **Wartung:** Beide CodeQL-Workflow-Schritte wurden auf `github/codeql-action` 4.39.6 aktualisiert. Ein gemeinsamer Commit für `init` und `analyze` verhindert gemischte CodeQL-Versionen und damit CI-Ablehnungen.
- **Wartung:** Dependabot bündelt künftige `github/codeql-action/*`-Updates in einer gemeinsamen Gruppe.
- **Bekannte externe Grenze:** Issue #20 zu Akku-Kameras bleibt offen. Tuya hat bestätigt, dass die Cloud bei mindestens einem stromsparenden Türspion keine Medien erhält; dieses Repository kann kein Bild erzeugen, solange die Gerätesicht oder die Cloud keinen Stream sendet.

## [0.4.42] - 2026-12-11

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

---

## [0.4.42-beta.18] - 2026-12-11

- **Fehlerbehebung:** Eine WebRTC-Verbindung, die beim Entladen des Eintrags startet, lässt keinen MQTT-Client mehr laufen. Der Schließzustand wird nach jedem Warten und vor dem Speichern des Clients erneut geprüft.
- **Fehlerbehebung:** Eine abgelehnte Anfrage-Signatur (`sign invalid`, Tuya-Codes 1004/1005) bei einem Lesezugriff wird einmal mit frischem Token und Zeitstempel wiederholt. Schreibzugriffe werden nie wiederholt, daher kann ein Befehl nicht zweimal laufen. Eine zweite Ablehnung verlangt weiterhin eine Neuanmeldung.
- **Fehlerbehebung:** Eine HTTP-200-Antwort auf die HLS-Playlist-Anfrage, die keine Playlist ist (zum Beispiel ein einfacher Fehlertext wie „session not found“), zählt als fehlgeschlagener Abruf und löst eine frische Stream-Allokation aus.
- **Unverändert:** Keine Entität, Entity-ID, Unique-ID, Geräte-Identifier oder Schreibpfad ändert sich.
- **Nicht live geprüft:** Diese Korrekturen sind durch Tests und CI belegt. Auf einem echten Gerät sind sie noch nicht bestätigt. Das schwarze Bild der Akku-Kameras (Issue #20) bleibt unverändert.

---

## [0.4.42-beta.17] - 2026-12-11

- **Neu:** Pro Gerät ein diagnostischer `Verbindung`-Binärsensor. Er zeigt, ob die Tuya-Cloud das Gerät gerade als online führt, und bleibt verfügbar, während das Gerät offline ist; so ist im Verlauf sichtbar, wann ein Gerät ausfiel. Die Ergänzung ist additiv: bestehende Entitäten, Entity-IDs, Unique-IDs und Namen bleiben gleich. Am nützlichsten ist er für Akku-Kameras und Türspione, die zwischen Ereignissen schlafen.
- **Belegt:** Auf Home Assistant 2026.12 mit `0.4.42-beta.16` enthält das Systemlog die `DeviceInfo`-Warnung dieser Integration nicht mehr. Die beiden Änderungen aus beta.16 (Schlüsselwort-`sw_version`, Community-Vorlagen) wurden installiert und ein Neustart abgeschlossen.

---

## [0.4.42-beta.16] - 2026-12-11

- **Fehlerbehebung:** Die Firmware-Version (`sw_version`) wird der Home-Assistant-Geräteinfo jetzt als Schlüsselwort-Argument übergeben statt per Dictionary-Zuweisung. Home Assistant 2026.12 liefert `DeviceInfo` als Dataclass; die Dictionary-Schreibweise ist dort veraltet und entfällt in 2027.12. Geräte-Identifier, Name und Modell bleiben gleich, ebenso der Firmware-Wert. Alle Entitäten bleiben unverändert.
- **Community:** Issue-Formulare und eine Pull-Request-Vorlage unter `.github/` fragen Version, Diagnose und Reproduktionsschritte ab und erinnern daran, keine Seriennummern, Stream-URLs oder Tokens zu posten.
- **Unverändert:** Keine Entität, Entity-ID, Unique-ID, Device-Identifier oder Schreibpfad ändert sich. Bestehende Entitäten behalten ihre Namen und IDs.

---

## [0.4.42-beta.15] - 2026-12-07

- **Neu:** Ereignis `Klingelbild` für Türspione, deren Shadow `doorbell_pic` meldet. Es löst aus, wenn ein neues Bild erscheint. Eine neu signierte Bild-URL löst nicht erneut aus. Noch nicht live geprüft: dafür braucht es ein echtes Klingelbild.
- **Neu:** Ist ein Akku-Gerät im Schlafmodus, meldet das Log, dass der Befehl beim Aufwachen wirkt. Die Cloud nimmt den Befehl in diesem Fall an, der Schalter ändert sich aber erst, wenn das Gerät aufwacht.
- **Korrektur:** Der offizielle Wasserzeichen-Schalter nutzt denselben Datenpunkt wie unser Schalter `basic_osd`, es fehlt also nichts. Issue #38 hat das als Lücke aufgeführt; das ist dort korrigiert.
- **Unverändert:** Alle bestehenden Entitäten behalten Namen und IDs.

---

## [0.4.42-beta.14] - 2026-12-06

- **Fehlerbehebung:** Die Alarm-Ereignis-Entität löst nicht mehr bei jeder Abfrage aus. Sie liest den Shadow-Wert und erkennt einen Alarm über Befehl, Typ und Bildpfad. In einer Live-Prüfung mit 0.4.42-beta.13 änderte sich der Digest etwa 20 Minuten lang nicht, und das letzte Ereignis stimmte mit der Cloud-Zeit der Shadow-Eigenschaft überein.
- **Nicht vollständig erklärt:** Warum 0.4.42-beta.11 weiter wiederholt ausgelöst hat, ist nicht geklärt. Die Diagnose-Traces von 0.4.42-beta.13 zeigten während der Prüfung keine Änderung. Wiederholte Ereignisse bitte mit der Versionsnummer melden.
- **Entfernt:** Der vorübergehende Diagnose-Trace aus 0.4.42-beta.13.

---

## [0.4.42-beta.13] - 2026-12-06

- **Diagnose:** Die Alarm-Ereignis-Entität schreibt eine Warnung ins Log, wenn sich ihr Digest ändert, mit kurzen Digest-Präfixen und dem Cloud-Zeitstempel der Shadow-Eigenschaft. Keine Nutzlast wird protokolliert. Dieser Build ist vorübergehend und dient dazu, die Ursache der wiederholten Ereignisse zu finden, die 0.4.42-beta.11 und 0.4.42-beta.12 noch zeigen. Er ändert keinen gemeldeten Wert.

---

## [0.4.42-beta.12] - 2026-12-06

- **Diagnose:** Die Alarm-Ereignis-Entität protokolliert ihre Zustandswechsel auf Debug-Ebene, nur mit kurzen Digest-Präfixen und ohne Nutzlast. Dieser Build dient dazu, die Ursache der wiederholten Ereignisse zu finden, die 0.4.42-beta.11 noch zeigt. Er ändert nichts an den gemeldeten Werten.

---

## [0.4.42-beta.11] - 2026-12-06

- **Fehlerbehebung:** Die Alarm-Ereignis-Entität hat nach 0.4.42-beta.10 weiter wiederholt ausgelöst, obwohl dieses Release den Fehler behoben haben sollte. Die Statusnutzlast speichert jedes Bild verschlüsselt mit einem bei jedem Lesen neuen IV; dasselbe Bild wirkte deshalb bei jeder Abfrage neu. Die Alarm-Entität liest jetzt den Shadow-Wert, dort sind die Bildpfade stabil, und erkennt einen Alarm über Befehl, Typ und Bildpfad. Einträge ohne stabilen Pfad tragen nichts zur Identität bei. Die Entität entsteht nur für Geräte, deren Shadow den Alarm meldet.

---

## [0.4.42-beta.10] - 2026-12-06

- **Fehlerbehebung:** Die Alarm-Ereignis-Entität hat ohne Erkennung wiederholt ausgelöst. Tuya stellt die Bild-URL bei jedem Lesen neu signiert aus, und die Entität hat jede neue Signatur als neue Erkennung gewertet. Ereignisse werden jetzt über den Bildpfad erkannt, eine neu signierte URL ist kein neues Ereignis. Betroffen waren auch 0.4.42-beta.8 und 0.4.42-beta.9; dort feuerte die Entität etwa alle 30 bis 40 Sekunden.

---

## [0.4.42-beta.9] - 2026-12-06

- **Neu:** Die Alarm-Ereignis-Entität (zuvor `Personenerkennung`, jetzt `Alarm`) meldet auch die Klingelnachricht des Türspions (`cmd: ipc_doorbell`) als Ereignistyp `doorbell_message`. Zuvor erzeugte ein Klingelbild kein Ereignis.
- **Geändert:** Der Ereignistyp für eine Klingelnachricht heißt nach der Nachricht, die sie trägt, nicht nach einem Tastendruck, denn die Nutzlast belegt keinen Tastendruck. Kein Release enthielt den früheren Namen.

---

## [0.4.42-beta.8] - 2026-12-06

- **Effizienz:** Legacy-Funktionen und -Spezifikationen, die die Cloud als nicht unterstützt meldet, werden nicht mehr bei jeder Statusaktualisierung angefragt, sondern nach einer Stunde erneut. Funktionierende Geräte behalten ihre Daten; nichts wird entfernt.
- **Sicherheit:** Der lokale HLS-Proxy lehnt Hostnamen ohne Punkt ab, etwa `http://nas/...`. Solche Namen werden nur über die lokale Suchdomäne aufgelöst. Öffentliche Tuya-Stream-Hosts sind unverändert. `SECURITY.md` beschreibt das genau.
- **Neu:** Ereignis-Entität `Personenerkennung` für Geräte, die `alarm_message` melden. Sie löst `human_detected` aus, wenn das Gerät eine Personenerkennung meldet (`cmd: ipc_human`). Der erste Wert nach dem Start setzt nur die Basis, ein Neustart wiederholt also nicht die letzte Erkennung. Bestehende Entitäten bleiben unverändert.
- **Geändert:** `add_ele` (Energie) ist jetzt eine einfache Messung in kWh statt eines `total_increasing`-Zählers. Der Wert bleibt gleich. Die Langzeitstatistik liest nicht mehr jede Änderung als Zählerstand, daher endet die Historie dieser Entität mit dem Update. Die Energiesensoren aus dem Shadow bleiben unverändert.

---

## [0.4.42-beta.7] - 2026-12-06

- **Hinweis:** Dieses Pre-Release fasst die Beta-Reihe 0.4.42 (beta.1 bis beta.6) in `main` zusammen. Die einzelnen Korrekturen stehen in ihren eigenen Einträgen weiter unten.
- **Doku:** Die README ist jetzt auf Englisch (Hauptfassung), Deutsch, Französisch und Spanisch verfügbar (`README.de.md`, `README.fr.md`, `README.es.md`). Der eingebettete deutsche Abschnitt wurde aus `README.md` entfernt; `README.de.md` ist die deutsche Fassung.
- **Fix:** Die Zeitstempel-Korrektur nutzte eine strikte AES-Entschlüsselung und -Verschlüsselung. Tuya-Segmente, deren Länge kein Vielfaches von 16 Byte ist, wurden unverändert durchgereicht, ohne umgeschrieben zu werden. Dadurch blieb an dieser Grenze ein Zeitsprung. Der Rebase-Pfad nutzt jetzt die Helfer mit Rest-Toleranz, die der übrige Proxy bereits nutzt. Ein Regressionstest deckt ein Segment mit drei Paketen ab.
- **Doku:** README, bekannte Grenzen und Fehlersuche beschreiben den offenen Akku-Kamera-Fall und wie man ihn meldet.
- **Bekannte Grenze:** Bei mindestens einem Akku-Kamera-Modell liefert die Tuya-Cloud-HLS-Quelle schwarze Frames (gemessene Helligkeit rund 0,4 von 255), während die Hersteller-App über einen Peer-to-Peer-Kanal ein Bild zeigt, den die Cloud-API nicht bereitstellt. Der Hersteller wurde zu Firmware und Lizenzbedingungen gefragt. Bei diesem Modell ist die Streampipeline stabil, das Bild bleibt aber schwarz.
- **Prüfung:** 453 Tests, `ruff check`, `ruff format --check`, HACS, Hassfest und CodeQL laufen grün. Live-Prüfung auf Home Assistant: keine Zeitstempelsprünge, Playlist-Reloads oder Paketfehler in der Pipeline; das betroffene Modell zeigt ein schwarzes Bild.

---

## [0.4.42-beta.6] - 2026-12-05

- **Ursache:** Die Zeitachsen-Korrektur hat an jeder Segmentgrenze einen Frame doppelt addiert und für den 29,97-fps-Stream von Tuya eine Framelänge von 25 fps (3600 Ticks) verwendet. In der eigenen HLS-Ausgabe von Home Assistant gemessen: An jeder 2-Sekunden-Segmentgrenze eine Lücke von 4197 Ticks (rund 46 ms) in der fMP4-`tfdt`-Zeitachse. Der Player erhält das bei jedem Segment als Zeitachsen-Diskontinuität, der Decoder startet etwa alle zwei Sekunden neu.
- **Lösung:** Die Framelänge ist 3003 Ticks (29,97 fps), und der nächste DTS-Wert rückt genau um einen Frame vor.
- **Risiko:** Nur die DTS-Zeitachse der HLS-Akku-Kameras ändert sich; Segmentbytes, Schlüssel und Audio-Entfernung bleiben unverändert. Eine Kamera mit anderer Bildrate bräuchte eine eigene Framelänge.
- **Ergebnis:** Der bestehende Kontinuitätstest prüft jetzt den exakten Frame-Schritt; die vollständige Suite läuft grün (453 Tests), `ruff check` und `ruff format --check` sind sauber. Die Live-Prüfung auf Home Assistant folgt in diesem Release.

## [0.4.42-beta.5] - 2026-12-05

- **Ursache:** Akku-Kameras streamen nur per HLS. An ihnen hing trotzdem der WebRTC-Provider von go2rtc in Home Assistant, daher bot das Frontend zuerst WebRTC an. go2rtc kann für diese HLS-Quelle kein WebRTC beantworten: Ein Live-Test erhielt innerhalb von 0,2 s ein Fehler-Event, während die netzbetriebene Pan/Tilt-Kamera innerhalb von 0,3 s eine Answer erhält. Das Frontend fällt nicht zurück und bleibt bei der Ladeanimation.
- **Lösung:** Akku-Kameras mit HLS-Quelle behalten keinen go2rtc-WebRTC-Provider mehr. Das Frontend bietet deshalb nur HLS an und nutzt den HLS-Stream, dessen Abspielbarkeit verifiziert wurde.
- **Risiko:** Akku-Kameras verlieren den (nicht funktionierenden) go2rtc-WebRTC-Pfad. Netzbetriebene Kameras und das optionale native WebRTC bleiben unverändert.
- **Ergebnis:** Zwei Regressionstests; die vollständige Suite läuft bis auf den bestehenden zeitabhängigen Shadow-Test grün. Die Live-Prüfung auf Home Assistant folgt in diesem Release.

## [0.4.42-beta.4] - 2026-12-05

- **Zu prüfende Ursache:** Bei Akku-Kameras aktiviert die Integration das Stream-Vorladen von Home Assistant. HA öffnet dann eine zusätzliche Upstream-Session zur selben Quelle, während das Akku-Gerät jeweils nur eine kurze Session bedient. Das ist eine Hypothese für den Videostillstand, noch nicht bestätigt.
- **Änderung:** Bei Akku-Kameras (HLS) wird `preload_stream` ausgeschaltet; netzbetriebene Kameras behalten es.
- **Risiko:** Der Streamstart bei Akku-Kameras kann etwas länger dauern. Das Vorladen wurde gegen einen Hänger im Stop-Pfad von Home Assistant eingeführt; kehrt dieser Hänger zurück, ist diese Änderung als Erstes zurückzunehmen.
- **Ergebnis:** Zwei Tests decken die Einstellung für beide Kameratypen ab. Die vollständige Suite läuft bis auf den bestehenden zeitabhängigen Shadow-Test grün.

## [0.4.42-beta.3] - 2026-12-05

- **Ursache:** Die lokale Playlist hat `#EXT-X-DISCONTINUITY-SEQUENCE` aus der Allokationsgeneration abgeleitet. Generationen zählen auch Erneuerungen ohne neues Segment mit, und ein Sessionwechsel trug nicht immer ein `#EXT-X-DISCONTINUITY`-Tag. Live gemessen: Am Sessionwechsel fehlte das Tag im Fenster, und die Sequenz blieb bei 0, obwohl das erste Segment der vorigen Session das Fenster bereits verlassen hatte. Ein Client kann die Zeitachse in diesem Zustand nicht zuverlässig abgleichen (RFC 8216).
- **Lösung:** Der Proxy zählt die DISCONTINUITY-Tags, die das Fenster verlassen, und veröffentlicht diesen Zähler. Jeder Sessionwechsel im Fenster bekommt sein eigenes Tag.
- **Risiko:** Nur die Playlist-Tags ändern sich. Segmentbytes, Zeitstempel, Schlüssel und Audio-Entfernung bleiben unverändert. Ein bestehender Test hat die alte Konstante 0 erwartet; er erwartet jetzt den RFC-konformen Wert.
- **Ergebnis:** Ein neuer Regressionstest und der angepasste Sliding-Window-Test. Die vollständige Suite läuft grün (451 Tests), `ruff check` und `ruff format --check` sind sauber. Eine Live-Prüfung der Playlist zeigt das Tag am Sessionwechsel und den Zähler auf 1, nachdem die alte Session das Fenster verlassen hat.

## [0.4.42-beta.2] - 2026-12-05

- **Ursache:** Der HLS-Proxy hat eine Live-Playlist nach 2 Sekunden ohne neues Segment als eingefroren betrachtet. Tuya liefert nur alle paar Sekunden ein neues 2-Sekunden-Segment, daher hat der Proxy bei fast jeder Playlist-Abfrage eine neue Tuya-Session angefordert. Jede neue Session hat das Fenster mit ihren ersten zwei Segmenten neu begonnen. Live am Türspion gemessen: eine neue Allokation pro Abfrage, während eine einzelne Session etwa 30 Sekunden Medien liefert.
- **Lösung:** Der Stale-Timeout beträgt 8 Sekunden. Eine Session wird erst nach mehreren Segmentdauern ohne Fortschritt oder bei Ablauf der Allokation erneuert.
- **Risiko:** Eine eingefrorene Session wird bis zu 6 Sekunden später erneuert als bisher. Wiedergabefortschritt, Schlüsselbehandlung und Audio-Entfernung bleiben unverändert.
- **Ergebnis:** Ein Regressionstest; er schlägt mit dem alten 2-Sekunden-Timeout fehl und besteht jetzt. Die vollständige Suite läuft grün, `ruff check` und `ruff format --check` sind sauber.

## [0.4.42-beta.1] - 2026-12-05

- **Ursache:** Tuya muxt jedes HLS-Segment eigenständig und setzt die MPEG-TS-Continuity-Counter bei 0 zurück. FFmpeg markiert das letzte PES-Paket vor jedem Sprung als korrupt, dadurch geht an jeder Segmentgrenze ein Frame verloren. Die Meldungen „Packet corrupt“ des Stream-Workers beim Türspion passen zu diesem Muster.
- **Lösung:** Der Proxy setzt den Continuity-Counter jedes PIDs ab dem vorangehenden Segment desselben Fensters fort (`continue_counters` in `hls_ts.py`, je Segment als `cc_end` gespeichert). Pakete ohne Payload und Null-Pakete bleiben unverändert; ein PID ohne bekannten Vorgänger behält seine ursprünglichen Counter.
- **Risiko:** Nur die Continuity-Counter-Bits von Payload-Paketen ändern sich. Zeitstempel, Verschlüsselung und Audio-Entfernung bleiben unverändert. Dieses Beta soll zeigen, ob die Counter-Korrektur allein für stabiles Video am Türspion reicht; die Ursache des verbleibenden Wiedergabe-Stillstands ist noch nicht bestätigt.
- **Ergebnis:** Fünf neue Unit-Tests; die vollständige Suite läuft grün, `ruff check` und `ruff format --check` sind sauber.

## [0.4.41] - 2026-12-04

- **Ursache:** Nach 0.4.40 blieben zwei Randfälle: Enum-Sensoren lieferten für numerische Shadow-Codes `None`, weil der Wert vor der Umwandlung mit den deklarierten Options-Strings verglichen wurde, sodass die Entität keinen Zustand zeigte; und das WebRTC-MQTT-Setup iterierte `source_topic`, ohne den Typ zu prüfen, sodass eine Liste oder ein String einen `AttributeError` aus dem Setup warf.
- **Lösung:** Ein Enum-Sensor liefert jetzt die Stringform des Werts und validiert sie gegen die deklarierten Optionen („300“ wird gemeldet, wenn „300“ eine Option ist). Das WebRTC-Setup liest `source_topic` nur noch, wenn es ein Dictionary ist, passend zu den übrigen Prüfungen im selben Pfad.
- **Risiko:** Nur Enum-Shadow-Sensoren, deren deklarierte Optionen numerische Strings sind, wechseln von „kein Zustand“ auf ihren korrekten Options-String; Geräte ohne Enum-Spezifikation behalten das bisherige Verhalten. Die WebRTC-Änderung verhindert nur einen Absturz und ändert keine gültige Konfiguration.
- **Korrektur (CodeQL):** Der Zyklus zwischen `coordinator` und `charge_controller` ist entfernt; der Controller hängt jetzt von einem kleinen Protokoll ab, statt den Coordinator zu importieren. Der ungenutzte `DataUpdateCoordinator`-Import ist als expliziter Basis-Alias geführt, und die beiden redundanten `code`-Attributüberschreibungen entfallen, weil die Basis-Exception den Wert bereits speichert. Das Verhalten ist unverändert.
- **Ergebnis:** Zwei neue Regressionstests (numerische Enum-Option, nicht-Dictionary-`source_topic`); die vollständige Testsuite (444 bestanden), `ruff check`, `ruff format --check` und `git diff --check` sind grün. Entity-IDs, Unique-IDs, Device-Identifiers und Schreibpfade ändern sich nicht.

<details>
<summary>English</summary>

- **Cause:** Two edge cases remained after 0.4.40: enum sensors returned `None` for numeric shadow codes because the value was compared with the declared option strings before it was converted, so the entity showed no state; and the WebRTC MQTT setup iterated `source_topic` without checking its type, so a list or string raised `AttributeError` out of the setup.
- **Fix:** An enum sensor now returns the string form of the value and validates it against the declared options (“300” is reported when “300” is an option). The WebRTC setup reads `source_topic` only when it is a dictionary, matching the other guards in the same path.
- **Risk:** Only enum shadow sensors whose declared options are numeric strings change from “no state” to their correct option string; devices without an enum specification keep the previous behaviour. The WebRTC change only prevents a crash and does not alter a valid configuration.
- **Result:** Two new regression tests (numeric enum option, non-dict `source_topic`); the full suite, `ruff check`, `ruff format --check` and `git diff --check` are green. No entity IDs, unique IDs, device identifiers or write paths change.

</details>

---

## [0.4.40] - 2026-12-04

- **Ursache:** Nach 0.4.39 blieben zwei Lücken im API-Client: Die Geräte-Discovery brach bei der 20-Seiten-Schutzgrenze stillschweigend ab, und eine Tuya-Antwort mit unerwarteter Form (z. B. `result: null` oder ein String, wo eine Liste erwartet wird) löste einen rohen `TypeError` statt eines klaren API-Fehlers aus, der den gesamten Poll scheitern lassen konnte.
- **Lösung:** Die Discovery protokolliert bei Erreichen der Seitengrenze eine feste Warnung, wenn die Associated-User- oder Projektliste abgeschnitten wird (ohne Cursor oder IDs). Status-, Funktions-, Spezifikations- und Shadow-Antworten mit falscher Form lösen `TuyaApiError` („… response is malformed“) aus, sodass nur das betroffene Gerät als veraltet markiert wird. Eine explizite `null`-Liste gilt als leer.
- **Risiko:** Nur die Fehlerbehandlung ändert sich. Gültige Antworten werden wie bisher ausgewertet; fehlerhafte Antworten, die den Poll zuvor abbrachen, betreffen jetzt ein Gerät. Entitäten, Entity-IDs, Unique-IDs, Device-Identifiers, Schreibpfade und der Ladepfad ändern sich nicht.
- **Ergebnis:** 441 Tests grün (10 neue Regressionstests für beide Seitengrenzen, fehlerhafte Payloads und `null`-Listen). `ruff check`, `ruff format --check` und `git diff --check` sauber.

<details>
<summary>English</summary>

- **Cause:** Two API client gaps remained after 0.4.39: device discovery stopped silently when the 20-page safety cap was reached, and a Tuya response with an unexpected shape (for example `result: null` or a string where a list is expected) raised a raw `TypeError` instead of a clear API error, which could fail the whole poll.
- **Fix:** Discovery logs a fixed warning when the page cap truncates the associated-user or direct-project list (no cursors or IDs are logged). Status, functions, specifications and shadow responses with the wrong shape raise `TuyaApiError` ("… response is malformed"), so only the affected device is marked stale. An explicit `null` list is treated as empty.
- **Risk:** Only error handling changes. Valid responses are parsed exactly as before; malformed responses that previously crashed the poll now affect one device. No entities, entity IDs, unique IDs, device identifiers, write paths or the charger path change.
- **Result:** 441 tests pass (10 new regression tests for both pagination caps, malformed payloads and null lists). `ruff check`, `ruff format --check` and `git diff --check` are clean.

</details>

---

## [0.4.39] - 2026-12-03

- **Ursache:** Nach der Härtung in 0.4.38 blieben fünf API- und Entitäten-Randfälle offen: Ladestrombefehle konnten aus veralteten Shadow-Daten entstehen, Associated-User-Ermittlung konnte projekt-sichtbare Geräte verpassen, konkurrierende abgelaufene Token-Antworten konnten den Refresh mehrfach rotieren, 429/5xx waren unvollständig behandelt und der Kamera-Fallback konnte ungeeignete Berechtigungs-/Serverfehler erneut versuchen.
- **Lösung:** Ladestrombefehle verlangen jetzt einen frischen Shadow und ein 120-sekündiges Frischefenster; `/v1.0/devices` dient als zusätzlicher Projekt-Discovery-Fallback, wenn Associated-User-Ergebnisse leer oder nicht erreichbar sind, mit stabiler ID-Deduplizierung; Refresh ist gesperrt und wird pro Request höchstens einmal wiederholt; HTTP 429 und 5xx werden begrenzt einmalig wiederholt; der Kamera-Fallback versucht den User/Device-Endpunkt nur bei Unsupported-/404-Endpunktfehlern. Zusätzlich kommen rein lesende Boolean-Statussensoren, Spec-gesteuerte Ventilator-Entitäten, validierte Integer-Ranges für Licht/Rollo/Klima und Climate-Fan-/Preset-Modi aus echten Enum-Specs hinzu.
- **Risiko:** Der Projekt-Fallback kann Geräte in Projekten hinzufügen, in denen nur der direkte Endpunkt sie sieht; Associated-User bleibt primär, Identitätsfelder bleiben unverändert. Fan- und Range-Entitäten nutzen ausschließlich gemeldete Specifications und behalten bei fehlender validierter Range das bisherige Verhalten. Der Wallbox-Schreibpfad bleibt auf `x_charge_current` begrenzt und prüft jetzt zusätzlich die Shadow-Frische.
- **Ergebnis:** 431 Tests grün, einschließlich API-Fallback, Refresh-Einzelfluss, 429/5xx, stale Shadow, Stream-Fallback, Binärsensor, Fan und Spec-Ranges. `ruff check`, `ruff format --check` und `git diff --check` sauber. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Schreibpfade bleiben unverändert.

<details>
<summary>English</summary>

- **Cause:** Five API and entity edge cases remained after 0.4.38: stale shadow charge writes, project devices missed by associated-user discovery, refresh-token over-rotation, incomplete 429/5xx handling and camera fallback for unsuitable server/authorization errors.
- **Fix:** Charge writes now require fresh shadow data within 120 seconds; `/v1.0/devices` is an additive direct-project discovery fallback, with stable ID deduplication; refresh is single-flight and retried once per request; HTTP 429 and 5xx are capped and retried once; camera fallback only uses the user/device endpoint for unsupported or 404 endpoint errors. Read-only Boolean status sensors, specification-driven fan entities, validated light/cover/climate ranges and climate fan/preset modes from real Enum specifications are also included.
- **Risk:** The project fallback may add devices only visible through the direct endpoint; associated-user discovery remains primary and identities stay unchanged. Fan/range entities use reported specifications and preserve prior behavior where no valid range exists. Wallbox writes remain restricted to `x_charge_current` and now require fresh shadow data.
- **Result:** 431 tests pass, including API fallback, refresh single-flight, 429/5xx, stale shadow, stream fallback, binary sensor, fan and spec-range coverage. Ruff, format and diff checks are clean; all existing IDs and write paths remain unchanged.

</details>

---

## [0.4.38] - 2026-12-02

- **Ursache:** Die API-Spezifikation und der bestehende Client hatten trotz sicherem Token- und Paging-Code fünf Abweichungen: ungültige oder abgelaufene Projekt-Tokens konnten eine manuelle Reauthentifizierung erzwingen, HTTP 429 hatte keine verzögerungsbewusste Behandlung, `Retry-After` wurde nicht ausgewertet, die Geräte-Pagination kannte nur eine Response-Form und bekannte Geräte-Metadaten wurden nicht konsistent aktualisiert.
- **Lösung:** Fünf additive API-Spezifikations-Quickwins: Refresh-Token-Rotation über `/v1.0/token/{refresh_token}`; einmalige gesperrte Erneuerung bei errno 1010/1011 und HTTP 401/403; HTTP-429-Auswertung mit `Retry-After` als Sekunden oder HTTP-Datum und einem einmaligen Retry; Geräte-Pagination für `result.devices[]` und `result.list[]`; Aktualisierung von Kategorie, Produkt-ID/-Name, UID und Owner-ID ohne Identitätsänderung.
- **Risiko:** Serverseitige Refresh- oder Retry-Anweisungen verschieben den nächsten API-Zeitpunkt; Wartezeiten sind auf 60 Sekunden begrenzt, es gibt höchstens einen Retry und alle vorhandenen Entitäts-/Geräteidentitäten sowie Schreibpfade bleiben erhalten.
- **Ergebnis:** Neue Regressiontests decken die fünf Härtungen ab. Die vollständige GitHub-CI muss vor der Veröffentlichung grün sein.

<details>
<summary>English</summary>

- **Cause:** The API specification and existing client had five defensive gaps despite secure token and paging code: invalid or expired project tokens could require manual reauthentication, HTTP 429 had no delay-aware handling, `Retry-After` was ignored, device pagination accepted only one response shape, and known device metadata was not refreshed consistently.
- **Fix:** Five additive API quickwins: refresh-token rotation through `/v1.0/token/{refresh_token}`; one locked refresh and retry for errno 1010/1011 and HTTP 401/403; HTTP 429 handling with `Retry-After` as seconds or an HTTP date and a single bounded retry; pagination for both `result.devices[]` and `result.list[]`; category, product ID/name, UID and owner metadata refresh without identity changes.
- **Risk:** Server refresh or retry guidance changes the next API timing; waits are capped at 60 seconds, retries are single, and all existing entity/device identities and write paths remain unchanged.
- **Result:** New regression tests cover all five hardening areas. GitHub CI must pass before publication.

</details>

---

## [0.4.37] - 2026-12-01

### Deutsch

- **Ursache:** Die öffentliche Dokumentationsrichtlinie wurde geändert: Englisch ist nun die primäre, direkt sichtbare Sprache; Deutsch folgt als auswählbarer `<details>`-Block. Dieses Repository hatte weiterhin ein deutsches `README.md` plus `README.en.md` sowie getrennte `*.en.md`-Dokumentpaare, sodass neue Besucher Deutsch zuerst sahen und Marketplace-Lesende die Sprache nicht direkt umschalten konnten.
- **Lösung:** `README.md` ist jetzt englisch mit einklappbarem deutschen Abschnitt, `README.de.md` ist die eigenständige deutsche Fassung. Die vier Dokumentpaare (`architektur`, `machbarkeit`, `api-testplan`, `xtend-feature-matrix`) folgen demselben Muster: `docs/<name>.md` ist englisch, `docs/<name>.de.md` deutsch. `SECURITY.md` und alle Changelog-Einträge wurden auf Englisch zuerst mit deutschen Details umgestellt, alle internen Links aktualisiert. Historische Release-Beschreibungen werden ebenso migriert, ohne Tags, Commit-Historie oder Release-Artefakte zu verändern.
- **Risiko:** Alte Lesezeichen auf `README.en.md` oder die früheren deutschen Pfade `docs/<name>.md` müssen möglicherweise aktualisiert werden; GitHub leitet umbenannte Dateien meist weiter, Rohlinks folgen jedoch nicht. Dies ist ein reines Dokumentationsrelease: keine Entitäten, Entity-IDs, Unique-IDs, Device-Identifiers, Schreibpfade oder Automationen ändern sich.
- **Ergebnis:** 413 Tests grün, `ruff check`, `ruff format --check`, `git diff --check`, Geheimnis-Scan und lokale Link-/Ankerprüfung sauber. Das Final Gate hat zugestimmt. Danach folgen HACS-Upgrade und Katalog-PR.


---

## [0.4.36] - 2026-12-01

### Deutsch

- **Ursache:** Die Nutzerdokumentation war historisch gewachsen und für neue Nutzer schwer einzuordnen: Die Entscheidungshilfe gegenüber der offiziellen Tuya-Integration und Xtend Tuya fehlte, die Schritte in der Tuya Developer Platform waren nicht durchgängig beschrieben, und der HACS-/Marketplace-Auftritt hatte mehrere Konformitätslücken (fehlende Manifest-Kategorien, uneindeutige Mindestversion und nicht genutztes Release-ZIP).
- **Lösung:** Das README-Paar (jetzt `README.md` und `README.de.md`) ist neu aufgebaut: Zweck, Entscheidungshilfe, sachlicher Vergleich, DE/EN-Einrichtung inklusive Cloud-Projekt, App-Konto-Verknüpfung und API-Freischaltungen, Optionen, Entitäten, Sicherheit, Fehlersuche und Grenzen. `manifest.json` erhält die drei gültigen Kategorien `hubs_protocols.smart_home_hubs`, `security_safety.cameras` und `energy.ev_charging`; das `paho-mqtt`-Requirement bleibt als von Hassfest geforderte Mindestversion `paho-mqtt>=2.1.0` erhalten. `hacs.json` setzt die Mindestversion auf 2026.8.0 und aktiviert `zip_release` mit dem geprüften Asset `tuya_project_cloud.zip`. Die historischen Dokumente sind als solche gekennzeichnet, private Pfade sind generisch formuliert, und die Xtend-Matrix enthält jetzt Ladestrom-Ziel und gemittelte Regelung.
- **Risiko:** Die höhere Mindestversion verhindert ein Upgrade auf Installationen älter als 2026.8; dort bleibt 0.4.35 nutzbar. `zip_release` ändert die Installationsquelle vom Tag-Tarball auf das bereits geprüfte Release-ZIP. Neben Dokumentation und Metadata erweitert `utils.py` die Redaktion um Standortfelder (Breite, Länge, `location`, `gps`, Adressen als exakte Keys) und erhält einen Regressionstest; `ip_address` bleibt bewusst sichtbar. Es gibt keine neuen oder entfernten Entitäten, keine geänderten Entity-IDs, Unique-IDs, Device-Identifiers und keine Änderung an Schreibpfaden oder Automatisierungen.
- **Ergebnis:** 413 Tests grün, `ruff check`, `ruff format --check`, `git diff --check` und Geheimnis-Scan sauber. Final Gate und anschließende Veröffentlichung erfolgen in der üblichen Kette; danach HACS-Upgrade und Katalog-PR.


---

## [0.4.35] - 2026-12-01

### Deutsch

- **Ursache:** Eine Prüfung aus Sicht von Sicherheit und UX fand Lücken: Der lokale HLS-Proxy rief jede URL einer Tuya-Playlist ohne Prüfung ab (Weiterleitungen, interne Adressen, unbegrenzte Antwortgrößen), seine Antworten trugen nur teilweise Sicherheits-Header, das Access Secret wurde im Klartext-Feld eingegeben und eingefügte Leerzeichen führten zu verwirrenden Signaturfehlern. Die Formulare erklärten ihre Felder nicht, neuere Entitäten hatten keine eigenen Icons, und ein Wallbox-Sensor hieß „Arbeitszustand (Rohwert)“.
- **Lösung (acht Verbesserungen, nichts entfernt):** (1) **Upstream-Prüfung:** Der Proxy ruft nur http(s)-Adressen öffentlicher Hosts ab (lokale Namen wie `localhost`, `.local`, `.lan` private, Loopback-, Link-Local- und reservierte IP-Adressen einschließlich IPv4-mapped-IPv6 sowie verkürzte, numerische oder hexadezimale IPv4-Schreibweisen wie `127.1`, `2130706433` oder `0x7f.1` werden verweigert). (2) **Geprüfte Weiterleitungen:** höchstens drei, jede Station wird erneut geprüft. (3) **Größenlimits:** Playlist 2 MiB, Schlüssel 4 KiB, Segment 32 MiB. (4) **Sicherheits-Header** an allen Proxy-Antworten (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`). (5) **Zugangsdaten:** Access Secret als verdecktes Passwortfeld ohne Autovervollständigung; eingefügte Werte werden getrimmt, leere oder Leerzeichen enthaltende Werte erreichen die Cloud nicht und zeigen den neuen Fehler „credentials_format“. (6) **Hilfetexte:** Jedes Feld der Einrichtung, der erneuten Anmeldung und der Optionen hat einen Erklärtext (DE/EN), inklusive Hinweis, wo man die Werte in der Tuya-Konsole findet und was die Optionen ändern. (7) **Icons** für alle neueren Entitäten (Select, Ladestrom-Ziel, gemittelte Regelung, Akku, Fehlercode, Raumsensor, Wallbox-Konfiguration). (8) **Klarere Namen:** „Arbeitszustand (Klartext des Geräts)“ statt „Rohwert“ und neue `SECURITY.md` (DE/EN) mit Meldeweg, Sicherheitsmodell und Empfehlungen.
- **Risiko:** Ein Tuya-Dienst, der Segmente von einem Host in einem privaten Adressraum oder mit Namen `.local`/`.lan` liefert, würde nicht mehr abgerufen (in Live-Proben nicht beobachtet); Segmente über 32 MiB und Playlists über 2 MiB werden verworfen (üblich sind etwa 150 KB je Segment). Aufgelöste DNS-Namen werden nicht erneut geprüft. Die Passwortmaskierung ändert nur die Eingabe, nicht das Speicherformat. Die geänderten Texte und der neue Name wirken auf Anzeige und Übersetzung, nicht auf Entity-IDs oder Unique-IDs.
- **Ergebnis:** 412 Tests grün (48 neue: Upstream-Prüfung, Weiterleitungen, Größenlimits, Header, Zugangsdaten-Normalisierung, Hilfetexte, Icons), `ruff` und Geheimnis-Scan sauber. Alle Funktionen bleiben erhalten; bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.


---

## [0.4.34] - 2026-11-30

### Deutsch

- **Ursache:** Der `dé EV Charger` erlaubt nur die Stufen 6, 8, 10, 13 und 16 A. Beim Abrunden gehen im Mittel 0,69 kW (Lücken 6→8 und 8→10 A) bzw. 1,04 kW (10→13 und 13→16 A) bei 3 Phasen und 230 V verloren, maximal 1,38 bzw. 2,07 kW. Drei Experten (Ladenorm/Hardware, PV-Überschussladen/evcc, Regelungstechnik) wurden befragt. Ergebnis: unter 6 A (10 % Duty) ist nach IEC 61851-1 kein analoges Laden erlaubt; evcc rundet auf ganze Ampere ab und lehnt Takten ab; für grobe Stufen ist Fehlerdiffusion zwischen zwei Nachbarstufen mit Mindestverweildauer, Hysterese und Fail-safe die belastbarste Lösung; Stufenwechsel per Pilotsignal schonen das Schütz, Start/Stop-Takten nicht.
- **Lösung:** Zwei neue Entitäten (additiv) pro Wallbox: Number „Ladestrom-Ziel“ (6 A bis Installationsmaximum, Schritt 0,1 A) und Switch „Gemittelte Ladestrom-Regelung“ (Standard **aus**). Aus: das Ziel wird auf die nächste erlaubte Stufe abgerundet und einmal geschrieben (wie bisher, mit Readback). An: ein Regler (Takt 15 s) wechselt zwischen den beiden Nachbarstufen, sodass der zeitgewichtete Mittelwert dem Ziel folgt (Fehlerdiffusion in Ampere, kein starres Fenster). Sicherheitsregeln: einziger Schreibweg bleibt `async_set_charge_current` mit Stufen aus der Geräteliste (Installationsmaximum, nur `x_charge_current`); Mindestverweildauer 90 s je Stufenwechsel nach oben, Absenken beim gesenkten Ziel sofort; Totband 0,15 A; kein Schreiben und kein Credit, solange nicht geladen wird, das Gerät offline ist oder der Shadow älter als 120 s ist; Fehler führen zu Backoff (60/120/300 s) statt Wiederholung; ohne Schreiben beim Laden der Integration (ein wiederhergestellter eingeschalteter Regler kann beim ersten Takt mit frischen Daten und laufender Ladung nur absenken). Transparenz-Attribute am Ziel: aktueller Zustand, untere/obere Stufe, Anteil der oberen Stufe, Credit, Restverweildauer, Fehler.
- **Risiko:** Der Regler ändert bei aktivem Laden periodisch den Stromsollwert; das Fahrzeug braucht nach Pilotänderungen Sekunden bis zu etwa einer Minute `(unbelegt)`, und manche Fahrzeuge reagieren auf häufige Wechsel mit Pausen `(unbelegt)`. Der Netzbezug sinkt dabei nicht auf null: im Mittel bleibt ein Drittel der Mehrenergie Netzbezug (Lücke/6), der echte Solargewinn beträgt Lücke/3, lohnt sich also vor allem bei kleiner Spanne zwischen Bezugs- und Einspeisepreis. Ein Regelziel unter 6 A und Pausieren sind nicht Teil der Funktion. Eine zweite Automation auf dem „Ladestrom-Limit“ würde mit dem Regler konkurrieren. Die Wirkung bei einer echten Ladung ist `(unbelegt)`; sie wurde nur im Zustand „nicht ladend“ geprüft.
- **Ergebnis:** 364 Tests grün (23 neue mit simulierter Uhr: zeitgewichteter Mittelwert folgt dem Ziel auf 0,25 A, Mindestverweildauer eingehalten, Totband ohne Flattern, sofortiges Absenken, kein Credit ohne Ladung, begrenzter Credit, Offline/Stale/Lock/Backoff, einziger Schreibweg), `ruff` und Geheimnis-Scan sauber. Live am 30.11.2026 (HA, nicht ladend): Ziel 12,0 A wurde auf 10 A abgerundet und per Readback bestätigt, 3 A abgelehnt, bei eingeschalteter Regelung `waiting_for_charge` ohne Schreibvorgang und mit Attributen (10/13 A, Anteil 0,5), Endzustand wieder 16 A. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.


---

## [0.4.33] - 2026-11-30

### Deutsch

- **Ursache:** Der API-Scan vom 30.11.2026 hatte sieben beschreibbare Aufzählungs-Datenpunkte gefunden, für die es keine Steuerung gab (`relay_status`, `light_mode`, `record_mode`, `motion_sensitivity`, `basic_nightvision`, `cruise_mode`, `chime_ring_tune`), und die Konfigurationswerte der Wallbox (`x_plug_charge`, `x_nfc_cfg`, `x_earch_free_cfg`, `x_socket_cfg`, `x_product_varient`) hatten keine Anzeige.
- **Lösung:** Neue Plattform `select` für sieben Datenpunkt-Arten (Unique-ID `<Geräte-ID>_<Code>`, Kategorie „Konfiguration“). Sie entstehen nur, wenn das Gerät den Code als Enum-Funktion mit mindestens zwei Optionen meldet; die Optionen kommen immer vom Gerät, nie aus einer festen Liste, und gesendet wird nur eine angebotene Option. Namen und Zustände nach dem Vorbild der originalen Tuya-Integration („Verhalten nach Stromausfall“, „Anzeigelicht-Modus“, „Aufnahmemodus“, „Empfindlichkeit der Bewegungserkennung“, „Nachtsicht“, „Rundgangmodus“, „Klingelton“). Für die Wallbox gibt es fünf schreibgeschützte Diagnose-Sensoren (Plug and Charge, NFC-Freigabe, Option ohne Erdung, Aktion bei Erdungsabfrage, Produktvariante), bewusst **nicht** beschreibbar, weil diese Einstellungen Laden und Erdung betreffen. Außerdem melden ENUM-Shadow-Sensoren keinen Wert mehr außerhalb ihrer Optionen.
- **Risiko:** Die Selects ändern echte Geräteeinstellungen (zum Beispiel Aufnahmemodus der Kamera oder Verhalten der Steckdose nach Stromausfall). Beim batteriebetriebenen Türspion nimmt die Cloud den Befehl an, der gemeldete Zustand ändert sich aber nicht; ob er übernommen wird, ist `(unbelegt)`. Die Bedeutung der Werte von `cruise_mode` und `chime_ring_tune` ist `(unbelegt)`; sie erscheinen als Rohwert. Entity-IDs und Unique-IDs bestehender Entitäten bleiben unverändert.
- **Ergebnis:** 341 Tests grün, `ruff check`, `ruff format --check` und Geheimnis-Scan sauber. Live am 30.11.2026 in HA: 14 neue Select-Entitäten; Änderung und Rücksetzung per Statusabgleich bestätigt bei Steckdose (Verhalten nach Stromausfall, Anzeigelicht-Modus) und Pan/Tilt-Kamera (Aufnahmemodus, Bewegungsempfindlichkeit, Nachtsicht; Nachtsicht nach etwa 5,6 s), alle Werte danach wieder auf dem Ausgangswert. Beim Türspion (Aufnahmemodus, Nachtsicht, Klingelton) wurde der Befehl angenommen, die Rückmeldung blieb aus (siehe Risiko); Endwerte unverändert.


---

## [0.4.32] - 2026-11-30

### Deutsch

- **Ursache:** Ein Abgleich aller neun Cloud-Geräte (Status, Shadow, Entitäten) zeigte unbenutzte Datenpunkte. Außerdem erschien der „Raumsensor Flur“ (TH06WB3S) als „Temperatur (Rohwert 2)“ mit `161` und „Luftfeuchtigkeit (Rohwert 2)“ mit `55`, versteckt unter „Diagnose“: Die Skalierung wurde nur mit der Opt-in-Option `normalize_units` angewendet. Die originale Tuya-Integration zeigt dieselben Werte als normale Messsensoren (16,1 °C, 55 %).
- **Lösung:** `va_temperature`, `temp_current` und `humidity_value` gehören jetzt zu den verifizierten Standard-Interpretationen (Skalierung aus der Gerätespezifikation, Einheit aus der Spezifikation, Fahrenheit über `temp_unit_convert`). Sie erscheinen mit Messklasse und Zustandsklasse als normale Sensoren ohne Kategorie „Diagnose“ und heißen „Temperatur“ und „Luftfeuchtigkeit“. Ohne Spezifikation bleibt der Rohwert, es wird nichts geraten. **Neue Sensoren** (rein additiv, Unique-ID `<Geräte-ID>_<Code>`): `wireless_electricity` als Akku-Sensor des Türspions (standardmäßig aktiv, Diagnose) sowie `fault` (Fehlercode der vier Steckdosen), `temp_unit_convert` (Temperatureinheit des Raumsensors) und `sd_format_state` (Status der SD-Karten-Formatierung), die standardmäßig deaktiviert starten. Gefundene, aber noch nicht umgesetzte beschreibbare Datenpunkte (Kandidaten für eine spätere Select-Plattform): `relay_status`, `light_mode`, `record_mode`, `motion_sensitivity`, `basic_nightvision`, `cruise_mode`, `chime_ring_tune`.
- **Risiko:** Der Wert des Flur-Sensors ändert sich von `161` auf `16,1` und seine Einheit und Messklasse kommen hinzu; Dashboards und Verläufe, die den alten Rohwert nutzen, zeigen ab jetzt Grad Celsius und Prozent; die alten Rohwerte (161) bleiben im Verlauf, und der Wechsel von „ohne Einheit“ auf Einheit und Zustandsklasse kann in HA eine Statistik-Reparaturmeldung auslösen. Die Namen „(Kanal 2)“ und „(Kanal 3)“ werden zu „Temperatur“ und „Temperatur (aktuell)“ (Luftfeuchtigkeit entsprechend); `temp_current` gehört auch zu Thermostaten, deren schreibgeschützte Sensoren bei vorhandener Spezifikations-Skalierung ebenfalls von „Diagnose“ auf normal wechseln. Entity-IDs und Unique-IDs bleiben gleich. Die Skalierung 1 für `va_temperature` ist am Flur-Sensor gegen die originale Tuya-Integration belegt; bei anderen Geräten gilt sie nur, wenn deren Spezifikation einen Skalierungswert nennt. Die Bedeutung des Bitfeldes `fault` ist `(unbelegt)`.
- **Ergebnis:** 327 Tests grün, `ruff check`, `ruff format --check` und Geheimnis-Scan sauber. Live am 30.11.2026 (HA): `sensor.raumsensor_flur_va_temperature` = `16.1` °C, Klasse Temperatur, `sensor.raumsensor_flur_humidity_value` = `55.0` %, Klasse Luftfeuchtigkeit, beide als normale Sensoren; neuer Sensor `sensor.turspion_akku` = `83` %. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.


---

## [0.4.31] - 2026-11-30

### Deutsch

- **Ursache:** Der Ladestrom des `dé EV Charger` war nur als Sensor sichtbar. Das Thing-Modell meldet `x_charge_current` als `rw`, `x_adjust_current` als `ro` (Liste erlaubter Stufen) und `x_max_current_cfg` als Installationsmaximum. Eine frühere Freigabekette verlangte ausdrücklich einen Schreibtest mit Readback; der Nutzer hat die Regelung des Ladestroms am 30.11.2026 ausdrücklich beauftragt. Zusätzlich war die Türspion-Diagnose falsch gedeutet: die dekodierten Tuya-HLS-Segmente zeigen nur einen weißen Lade-Spinner (1080p, Helligkeit 0,38), kein Kamerabild.
- **Lösung:** Neue Number-Entität „Ladestrom-Limit“ (Unique-ID `<Geräte-ID>_shadow_charge_current_control`, rein additiv) mit der Option `enable_charge_control` (Standard an). `TuyaOpenApi.async_issue_shadow_property()` sendet `POST /v2.0/cloud/thing/{id}/shadow/properties/issue` mit doppelt serialisiertem `properties`. `coordinator.async_set_charge_current()` schreibt ausschließlich `x_charge_current`, nur wenn das Gerät online ist und mindestens zwei Stufen meldet, rundet die Anfrage auf die nächste erlaubte Stufe ab (nie darüber), lehnt Werte unter der niedrigsten Stufe ab, begrenzt auf das Installationsmaximum, sendet nichts bei unverändertem Sollwert, serialisiert Schreibzugriffe und gilt erst nach Shadow-Readback mit neuem Wert und fortgeschrittenem Zeitstempel (8 Versuche à 3 s) als erfolgreich; sonst `charge_current_unconfirmed`. `x_do_charge`, `x_max_current_cfg` und alle anderen Codes werden nie geschrieben. Neue Übersetzungen DE/EN und Fehlertexte.
- **Risiko:** Der Ladestrom einer realen Wallbox lässt sich damit aus HA und Automationen ändern; ein falscher Wert bleibt auf die vom Gerät gemeldeten Stufen und das Installationsmaximum begrenzt. Ein Cloud-`success` beweist keine Gerätewirkung, daher der Readback; der Readback beweist die gemeldete Property, nicht den gemessenen Phasenstrom. Die Wirkung während eines aktiven Ladevorgangs ist `(unbelegt)`, weil der Test im Zustand „angesteckt, nicht ladend“ lief. Eine Automation sollte Schreibraten klein halten (laut offizieller Tuya-Doku ist `issue` auf 4 Anfragen pro Sekunde begrenzt; am Gerät nicht gemessen). Der Türspion ist weiterhin **nicht** behoben; ein MQTT-Wake (`m/w/<id>`), ein 40-s-gehaltenes HLS-Fenster und die uid-Allokation änderten nichts, die echte Auflösung ist unbekannt (Vermutung etwa 640×…).
- **Ergebnis:** 323 Tests grün, `ruff check`, `ruff format --check` und Geheimnis-Scan sauber. Live am 30.11.2026 (HA, `loaded`): Entität `number.de_ev_charger_ladestrom_limit` mit Bereich 6–16 A; 16 → 13 → 10 → 16 A jeweils per Readback in rund 3,2–3,4 s bestätigt und vom Sensor „Ladestrom“ gespiegelt; Anfrage 12 A wurde auf 10 A abgerundet, 3 A wurde abgelehnt, ohne zu schreiben. Endzustand wieder 16 A. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen unverändert.


---

## [0.4.30] - 2026-11-30

### Deutsch

- **Ursache:** Die native Frontend-Prüfung nach 0.4.29 zeigte für die netzgebundene Pan-Tilt-Kamera einen schwarzen 1920x1080-HLS-Mainstream, während dieselbe Kamera über RTSP ein helles 640x360-Bild mit laufendem Zeitstempel lieferte. Die alte Low-Power-Prüfung kombinierte `device.status` und `device.functions`; netzgebundene Kameras melden die Low-Power-Codes aber nur als Fähigkeit. Für die Batteriekamera zeigte das Proxy-Log `candidates=7, best=7, next=0` und erst nach Ablauf des Timeouts dieselbe 1080p-Konfiguration – der Tuya-HLS-Stream enthält dort also keinen wechselnden Substream. Die zuvor behauptete saubere Wiedergabe war damit belegt falsch.
- **Lösung:** `_prefers_hls()` entscheidet ausschließlich anhand gemeldeter Statuswerte; Nicht-HLS-Kameras nutzen direkt RTSP und keinen Proxy. Die Erneuerung übernimmt für diese Kameras eine frische RTSP-Allokation. Zusätzlich wird die Quelle alle 240 s proaktiv erneuert, bevor der etwa 300 s gültige signierte RTSP-URL abläuft; Batteriekameras behalten ihren stabilen HLS-Proxy ohne Renewal-Timer, und der Timer wird beim Entfernen der Entität abgebrochen. `stream_proxy.py` bleibt gegenüber 0.4.29 unverändert; eine zwischenzeitlich getestete Sonderregel für eine Substream-Mehrheit wurde nach der Widerlegung durch das Live-Log vollständig zurückgenommen.
- **Risiko:** Direkte RTSP-URLs sind signiert und laufen ab. Der Renewal-Pfad holt eine neue Allokation und übergibt sie dem Streamworker; ein 7-Minuten-Soak und ein 12-Minuten-Soak über zwei Erneuerungs- und mehrere Ablaufintervalle blieben ohne Rücksetzer oder Stalls. Der letzte `404` kam von der alten Quelle kurz vor dem Neustart; danach ist die proaktive Erneuerung im Log belegt und im anschließenden Debug-Soak folgte kein weiterer `404`. Ein PTZ-Bewegungstest bleibt `(unbelegt)`. Für die Batteriekamera bleibt das Livebild schwarz; das wird ausdrücklich nicht als behoben ausgegeben. Entity-IDs, Unique-IDs, Device-Identifiers und Automationen sind unverändert; die Wallbox bleibt read-only.
- **Ergebnis:** 311 Tests grün, `ruff check`, `ruff format --check`, `git diff --check` und Geheimnis-Scan sauber. Pan-Tilt im nativen Frontend: 640x360, `readyState=4`, laufende Zeit 12,15 → 20,24 s, Bildhelligkeit 118,65/118,67, Zeitstempelregion 125,71/125,36 und 12,07 % geänderte Pixel. Der 7-Minuten-Soak lief von 8,00 bis 421,74 s ohne Rücksetzer oder Stalls (Helligkeit 107,93–113,61), der RTSP-Snapshot war 1280x720 mit Helligkeit 117,18; eine PTZ-Bewegung wurde nicht ausgeführt. Der 12-Minuten-Soak erreichte 35/36 Video-Proben bei 640x360 und `readyState=4`, Zeit 13,78 → 694,52 s (680,74 s Fortschritt bei 681 s Wandzeit), 0 Rücksetzer, 0 Stalls, Helligkeit 121,44–124,11; die proaktive Erneuerung wurde um 12:19:53 geloggt, der letzte `404` stammte von der alten Quelle um 12:15:53. Batteriekamera: 1920x1080, Bildhelligkeit 0,4, Zeitstempelregion 0,0; der Optionsversuch mit direktem RTSP lieferte gar kein Video. Vor der Freigabe erfolgten kein Push, Tag, ZIP oder Release. Das erste Final Gate lehnte einen stabilen Release ab; nach dem Soak gab es **APPROVE (bedingt)** für einen reinen Pan-Tilt-Patch. Nach ausdrücklicher Nutzerfreigabe und erneutem Final Gate wurde dieser Patch als `v0.4.30` veröffentlicht. Bekannte Grenzen: Die Tuya-Cloud-Allokation bietet nur `rtsp`/`hls` und keine HD/SD-Wahl; die 640x360 des Pan-Tilt ist die von Tuya gelieferte RTSP-Variante, der 1280x720-Snapshot stammt aus einer separaten Allokation. HD wäre nur über den bewusst deaktivierten WebRTC-Pfad erreichbar. Der Türspion bleibt bei 1920x1080 und Helligkeit 0,4 schwarz, obwohl dort eine geringere Auflösung erwartet wird; er ist nicht behoben. Eine echte PTZ-Bewegung bleibt `(unbelegt)`.


---

## [0.4.29] - 2026-11-30

### Deutsch

- **Ursache:** Die Original-Tuya-Integration bereinigt verwaiste Registry-Geräte, ergänzt später erscheinende Geräte dynamisch, liefert strukturierte Entitätsmetadaten und trennt Transport- von Gerätefehlern. Unsere Integration zeigte bei CJK-Namen unlesbare Gerätebezeichnungen, kannte zusätzliche Countdown-Kanäle nur als Rohcode, hatte keine Icons für neue Übersetzungskeys und bot keinen lesenden Service. Xtend Tuya enthält zusätzliche Charger-Shadow-Felder, deren Skalierung und Zustandstexte ohne die benutzergebundene Authentifizierung übernommen werden konnten.
- **Lösung:** `readable_label()` und `has_unreadable_text()` erzeugen CJK-freie Geräte-, Produkt- und Modellnamen mit lokalisiertem Kategorie-Fallback. Ein gemeinsamer `DynamicEntityAdder` ergänzt neue Entitäten auf Sensor, Switch, Number, Light, Climate, Cover und Camera, ohne bestehende Unique-IDs zu berühren. `countdown_2` bis `countdown_8` erhalten indizierte Namen; `icons.json` und DE/EN-Texte wurden ergänzt. `command_failed` wurde in `command_rejected` und `send_command_failed` geteilt. `async_cleanup_device_registry()` entfernt nur eigene, nicht mehr gemeldete Geräte und nur nach erfolgreicher, nicht leerer Aktualisierung. Diagnostics enthalten nun aggregierte Entity-Metadaten und die neuen Options-Flags, weiterhin ohne Geheimnisse oder Roh-IDs. Neu sind die Opt-in-Optionen `use_entity_categories` und `normalize_units`, zusätzliche präsenzgesteuerte Charger-Shadow-Sensoren mit ENUM-Zuständen und der rein lesende Service `get_device_status` mit Redaction.
- **Risiko:** Registry-Bereinigung könnte bei einer vorübergehend leeren Cloud-Antwort Geräte löschen – deshalb der Guard gegen leere Daten und fehlgeschlagene Aktualisierung. Kategorisierung und Einheits-Normalisierung verändern die HA-Darstellung bestehender Entitäten – deshalb Standard `false`. Neue Shadow-Sensoren könnten bei unbekanntem Gerätemodell falsch skaliert werden – deshalb präsenzgesteuerte Erzeugung, Unit-Gegencheck und `(unbelegt)` für nicht herstellerseitig bestätigte `x_*`-Skalierung. Der Service darf nie schreiben; ein Test prüft, dass der Command-Client unangetastet bleibt. Die Wallbox bleibt read-only; `x_charge_current`, `x_max_current_cfg` und `x_do_charge` werden nicht als Steuerungen ergänzt.
- **Ergebnis:** 308 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen sind unverändert. Keine Tokens, Access-ID/-Secret-Werte, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Code, Doku oder Logs. Wallbox read-only; kein Schreibbefehl gesendet. Veröffentlichung als `v0.4.29` erst nach bestandenem Final Gate, ohne Force-Push und ohne Tag-Verschieben.


---

## [0.4.28] - 2026-11-29

### Deutsch

- **HLS-Durchsatz behoben:** Ursache war die Übernahmelogik bei einem Allokationswechsel. Der Proxy behielt nur `PLAYLIST_WINDOW - 1` alte Segmente und übernahm höchstens ein einziges frisches Segment pro Refresh; bei gefülltem Vier-Segment-Fenster entsprach das rechnerisch etwa einem Viertel der Echtzeit. Zusätzlich setzte der Stale-Zweig `state.last_new` auch dann auf „jetzt“, wenn die erzwungene neue Allokation gar keine neuen Segmente lieferte; der Stillstand wurde damit als Fortschritt maskiert. Lösung: Alle frischen Segmente einer Allokation werden in das gleitende Fenster übernommen. Die Identität ist der signaturfreie Segmentpfad, damit eine neue Signatur nicht als neues Medium gilt. Bekannte Namen werden über die **vorherige** Allokation hinweg ausgeschlossen; ältere Namen laufen bewusst ab, weil Tuya Namen über längere Sitzungen wiederverwendet und eine zu lange Dedup das Fenster aushungert. `last_new` wird nur gesetzt, wenn ein frisches Segment tatsächlich im gesendeten Fenster landet. Die Erkennung einer erstarrten Playlist geht von 30 s auf 2 s zurück, erzwungene Erneuerungen haben mindestens 2 s Abstand. Risiko: Die kürzere Erkennung erhöht die Allokationsrate; ein Wiederkommen älterer Segmentnamen könnte bei echten Replays doppelte Medien bedeuten. Demgegenüber begrenzen das Vier-Segment-Fenster, die Diskontinuitätsmarkierung und die DTS-Rebasierung die Zeitachse; die beiden langen Proben zeigten keine Zeit-Rücksprünge und keine Worker-Neustarts. Ergebnis: Drei neue Regressionstests, 291 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Zwei 9-Minuten-Vordergrund-Soaks mit aktiver PAN-Wiedergabe erreichten 1,627× und 1,686× Echtzeitfortschritt, 0,23 bzw. 0,0 Stalls/min, `readyState=4` in 92,4 % bzw. 96,6 % der Proben, 0 Zeit-Rücksetzer, 0 HTTP-404/429/5xx und 0 Konsolenfehler. Ein Zwischenstand mit 30-s-Stale und nur einem Segment pro Allokation wurde mit ~0,26× verworfen; ein Zwischenstand mit dreigenerationiger Dedup blieb bei 0,792× und 3,61 Stalls/min und wurde ebenfalls verworfen. Entity-IDs, Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only. Keine Tokens, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Code, Doku oder Logs.


---

## [0.4.27] - 2026-11-29

### Deutsch

- **Xtend-Streampfad geprüft, nicht direkt übernommen:** Xtend Tuya erreicht das kontinuierliche PAN-Bild über nativen HA-WebRTC mit einem **benutzergebundenen** Tuya-Token und einer zugehörigen `uid` im IPC-MQTT-Hub; der HLS-Proxy ist dort nur Fallback. Unsere Integration bleibt bewusst bei der Anmeldung über `accessid`/`secret` aus der Tuya Developer Platform. Ein Benutzer-Passwort-, QR- oder Code-Login zur Laufzeit einzuführen, wäre ein Auth-Wechsel mit neuen Geheimnissen und anderem Gerätekontext; das ist ausgeschlossen. Ursache der beobachteten Antwortlosigkeit ist nach Codevergleich am wahrscheinlichsten genau dieser Token-/Hub-Kontext (`rc=0` bestätigt nur die lokale paho-Übergabe, keine Gerätezustellung). Deshalb wird WebRTC weiterhin nicht als stabiler PAN-Pfad ausgegeben; der HLS-Proxy bleibt der wirksame Hauptpfad.
- **WebRTC-Quickwins aus Xtend übernommen:** Der Offer-Header lässt die beiden leeren Felder `sub_dev_id` und `tid` weg, entsprechend Xtends asynchronem IPC-Pfad; Kandidaten-, Auflösungs- und Disconnect-Nachrichten behalten ihre bisherige Form. Die Gültigkeit der IPC-MQTT-Konfiguration folgt jetzt dem vom Server gelieferten `expire_time` statt einer festen 300-s-Annahme, mit 30-s-Sicherheitsabstand und Grenzen von 60 bis 3600 s; fehlende oder ungültige Werte fallen auf den bewährten Standard zurück. Risiko: Ein Parser, der die leeren Felder erwartet, könnte den Offer ablehnen – dagegen spricht jedoch Xtends eigener asynchroner Pfad, und der WebRTC-Pfad bleibt experimentell und standardmäßig aus. Ergebnis: zwei neue Regressionstests, 288 Tests grün, `stream_proxy.py` unverändert, keine Änderung an Entitäts-/Unique-IDs oder Automationen.
- **Ladestrom des dé EV Chargers untersucht, kein Schreibbefehl gesendet:** Unsere `v0.4.26` zeigt `x_charge_current` und `x_max_current_cfg` nur als Shadow-Sensoren. Der Charger lehnt `/status`, `/functions` und `/specifications` mit `2003`/`2009` ab, daher entsteht keine schreibbare Number-Entity. Xtend definiert `x_charge_current` als Number, aber ohne Bestätigungs-DPS für die Stromstärke; lediglich `x_do_charge` hat mit `x_work_state=300` eine Lesebestätigung. Ein Cloud-`success` beweist nur DPS-Annahme, nicht eine geänderte Stromstärke am Gerät. Ein expliziter `change`-Befehl ist im Code nicht gefunden `(unbelegt)`. Deshalb bleibt die Wallbox read-only. Freigabebedingung für einen späteren Schreibpfad: im selben Test Cloud-Erfolg **und** Readback mit fortgeschrittenem Zeitstempel **und** plausibel gerichtete Änderung des gemessenen Phasenstroms bei aktivem Laden. Der Entwurf dieses Tests (niedrigere Stufe aus `x_adjust_current`, Alarm-/Zustandsprüfung, Rücksetzung) wurde erstellt und **nicht ausgeführt**.
- Qualität: 288 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Drei Vordergrund-Kurzproben (Türspion/PAN/Türspion, je 90 s) liefen mit laufendem Video, ohne Zeit-Rücksetzer, HTTP-404 oder Konsolenfehler. Eine erste kürzere 45-s-PAN-Probe zeigte dreimal HTTP 404 beim initialen Streamaufbau; der anschließende 90-s-Lauf war fehlerfrei. Das entspricht der bekannten go2rtc-Preload-Einschränkung und ist kein `stream_proxy`-Fehler. Die Offer-Änderung ist nicht gegen ein reales Gerät getestet; `enable_webrtc` bleibt standardmäßig aus. Keine Tokens, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Code, Doku oder Logs.


---

## [0.4.26] - 2026-11-29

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


---

## [0.4.25] - 2026-11-29

### Deutsch

- Wartungsrelease ohne Änderung an Entitäten, Streampfad, Verschlüsselung oder Automatisierungen: Die ungenutzten `_LOGGER`-Definitionen in `api.py` und `config_flow.py` wurden samt der dann überflüssigen `import logging`-Zeilen entfernt. Damit sind zwei CodeQL-`note`-Alerts behoben.
- Der dritte Alert (`coordinator.py`: `DataUpdateCoordinator` angeblich ungenutzt) ist ein False Positive: Das Symbol ist die generische Basisklasse der Klasse in derselben Datei. Er ist mit einem Kurzkommentar dokumentiert; das Symbol bleibt unverändert.
- Qualität: `ruff check`, `ruff format --check` und `git diff --check` sauber, 248 Tests grün. Kein Laufzeitverhalten geändert, kein Live-/Hardwarezugriff in diesem Release.


---

## [0.4.24] - 2026-11-29

### Deutsch

- Der 8-Minuten-Soak nach 0.4.23 zeigte wiederkehrende 15-s-Stalls ab etwa 260 s; das Quality Gate lehnte die Dauerfreigabe ab. Ursache im Code: Die Mehrheitsprüfung akzeptierte bereits zwei gleiche Fragmente bei drei bekannten Segmenten (`2 * 2 > 3`). Tuya startet eine Allokation aber mit bis zu zwei 1920×1080-Mainstream-Fragmenten, bevor die 640×360-Substream-Segmente folgen. Damit konnte das falsche Format als Ziel gesetzt und vom Worker dauerhaft gehalten werden. Zusätzlich beendete der 10-s-Fallback nur das Warten, ohne das Zielformat zu setzen; die Formatfilterung blieb dann dauerhaft inaktiv.
- Lösung: Ein Zielformat gilt jetzt entweder, wenn alle bekannten Fragmente dasselbe Format haben (mindestens zwei), oder wenn ein Format mindestens dreimal vorkommt, häufiger als jedes andere ist und zugleich das neueste Fragment ist. Nach Ablauf von 10 s wird immer das neueste lesbare Format gesetzt – auch wenn bereits Segmente im Fenster liegen. Segmente ohne lesbaren PMT-Videoeintrag werden weiterhin nicht bekannt gegeben. Token-Routen, Verschlüsselung, Audioentfernung, Rebase-Logik, Entity-/Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Bei einem Start mit zwei Mainstream- und einem Substream-Fragment wartet der Proxy bis zu 10 s auf weitere Substream-Segmente. Ein echter Anbieterformatwechsel wird erst nach neuer Mehrheit übernommen. Ein Segment mit vorübergehend unlesbarem PMT wird bis zum nächsten Poll übersprungen.
- Qualität: Neue Regressionstests `test_two_main_stream_fragments_do_not_pin_video_format`, `test_format_timeout_resolves_to_latest_readable_segment` und `test_unknown_video_config_segment_is_not_advertised`. 248 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-Kurzproben und drei UX-Runden grün; der 8-Minuten-Soak blieb jedoch mit 19/47 Stall-Intervallen und `readyState=4` in 11/48 hinter 0.4.23 zurück. Das Quality Gate lehnte die Freigabe ab; die anschließende Durchsatzmessung grenzte die Drosselung im HA-Stream-/HLS-Pfad ein. Die Einzelkamera-Nachmessung ergab 101 verschiedene Segmente in 180 s aus dem Proxy gegen 24 veröffentlichte HA-Sequenzen; DTS-Ketten blieben kontinuierlich, es gab keine Worker-Neustarts. Weitere Änderungen erfolgten nicht. Alle Ergebnisse DE/EN in den Release Notes.


---

## [0.4.23] - 2026-11-29

### Deutsch

- Die Live-Prüfung nach 0.4.22 zeigte, dass die Mehrheitsprüfung ab drei bekannten Segmenten für das **erste** Playlist-Fenster zu spät sein kann: Tuya liefert zu Beginn einer Allokation gelegentlich nur ein einzelnes 1920×1080-Mainstream-Fragment. FFmpeg übernimmt dieses als erstes Video-Stream-Objekt; die anschließenden 640×360-Substream-Segmente erscheinen zwar, HA demuxt aber weiterhin das eingefrorene `streams.video[0]`. Der PMT-Fingerprint trennt die Formate zuverlässig (`fd03698c` = Substream, `395eac75` = Mainstream), wurde aber erst nach dem Advertising wirksam.
- Lösung: Solange im ersten Fenster noch keine klare Format-Mehrheit vorliegt, gibt der Proxy eine leere Live-Playlist heraus und markiert das erste echte Segment als Diskontinuität. Sobald zwei Segmente dasselbe Format zeigen oder die bewährte Drei-Segment-Mehrheit greift, wird das Zielformat gesetzt. Segmente mit abweichendem Fingerprint werden danach aus dem Fenster entfernt. Ein 10-Sekunden-Fallback verhindert, dass ein dauerhaft kleines Fenster den Stream blockiert. Token-Routen, Verschlüsselung, Audioentfernung, Rebase-Logik, Entity-/Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Der Stream-start verzögert sich um bis zu 10 Sekunden, wenn Tuya nur ein Formatfragment liefert. In dieser Zeit ist die Playlist leer, aber gültig. Ein echter Formatwechsel des Anbieters wird erst nach erneuter Mehrheitsbildung übernommen.
- Qualität: Neue Regressionstests `test_first_playlist_waits_for_clear_video_format` und `test_known_wrong_format_segment_leaves_the_window`. 245 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-Kurzproben von PAN und Türspion grün; der 8-Minuten-Soak zeigte jedoch 15-s-Stalls ab ~260 s und `readyState=4` nur in 10/32 Proben. Das Quality Gate mit `claude-sonnet-5-5` lehnte die Dauerfreigabe ab; Details stehen in den Release Notes.


---

## [0.4.22] - 2026-11-29

### Deutsch

- Die Forensik nach 0.4.21 zeigte eine zweite Video-Stream-Ebene: Jede neue Tuya-Allokation startet mit einem 1920×1080/29,97-fps-Mainstream-Fragment, danach folgen 640×360/15-fps-Substream-Segmente. Der Proxy mischte beide Formate in einem Fenster. FFmpeg legte dafür ein zweites Video-Stream-Objekt an; HA merkt sich beim Worker-Start aber `streams.video[0]` und demuxte danach nur noch dieses. Ergebnis war eine eingefrorene HA-Playlist bei drei Segmenten und ein PAN-Player ohne Bild.
- Lösung: Der Proxy liest den PMT-Videoeintrag jedes frisch sichtbaren Segments einmalig und cachet ihn pro signierter URL. Sobald eine klare Mehrheit im Vier-Segment-Fenster vorliegt, werden Segmente mit abweichendem Videoformat aus der lokalen Playlist ausgeschlossen. Damit enthält schon das erste ausgelieferte Fenster ausschließlich das Format, das HA anschließend demuxt. Token-Routen, Verschlüsselung, Audioentfernung, Rebase-Logik, Entity-/Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Zeitweise sind weniger als vier Segmente sichtbar; die Playlist bleibt dadurch kürzer, aber konsistent. Ein formatwechselnder Anbieter würde bis zur erneuten Mehrheitsbildung keine Segmente des neuen Formats anbieten. Der zusätzliche Lesevorgang pro neuem Segment ist einmalig und gecacht.
- Qualität: Neue Regressionstests für PMT-Fingerprints und für ein bereits im ersten Fenster ausgeblendetes Mainstream-Fragment. 243 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-, Demux-, Stream- und Soak-Ergebnis werden nach Installation in den Release Notes dokumentiert.


---

## [0.4.21] - 2026-11-28

### Deutsch

- Die Live-Prüfung von 0.4.20 bestätigte die gemischten DTS-Basen, zeigte aber die nächste Ebene: Der Offset blieb pro Allokation gecacht. Das erste Segment einer Generation startete korrekt bei `target` (`9755427`), ein späteres Segment derselben Generation mit rohem DTS `0` jedoch beim Offset selbst (`9617907`) – ein Rücksprung von 1,07 s. Der PAN-Player erreichte weiterhin nur `readyState=2` und danach `hls:false`.
- Lösung: Der Rebase-Offset wird nicht mehr pro Generation gecacht, sondern **pro Segment** aus dessen eigenem rohen DTS und einem monotonen Ziel berechnet. Das Ziel ist das Maximum aus Playlist-Referenz, im Fenster gemessenen DTS und globalem Zähler plus ein Frame. Der generationsweise Offset-Cache und das Überspringen älterer Generationen entfallen; zwischengespeicherte Segment-Bodies bleiben deterministisch.
- Risiko: Durch die erneute Zielberechnung je Segment können kleine Vorwärtslücken entstehen; die sind für HA harmlos, Rücksprünge werden ausgeschlossen. Die zusätzliche Berechnung pro Segment ist vernachlässigbar. Token-Routen, Verschlüsselung, Audioentfernung, Entity-/Unique-IDs und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Neuer Regressionstest `test_rebase_uses_per_segment_delta_for_mixed_raw_bases` für rohe DTS-Basen `137520` und `0` in derselben Generation. 240 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-, Stream- und Soak-Ergebnis werden nach Installation in den Release Notes dokumentiert.


---

## [0.4.20] - 2026-11-28

### Deutsch

- Die Live-Forensek nach 0.4.19 zeigte den eigentlichen Auslöser der DTS-Rücksprünge: Der Offset einer neuen Allokation wurde aus dem **ersten angeforderten Segment** berechnet. Tuya liefert dieses Segment oft als unvollständiges Fragment mit PCR, aber noch ohne Video-PES (`first=137520`), während die vollständigen Videosegmente derselben Allokation roh bei DTS `0` beginnen. Der gecachte Offset verschob das fertige Segment deshalb um genau `137520` Ticks zu tief; HA zählte pro 90 s zwei Rücksprünge und der PAN-Player blieb ohne stabiles Bild.
- Lösung: `pes_timestamps()` trennt echte PES-DTS-Werte vom PCR-Fallback. Der Rebase-Offset wird ausschließlich aus dem ersten Video-DTS berechnet; PCR-only-Fragmente werden bis zu sechsmal im Abstand von 0,4 s erneut geholt und nie gecacht. Die Prüfung des gepatchten Segments bleibt bei `timestamps()`, damit die ausgelieferte Timeline weiterhin monotonic ist. Token-Routen, Verschlüsselung, Audioentfernung, Entity-/Unique-IDs und Automationen bleiben unverändert; die Wallbox bleibt read-only.
- Risiko: Ein unvollständiges Segment verzögert die Antwort um maximal 2,4 s; enthält es nach allen Versuchen weiterhin kein Video-PES, bleibt es ungepatcht und wird nicht gecacht. Das ist besser als ein dauerhaft falscher Offset für die gesamte Allokation.
- Qualität: Neue Regressionstests `test_pes_timestamps_ignores_pcr_only_fragments` und `test_rebase_retries_pcr_only_segment_before_setting_offset`. 239 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. UI-, Stream- und Soak-Ergebnis werden nach Installation in den Release Notes dokumentiert.


---

## [0.4.19] - 2026-11-28

### Deutsch

- Der 0.4.18-Clamp gegen `state.next_dts` griff live nie: Der Zähler blieb hinter den DTS zurück, die bereits aus anderen Positionen des vier Segmente breiten Fensters ausgeliefert worden waren. Der neue DEBUG-Nachweis zeigte `reference` stets unterhalb der tatsächlich geservten DTS; die Demux-Messung fand weiterhin drei Rücksprünge von ~1,45 s pro 90 s.
- Lösung: Der Offset einer neuen Allokation wird jetzt gegen das **Maximum aller im Fenster gemessenen DTS** plus ein Frame abgesichert (`first_dts`, `last_dts` und `next_dts`, 33-Bit-vergleichbar). Die Playlist-Referenz wird nur übernommen, wenn sie höher liegt. Der DEBUG-Eintrag enthält nun zusätzlich `next_dts` und `highest` – weiterhin reine Zahlen ohne URLs oder Tokens.
- Qualität: Neuer Regressionstest `test_rebase_uses_sibling_window_dts_not_only_counter`. 237 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber.
- Live-Ergebnis: ❌ Der Demux zählte weiterhin zwei Rücksprünge pro 90 s (`~(28.83|59.84)s`, Differenz `1_463_280` Ticks). Der PAN-Player erreichte nur `readyState=2` bei `currentTime≈6 s`, danach `hls:false` und WebRTC ohne Video. Die Forensik wies den Offset-Fehler um genau `137520` Ticks nach; daraus entstand 0.4.20.


---

## [0.4.18] - 2026-11-28

### Deutsch

- Die Messung der live ausgelieferten Segmente zeigte, dass 0.4.17 die DTS-Rücksprünge nicht beseitigt: An jeder Allokationsgrenze startete das erste Segment der neuen Generation 1,5–7,5 s zu tief, alle folgenden liefen dann von diesem zu tiefen Wert weiter. Ursache: Der Offset wird pro Generation nur einmal aus der Playlist-Referenz des ersten Segments berechnet. Diese Referenz kann hinter dem global bereits an HA ausgelieferten Maximal-DTS zurückbleiben, weil HA Segmente überspringt und deren `last_dts` daher nie gemessen wird.
- Lösung: Bevor ein neuer generationsweiser Offset berechnet wird, wird die Referenz gegen `state.next_dts` (höchster tatsächlich ausgelieferter DTS plus ein Frame) abgesichert. Liegt die Playlist-Referenz dahinter, gewinnt das globale Maximum; liegt die Roh-DTS des Segments bereits darüber, bleibt der Offset null. Ein neuer DEBUG-Eintrag dokumentiert Generation, Position, Referenz, Roh-DTS, Ziel und Offset – ausschließlich Zahlen, ohne URLs oder Tokens.
- Qualität: Neuer Regressionstest `test_rebase_never_drops_below_served_maximum` für eine hinter dem Maximum liegende Referenz. 236 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber.
- Live-Ergebnis: ❌ Der Clamp gegen `state.next_dts` griff nicht; die Demux-Messung fand drei Rücksprünge von etwa 1,45 s pro 90 s. Der PAN-Player blieb ohne stabiles HLS-Bild.


---

## [0.4.17] - 2026-11-28

### Deutsch

- Die Live-Prüfung von 0.4.16 zeigte, dass der Ansatz nicht greift: Die Proxy-Playlist lief zwar sauber (`MEDIA-SEQUENCE` 7 → 36), aber die DTS-Messung über 90 s fand weiterhin drei Rücksprünge an den Diskontinuitätsgrenzen (dseq 4→5, 5→6, 6→7), und der PAN-Player wechselte nach ~40 s von HLS zu WebRTC ohne Video. Ursache: Der 0.4.16-Referenzwert wurde beim Erzeugen der Playlist aus Segmenten gelesen, die der Client noch nie abgerufen hatte. Ihr `last_dts` war `None`, sodass die Referenz von einem älteren, bereits abgerufenen Segment stammte und hinter der sichtbaren Playlist zurückblieb.
- Lösung: Jedes Segment trägt jetzt eine Referenz aus der **Playlist-Reihenfolge**: gemessener letzter DTS des vorherigen Segments plus ein Frame, andernfalls die aus `#EXTINF` vorhergesagte DTS-Position. Beim Rebase wird zusätzlich der gemessene DTS des direkt vorangehenden Segments bevorzugt. Damit ist die Referenz unabhängig davon, ob der Client Segmente überspringt, cacht oder nie abruft; produzierte Lücken sind harmlos, Rücksprünge ausgeschlossen. Token-Routen, Verschlüsselung, Audioentfernung und Entity-/Device-Identitäten bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Zwei Regressionstests decken den übersprungenen Segmentblock und ein nie abgerufenes Segment ab. 235 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber.
- Live-Ergebnis: ❌ Die Playlist lief sauber (`MEDIA-SEQUENCE` 7 → 36), aber die 90-s-DTS-Messung fand drei Rücksprünge an allen Diskontinuitäten (1,5–7,5 s); der PAN-Player wechselte nach ~40 s zu WebRTC ohne Video.


---

## [0.4.16] - 2026-11-28

### Deutsch

- 0.4.15 hielt den HLS-Token und den Worker über einen Reload hinweg am Leben, der PAN-Player verschwand aber weiterhin nach etwa 40 Sekunden. Die Live-Diagnose zeigte eine eingefrorene HA-Playlist (`MEDIA-SEQUENCE:0`, drei Segmente, keine neuen Parts), während die lokale Tuya-Playlist normal weiterlief. Im HA-Worker traten `Packet corrupt` und DTS-Rücksprünge von 3–5 s auf. Ursache: Der Proxy rebasierte neue Segmente gegen einen globalen `next_dts`-Zähler, der nur beim tatsächlichen Abruf eines Segments aktualisiert wurde. Wenn der Client Segmente übersprang oder ein Refresh sie aus dem Fenster entfernte, hinkte die Referenz hinter der sichtbaren Playlist her und das nächste Allokationssegment erhielt einen zu niedrigen DTS. HA verwirft Pakete mit nicht monotonem DTS, erzeugt kein neues fMP4-Segment, die Playlist friert ein, der 30-s-Idle-Timer setzt `access_token = None` und der Browser verliert den Player.
- Lösung: Jedes ausgelieferte Segment merkt sich die DTS des letzten Segments aus der zum Zeitpunkt der Playlist-Erzeugung sichtbaren Fensters. Der Rebase-Offset einer neuen Allokation wird gegen diese Referenz berechnet, nicht gegen den Abrufzähler. Damit bleibt die DTS-Folge in Playlist-Reihenfolge monoton, auch wenn Segmente übersprungen oder gecacht werden. Die ferngesteuerte Audioentfernung, Token-Routen, Verschlüsselung und Entity-/Device-Identitäten bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Ein neuer Regressionstest simuliert einen übersprungenen Segmentblocks und prüft, dass die nächste Generation nicht unter den letzten DTS der Playlist rebast. 234 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.


---

## [0.4.15] - 2026-11-28

### Deutsch

- Nach 0.4.14 erhielt das Frontend nach einem Integrations-Reload zwar sofort eine HLS-URL, der lokale Proxy lieferte die dazugehörige Playlist aber mit `404 not found`. Ursache: Beim Unload entfernte `unregister_coordinator()` alle Token-Routen, obwohl ein bereits laufender HLS-Worker seine alte lokale Playlist-URL weiter abfragte. Zusätzlich rief HA beim Inaktivwerden des Players `Stream.stop()` ohne Timeout auf; ein an der Upstream-Playlist blockierter Worker hielt das HA-Stream-Lock, sodass die nächste `camera/stream`-Anfrage bis zum Reload hängte.
- Lösung: Der Proxy vergibt je Gerät einen stabilen opaken Token und registriert ihn nach dem Reload mit dem frischen Coordinator erneut; `restore()` stellt eine noch von einem Worker genutzte Route wieder her. Die Integration aktiviert für ihre Kameras HA's eigenen `preload_stream`-Pref, damit HA den HLS-Provider beim Inaktivwerden nicht über den blockierenden `Stream.stop()`-Pfad abbaut. Maskierte DEBUG-Meldungen zeigen nur einen Token-Hash und die Abbruchstufe der Playlist-Ermittlung – keine URL, kein Token, kein Key.
- Risiken: `preload_stream` kann Streams bei HA-Start und nach Reloads früher starten und länger halten (etwas mehr CPU und Netzwerk). Der Pref wird beim Hinzufügen der Entität gesetzt und überschreibt eine manuelle Abschaltung bei jedem Neuladen. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: Drei neue Regressionstests sichern Preload, Routen-Wiederherstellung und stabile Tokens über einen Reload hinweg; zusätzlich prüft der bestehende Redaction-Test, dass der Token nicht geloggt wird. 233 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.


---

## [0.4.14] - 2026-11-28

### Deutsch

- Die Live-Diagnose aus 0.4.13 zeigte `sync=47, packet_aligned=False`: Tuya ergänzt den AES-CBC-Ciphertext um 4, 8 oder 12 Byte PKCS7-Padding, damit die Länge ein Vielfaches von 16 ist. Ein TS-Paket ist aber 188 Byte, sodass die empfangenen 155856-/162064-Byte-Segmente nicht durch 188 teilbar waren und `strip_audio()` sie vollständig ablehnte. HA's FFmpeg verwirft das Padding beim Entschlüsseln; der Proxy tat es nicht und meldete `no audio found`.
- Lösung: Der Proxy entfernt das PKCS7-Padding nach dem Entschlüsseln, wendet die PMT-/Audio-Bereinigung auf die TS-Pakete an und hängt die unveränderten Padding-Bytes vor dem Wiederverschlüsseln wieder an. Länge, Paketanzahl und AES-Kette bleiben erhalten. Drei bestehende Regressionstests wurden um das Padding erweitert; 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.


---

## [0.4.13] - 2026-11-28

### Deutsch

- Die Live-Diagnose aus 0.4.12 zeigte `HLS audio cleanup: no audio found`, obwohl frische PAN-Segmente nachweislich Audio enthalten. Der Proxy entschlüsselte mit dem Key/IV der Allokationsmetadaten, während der Client die Key-Zeile der gerade ausgelieferten Playlist verwendet. Weicht die allokierte Signatur ab, entschlüsselt der Proxy Müll und `strip_audio()` erkennt keine TS-Struktur.
- Lösung: Die lokale Key-Zeile des Segments hat jetzt Vorrang; Allokationsmetadaten dienen nur noch als Fallback. Zusätzlich protokolliert der Proxy bei DEBUG die entschlüsselte Sync-Byte- und Paketausrichtung. Keine Änderung an Entity-IDs, Unique-IDs, Automationen, Device-Identifiers oder Schreibpfaden; die Wallbox bleibt read-only. 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI-Prüfung nach Installation wird in den Release Notes dokumentiert.


---

## [0.4.12] - 2026-11-28

### Deutsch

- Die partielle AES-Behandlung aus 0.4.11 ist lokal nachgewiesen, greift im Live-PAN-Stream aber weiterhin nicht. Zur Eingrenzung ergänzt der Proxy maskierte `DEBUG`-Meldungen: empfangene Segmentlänge, TS-Synchronisation, Metadatenverfügbarkeit, jeder Abbruchpunkt der Audioentfernung und das Überspringen des Timestamp-Rebase. Es gibt keine Verhaltensänderung und keine neuen Geheimnis- oder Log-Risiken; die Meldungen erscheinen nur bei aktiviertem Debug-Log-Level.
- 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.


---

## [0.4.11] - 2026-11-28

### Deutsch

- 0.4.10 entfernte Audio zwar beim Ausliefern jedes verschlüsselten Segments, blieb im PAN-Livestream aber weiterhin wirkungslos. Ursache: Ein MPEG-TS-Paket ist 188 Byte und damit nur bei einer durch vier teilbaren Paketanzahl AES-Block-aligned. Die bisherige `decrypt()`-Prüfung lehnte alle anderen Längen ab, sodass genau die betroffenen Segmente unberührt blieben. Zusätzlich konnte ein führendes `0x47` im Ciphertext ein verschlüsseltes Segment als unverschlüsselt maskieren.
- Lösung: Der Proxy erkennt Verschlüsselung jetzt über die vollständige 188-Byte-Paketsynchronisation. `decrypt_segment()`/`encrypt_segment()` verarbeiten alle vollständigen AES-Blöcke und lassen einen unvollständigen 4-, 8- oder 12-Byte-Rest bytegleich stehen; `strip_audio()` überspringt Pakete ohne Syncbyte und behält diesen Rest unverändert. Paketanzahl, Länge und AES-Kette bleiben erhalten; der PMT-Rewrite funktioniert jetzt auch bei 829- oder 862-Paket-Segmenten. Sieben neue Regressionstests sichern partielle Blöcke, Sync-Erkennung und den Cipher-Tail. 230 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.


---

## [0.4.10] - 2026-11-28

### Deutsch

- 0.4.9 bereinigte die PMT dank PAT-Zuordnung, blieb im laufenden PAN-Stream aber weiterhin wirkungslos: Ein frischer Proxy-Auszug (19:15 Uhr) enthielt noch immer Audiopakete und eine PMT mit Audioeintrag. Die Ursache war die Kopplung der Audioentfernung an den Timestamp-Rebase: Segmente aus älteren Allokationen werden vom Rebase bewusst übersprungen und behielten dadurch ihre Audiospur. HA meldete weiterhin `ADTS AAC detected`, `Packet corrupt` und `Error muxing stream (Invalid argument)`; der More-info-Dialog blieb ohne Player.
- Lösung: Der Proxy entfernt Audio jetzt beim Ausliefern **jedes** verschlüsselten Segments, unabhängig vom Rebase. Er entschlüsselt mit dem zugehörigen Schlüssel, wendet die PAT-gestützte PMT-Bereinigung an und verschlüsselt mit demselben Schlüssel neu; fällt die Allokationsmetadaten aus, nutzt er die lokale Key-Zeile der Playlist. Paketanzahl, AES-CBC-Ausrichtung und Rebasing bleiben unverändert. Zwei neue Regressionstests sichern das Überspringen des Rebase und das Fehlen von Segmentmetadaten. 223 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.


---

## [0.4.9] - 2026-11-28

### Deutsch

- 0.4.8 entfernte Audio bereits aus dem PAN-HLS-Stream, blieb aber wirkungslos: Ein echter, entschlüsselter Tuya-Segmentauszug zeigt strukturell gültige PAT/PMT-Sektionen mit ungültiger CRC. Der Proxy vertraute der CRC und änderte nichts; HA meldete daraufhin `sample rate not set` und `Error muxing stream (Invalid argument)`. Der More-info-Dialog blieb ohne Player.
- Lösung: Der Proxy ermittelt die PMT-PID aus der PAT-Programmtabelle, toleriert dabei die defekte Tuya-CRC und schreibt die PMT ohne Audioeintrag mit frischer CRC neu. Audio-Pakete werden weiterhin durch Null-Pakete ersetzt; Paketanzahl, AES-CBC-Ausrichtung und Timestamp-Rebasing bleiben unverändert. Am realen Auszug (843 TS-Pakete) ändern sich 24 Pakete, die neue PMT hat eine gültige CRC und keinen Audioeintrag mehr. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Qualität: Vier neue Regressionstests sichern PAT-gestützte PMT-Erkennung, defekte CRC, Null-Pakete, CRC-Neuberechnung und video-only-Segmente. 221 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.


---

## [0.4.8] - 2026-11-28

### Deutsch

- Nach dem Proxy-Wechsel in 0.4.7 lieferte die PAN-Kamera im UI noch kein Bild. Die maskierten HA-Logs zeigen `Error parsing ADTS frame header!` aus `libav.aac_adtstoasc` und `Error muxing stream (Invalid data found when processing input)`; der Streamworker startete daraufhin im Zehn-Sekunden-Takt neu. Tuya sendet im HLS-Stream dieser Kamera fehlerhafte ADTS-AAC-Audioframes. HA erkennt das ADTS-Muster am ersten Paket, aktiviert den `aac_adtstoasc`-Filter und bricht beim Muxen ab.
- Lösung: Der lokale HLS-Proxy entfernt Audiospuren aus der PMT und ersetzt Audio-Pakete durch Null-Pakete. Die Anzahl der 188-Byte-Pakete bleibt unverändert, damit AES-CBC-Ausrichtung und Timestamp-Rebasing erhalten bleiben; unverschlüsselte Segmente werden ebenso bereinigt. Video-only-Streams bleiben bytegleich. Die UI- und Dauerstream-Prüfung nach Installation wird in den Release Notes dokumentiert.
- Qualität: Drei neue Regressionstests sichern PMT-Rewrite, CRC-Prüfung, Null-Pakete und die Unversehrtheit video-only-Segmente. 220 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.


---

## [0.4.7] - 2026-11-28

### Deutsch

- PAN-Stabilität: Ein 8-Minuten-UI-Soak am 28.11.2026 zeigte, dass der WebRTC-Player der netzversorgten Kamera nach etwa fünf Minuten verschwand, obwohl Home Assistant weiter `streaming` meldete. Die bei Streamstart frisch allokierte signierte RTSP-URL läuft nach rund fünf Minuten ab; go2rtc behält seine eigene Kopie dieser URL, die `Stream.update_source()` nicht ersetzen kann. Die Logs zeigen dazu einen 404 auf der laufenden Quelle und `i/o timeout`-Meldungen auf den signierten URLs (ausschließlich maskiert dokumentiert).
- Lösung: Alle Kameras nutzen für das Video jetzt den bewährten lokalen HLS-Re-Proxy. Er hält eine stabile lokale `index.m3u8` und erneuert die Allokation im Hintergrund; damit sehen HA und go2rtc keine ablaufende signierte URL mehr. Stillbilder nutzen weiterhin die direkt allokierte Quelle, und ohne Proxy-Route bleibt die direkte Fallback-Kette erhalten. Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade sind unverändert; die Wallbox bleibt read-only.
- Qualität: Die Kamera-Regressionstests prüfen jetzt den stabilen Proxy für beide Kameras, den direkten RTSP-Fallback ohne Proxy und das Renewal über dieselbe lokale URL. 217 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Die UI- und Dauerstream-Prüfung nach der Installation wird in den Release Notes dokumentiert.


---

## [0.4.6] - 2026-11-28

### Deutsch

- Livebild des Türspions: Tuya liefert für Segmente und Keys unter anderem `Content-Type: video/mp2t; charset=binary`. aiohttp lehnt Parameter im `content_type`-Argument von `web.Response` ab (`ValueError: charset must not be in content_type argument`); der Proxy gab dadurch statt der Videodaten einen Fehler zurück und der More-info-Dialog blieb in der Ladeanimation. Alle Upstream-MIME-Typen werden jetzt auf den nackten Medientyp normalisiert, mit den sicheren Defaults `video/mp2t` und `application/octet-stream`.
- Startpfad: Ein bereits fehlgeschlagener HA-Streamworker wird vor der frischen Quelle gestoppt, damit kein alter Worker mit abgelaufener URL parallel retryt. Das Stoppen wird auf zwei Sekunden begrenzt: Ein blockierter Worker darf HA's Start/Stop-Lock nicht halten und die Frontend-Anfrage `camera/stream` nicht hängen lassen. Damit bekommt der Player auch nach einem längeren Lauf wieder eine Stream-URL.
- Qualität: Drei neue Regressionstests sichern `video/mp2t; charset=binary`, `application/octet-stream; charset=binary` und einen absichtlich hängenden Worker-Stop; 216 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only. Alle CI-Läufe für `184d16e` und `v0.4.6` sind grün (Release ZIP, Validate, Tests, CodeQL).
- UI-Evidenz nach Installation: In einem frischen Browser-Tab mit aktivem HA-WebSocket rendert `more-info-camera` einen `<ha-camera-stream>`; der Türspion erreicht `readyState=4`, 1920×1080, `paused=false`, `error=null`, und `currentTime` steigt über sechs Sekunden von 31,17 auf 37,19 s – sichtbares Video statt Ladeanimation, ohne Netzwerk- oder Konsolenfehler. Frühere Proben hatten denselben Tab per `Page.navigate` in den Back-Forward Cache geschickt (`Page entered Back-Forward Cache`, fehlgeschlagener dynamischer Modul-Import), wodurch die Kamera-Komponente leer blieb; dieser Testfehler ist behoben. Die PAN-Kamera liefert über `ha-web-rtc-player` ebenfalls Video (`readyState=4`, 640×360, laufende Zeit); wiederholte `i/o timeout`-Meldungen auf kurzlebigen signierten Tuya-RTSP-URLs des direkten Pfads bleiben Gegenstand der laufenden Stabilitätsprüfung. Keine Signatur, URL, Token oder Geräte-ID in dieser Dokumentation.


---

## [0.4.5] - 2026-11-28

### Deutsch

- Sicherheit: Der destruktive Schalter `sd_format` („Speicherkarte formatieren (löscht alle Daten)“) ist bei neuen Installationen standardmäßig deaktiviert (`entity_registry_enabled_default=False`). Bestehende Installationen behalten ihren Registry-Zustand; der Schalter bleibt manuell aktivierbar. Assist und Automationen können ihn frisch eingerichtete Systeme nicht versehentlich auslösen.
- Eindeutigkeit: `basic_device_volume` und `volume` teilten den Anzeigenamen „Lautstärke“; ersterer heißt jetzt „Lautstärke (Grundeinstellung)“. Die Unique-IDs bleiben an den DPS-Code gebunden und sind unverändert.
- Doku: Der lokale HLS-Re-Proxy wird in README und Architektur jetzt korrekt als Hauptpfad für batteriebetriebene Kameras beschrieben (seit 0.4.1), statt als letzter Fallback. Der deutsche Text benutzt durchgängig „Geräte-API“.
- Qualität: Zwei weitere Regressionstests sichern das deaktivierte SD-Format-Default und die Read-only-Garantie der Wallbox; der Eindeutigkeitstest prüft jetzt die tatsächlichen Entity-Descriptions statt nur der Übersetzungsschlüssel. 213 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Stream-Code, Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade unverändert; die Wallbox bleibt read-only.
- Evidenz: Die korrigierte Hash-Evidenz bezieht sich auf 0.4.4: Das veröffentlichte Release-Asset `tuya_project_cloud.zip` hat SHA-256 `1e3f64ed…b317092c`, das lokal gebaute ZIP mit `af250cd5…` ist dateiweise bytegleich und unterscheidet sich nur in den ZIP-Zeitstempeln. Der Wert `af250cd5…` wird nicht mehr als Release-Hash zitiert; der 0.4.5-Asset-Hash wird nach dem Release separat belegt.


---

## [0.4.4] - 2026-11-28

### Deutsch

- UX-Audit aller sichtbaren Entitäten und Texte: DPS-Aliase mit mehreren Codes pro Namen erhalten jetzt eigene Anzeigenamen (`Luftfeuchtigkeit (Rohwert 2)`, `Temperatur (Rohwert 2/3)`, `CO₂ (Rohwert 2)`, `PM2,5 (Rohwert 2)`, `Spannung (Rohwert 2)`, `Strom (Rohwert 2)`, `Energie (Rohwert 2)`). Damit zeigt kein Gerät zwei Entitäten mit identischem Namen mehr. Unbekannte DPS-Codes erscheinen nur noch klar als Code gekennzeichnet (`Tuya-Wert (Code: …)`) statt als nackter Rohwert.
- Beschreibende Namen statt Fachchinesisch: `humanoid_filter` heißt jetzt „Nur-Personen-Filter“ (ein Filter für erkannte Personen, kein Schalter für die Erkennung), `sd_format` warnt ausdrücklich vor dem Löschen aller Daten, `enable`/`record`/`pir_switch`/`doorbell_active` sind als Aktionen benannt. „Energie (Zählerstand)“ unterscheidet sich jetzt vom Schatten-Sensor „Gesamtenergie“; „Gerätestatus (Rohwert)“, „Heartbeat (Verbindungsüberwachung)“, „Energiesparmodus (Stufe)“ und „Livestreams bereitstellen (HLS)“ sind für Normalnutzer sofort verständlich. Diagnostics ersetzt `sha256-prefix (12 chars)` durch `pseudonymized device ID`.
- DE und EN bleiben vollständig key- und platzhaltergleich, inklusive der neuen Regressionstests für eindeutige Namen, gekennzeichnete Codes und die Sicherheitshinweise. Entity-IDs, Unique-IDs, Automationen, Entity-Kategorien, Schreibpfade und Stream-Code sind unverändert; die Wallbox bleibt read-only.
- Qualität: 211 Tests grün (vier neue UX-Regressionstests), `ruff check`, `ruff format --check` und `git diff --check` sauber. Nach dem Upgrade in Home Assistant: beide Kameras 140 s durchgehend `streaming`, Stillbilder beider Kameras erfolgreich, 0 Stream-Fehler beim Türspion. Die PAN-Kamera zeigte einen einzelnen initialen RTSP-404, den die bestehende Resilienz sofort durch `Stream.update_source()` mit frischer Allokation behob (`Started stream`, `Updating stream source`, danach 46 s ohne weitere Fehler). Keine DEBUG-Overrides aktiv.


---

## [0.4.3] - 2026-11-28

### Deutsch

- Der lokale HLS-Re-Proxy des Türspions rebasiert die Zeitstempel bei jeder frischen Tuya-Allokation. Ein kontrollierter FFmpeg-7-Test zeigte, dass weder `EXT-X-DISCONTINUITY` noch `EXT-X-PROGRAM-DATE-TIME` den DTS-Reset von etwa 30 s korrigieren; Home Assists Stream-Validator meldete daraufhin `Timestamp discontinuity detected`. Der Proxy entschlüsselt jedes AES-128-Segment im Speicher mit dem ohnehin vorhandenen Key/IV, verschiebt PCR, PTS und DTS auf die laufende Zeitleiste und verschlüsselt das Segment mit demselben Key wieder. Key, IV und signierte URLs bleiben nur im Speicher und erscheinen nicht in Logs, State oder Diagnostics.
- Ein 91,7-s-PyAV-Soak mit der HA-exakten DTS-Validierung gegen die live Tuya-Quelle ergab 2734 Frames/Pakete, 3 Allokationen, 0 Sprünge, 0 Fehler und eine leere Stderr. Der Laborsoak belegt den Dauerstream des Türspions über Allokationswechsel hinweg. Die HA-Live-Verifikation nach Installation dieser Version ist erfolgreich: 140 s durchgehend `streaming`, 0 `Timestamp discontinuity detected`, 0 `Failed to reload playlist`, 0 `Packet corrupt` und 0 `Stream ended; no additional packets`; Entity-IDs, Unique-IDs und Automationen bleiben unverändert. Der direkte RTSP-Pfad der Pan/Tilt-Kamera, die Low-Power-Erkennung, die Fallback-Kette und der Stillbildpfad über `ffmpeg` bleiben unverändert.
- Qualität: 207 Tests grün (neu: TS-Zeitstempel inklusive PTS/DTS-Präfix und PCR-Reserved-Bits, 33-Bit-Wraparound auch in der Generationslogik, AES-Roundtrip, begrenzte Caches, Fehlerpfade und Allokationswechsel), `ruff check`, `ruff format --check` und `git diff --check` sauber. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unberührt; die Wallbox bleibt read-only. Es wurde keine neue Python-Abhängigkeit hinzugefügt; `cryptography` ist bereits Teil von Home Assistant.


---

## [0.4.2] - 2026-11-28

### Deutsch

- Der lokale HLS-Re-Proxy des Türspions liefert jetzt ein konventionelles Live-HLS-Fenster: höchstens vier Segmente, eine mit jedem aus dem Fenster fallenden Segment steigende `EXT-X-MEDIA-SEQUENCE` und stabile lokale Segment- und Key-URIs pro logischem Segment. Bisher wuchs Tuya's Segmentliste bei konstanter Sequenz 0; HA meldete daraufhin `Failed to reload playlist 0`, wiederholte `Packet corrupt`-Warnungen und `Stream ended; no additional packets`. Bei einer frischen Allokation bleiben bereits ausgelieferte Segmente im Fenster, der erste neue Abschnitt erhält genau ein `EXT-X-DISCONTINUITY`, und die Playlist deklariert Version 6 mit passender `EXT-X-DISCONTINUITY-SEQUENCE`.
- Eine erreichbare, aber erstarrte Playlist wird nach 30 s erneuert; die Allokationscache-Zeit sinkt ebenfalls von 120 s auf 30 s, weil die Tuya-Sitzung in Live-Proben nach etwa 40 s keine neuen Segmente mehr lieferte. Die lokale URL bleibt dabei stabil, sodass go2rtc keine neue Registry braucht.
- Ein 92-s-PyAV-Soak mit dem echten Proxycode gegen die live Tuya-Quelle ergab 2842 Frames ohne Fehler oder Libav-Warnungen. Der direkte Pfad für netzversorgte Kameras (RTSP), die Low-Power-Erkennung, die Fallback-Kette und der Stillbildpfad über `ffmpeg` bleiben unverändert. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unberührt; die Wallbox bleibt read-only.
- Gehärtet: Unbekannte Proxy-Tokens erzeugen keinen Zustand mehr, verspätete Anfragen mit älterer Allokation geben die letzte gültige Playlist zurück, eine leere erste Playlist einer neuen Sitzung behält die ausstehende Diskontinuität, und die Diskontinuitätszählung läuft pro Kamera. Ein unveränderter AES-Key behält seine lokale URI.
- Qualität: 191 Tests grün, `ruff check`, `ruff format --check` und `git diff --check` sauber. Keine Geheimnis-, Token-, URL- oder Rohgeräte-ID-Werte in Doku, Tests oder Logs.


---

## [0.4.1] - 2026-11-28

### Deutsch

- Der Türspion (batteriebetrieben, `wireless_lowpower=true`) bekommt sein Video wieder über den lokalen HLS-Re-Proxy aus 0.3.0. Die direkte HLS-Allokation aus 0.4.0 dekodiert zwar in einer rein lesenden PyAV-Probe (911 Frames in 61 s), brach aber in der HA-Wiedergabe nach wenigen Paketen ab (`Stream ended; no additional packets`). Der Proxy bietet HA und go2rtc weiterhin eine stabile lokale `index.m3u8` und allokiert bei jedem (Neu)Start im Hintergrund eine frische signierte Quelle.
- Netzversorgte Kameras behalten die frische RTSP-Allokation pro Streamstart; die Low-Power-Erkennung, die Fallback-Kette und der 10-s-Mindestabstand bei `Stream.update_source()` bleiben unverändert. Bei einem Worker-Fehler verwirft die Kamera beim Türspion die zwischengespeicherte Proxy-Allokation und verbindet sich über dieselbe lokale URL neu, damit die go2rtc-Registry stabil bleibt.
- Stillbilder nutzen weiterhin die direkt allokierte frische Quelle über `ffmpeg`; damit bleibt der zuvor behobene HTTP-500-Fehler ohne aktiven Stream behoben. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: 183 Tests grün (vier neue Kamera-Tests für Proxy-Quelle, Proxy-Renewal, zweiten Client und Offline-Fall), `ruff check`, `ruff format --check` und `git diff --check` sauber. Keine Geheimnis-, Token-, URL- oder Rohgeräte-ID-Werte in Doku, Tests oder Logs.


---

## [0.4.0] - 2026-11-28

### Deutsch

- Das Kamera-Livebild nutzt jetzt – wie Home Assistants eigene Tuya-Integration und Xtend Tuya – eine bei jedem Streamstart frisch allokierte RTSP-Quelle. Der bisherige lokale HLS-Re-Proxy bleibt erhalten, wird aber nur noch als Fallback verwendet.
- Batteriebetriebene Kameras werden über `wireless_lowpower=true` oder das Paar `wireless_awake` + `wireless_powermode` erkannt und nutzen HLS (ein einzelner Power-Code genügt nicht): Eine rein lesende PyAV-Probe am 28.11.2026 lieferte dort 911 Frames in 61 s, während RTSP nach 30 s erst ein Packet brachte. Die Pan/Tilt-Kamera erreichte über RTSP 884 Frames in 60 s, über HLS nur 239 Frames in 622 s.
- Scheitert die bevorzugte Allokation, wird automatisch der andere Stream-Typ und danach der lokale Proxy versucht. Meldet der HA-Stream-Worker eine unbrauchbare Quelle, setzt `Stream.update_source()` eine neu allokierte Quelle ein (Mindestabstand 10 s). Stillbilder verwenden dieselbe frische Quelle und beheben damit die bisherige HTTP-500-Meldung ohne aktiven Stream.
- Stream-URLs, Tokens, AES-Keys und Gerätekennungen erscheinen weiterhin nicht in State, Attributen, eigenen Logs, Recorder oder Diagnostics. Alle bestehenden Entity-IDs, Unique-IDs und Automationen bleiben unverändert; es werden keine Geräte-Schreibbefehle eingeführt, die Wallbox bleibt read-only.
- Für Stillbilder wird Home Assistants `ffmpeg`-Komponente als Manifest-Abhängigkeit geladen; die Signature entspricht dem eingebauten Tuya-Camera-Code und ist seit HA 2025.8 verfügbar. Qualität: 179 Tests grün, Ruff und Formatierung sauber, `git diff --check` sauber. Unabhängige Vorabprüfung durch Claude Sonnet 5.5 mit „FREIGABE MIT AUFLAGEN“; alle Auflagen (Test-Patch, engere Low-Power-Heuristik, Bildpfad ohne Stream-Detach und ffmpeg-Dependency) wurden vor dem Release eingearbeitet.


---

## [0.3.1] - 2026-11-28

### Deutsch

- **Historisches Verhalten ab 0.3.1, ab 0.4.45 aufgehoben:** Geräte aus `tuya_project_cloud` erschienen ab Home Assistant 2026.8 in Home Assistants Abschnitt „Verknüpfte Geräte“ gemeinsam mit den Einträgen der Original-`tuya`-Integration und von Xtend Tuya. Ursache war, dass die Registry-Einträge bisher nur den eigenen Identifier `tuya_project_cloud` trugen, während die beiden anderen Integrationen den gemeinsamen Identifier `tuya` verwenden.
- **Historisches Verhalten ab 0.3.1, ab 0.4.45 aufgehoben:** `tuya_device_info()` ergänzte `("tuya", <Geräte-ID>)` zusätzlich zum bestehenden `("tuya_project_cloud", <Geräte-ID>)`. HA verknüpft Registry-Einträge ab 2026.8 über gemeinsame Identifier beziehungsweise Connections; auf älteren Versionen kann der gemeinsame Identifier Registry-Einträge verschiedener Tuya-Integrationen zusammenführen. Entity-IDs, Unique-IDs, Automationen und Geräte-Schreibbefehle bleiben unverändert; die Wallbox bleibt read-only.
- Qualität: 169 Tests grün, Ruff und Formatierung sauber. Nach HACS-Upgrade und bestätigtem Neustart 17/17 Live-Checks grün: 8 Geräte, 85 Entitäten, unveränderte Entity-/Unique-ID-Hashes, alle Geräte mit verknüpften Registry-Einträgen, das Beispielgerät mit `tuya` und `xtend_tuya`, 0 `unavailable`, 0 `unknown`, 0 Repairs, 0 Automationen, keine neuen Stream-Fehler. Unabhängige Freigabe durch Claude Sonnet 5.5 ohne verbleibende Blocker.


---

## [0.3.0] - 2026-11-27

### Deutsch

- Das Kamera-Livebild läuft jetzt über einen lokalen HLS-Re-Proxy. Home Assistant und go2rtc sehen pro Kamera eine stabile lokale `index.m3u8`; die kurzlebigen signierten Tuya-URLs, AES-Keys und Mediensegmente bleiben ausschließlich im Proxy-Speicher.
- Der Proxy registriert jede Kamera unter einem opaken Token, schreibt Key- und Segment-URLs auf lokale Pfade mit `.ts`/`.key` um und erneuert eine Allokation automatisch nach 120 Sekunden oder bei einer fehlgeschlagenen Playlist. Meldet der HA-Stream-Worker eine unbrauchbare Quelle, wird die Allokation verworfen und `Stream.update_source()` mit derselben lokalen URL aufgerufen. Die go2rtc-Stream-Registry muss dadurch nicht neu registriert werden.
- Stream-URLs, Tokens und AES-Keys erscheinen weiterhin nicht in State, Attributen, eigenen Logs, Recorder, Diagnostics oder Config Entry. Die lokalen Proxy-Pfade sind opak und enthalten keine Tuya-Geheimnisse; der 144-Bit-Pfad-Token wirkt aber wie ein Bearer-Zugang zum Livestream und sollte nicht öffentlich geteilt werden. Beim Entladen des Config Entries werden alle Token-Routen und Proxy-Zustände entfernt; die drei HA-Views bleiben registriert und antworten ohne gültigen Token mit 404. Es werden keine Geräte-Schreibbefehle eingeführt; die Wallbox bleibt read-only.
- Alle bestehenden Entity-IDs, Unique-IDs und Automationen bleiben unverändert. WebRTC wird weiterhin nicht angeboten (`device not supports`); die signierte RTSPS-Alternative lieferte in der Probe keine Frames und wird nicht verwendet.
- Qualität: 168 Tests grün, Ruff und Formatierung sauber. Eine End-to-End-Probe beider Kameras lief je 180 Sekunden über den Proxy – PyAV und ffmpeg (go2rtc-kompatibel) – ohne Fehler. Ein zusätzlicher 10-Minuten-Soak je Kamera über die volle `RESOURCE_TTL` (600 s) endete ebenfalls mit `exit=0` und leeren Fehlerlisten. Unabhängige Freigabe durch Claude Sonnet 5.5 ohne verbleibende Blocker.


---

## [0.2.8] - 2026-11-27

### Deutsch

- Behebt das Problem, dass ein Kamera-Livebild nach kurzer Zeit stehen blieb und die Oberfläche danach `mpegts: wrong sync byte` sowie `DESCRIBE failed: 404` meldete. Ursache war nicht WebRTC, sondern eine abgelaufene signierte HLS-URL: Der HA-Stream-Worker retryt eine fehlgeschlagene Quelle unbegrenzt mit exakt derselben URL, ohne `stream_source()` erneut aufzurufen.
- Die Kamera verfolgt jetzt den vom HA-Stream-Worker gemeldeten Verfügbarkeitswechsel und ersetzt eine unbrauchbar gewordene Quelle über die öffentliche API `Stream.update_source()` durch eine neu allokierte signierte URL. Ein Mindestabstand von 10 Sekunden verhindert wiederholte Allokationen bei kurz aufeinanderfolgenden Fehlern; bei offline- oder veraltetem Gerät wird keine URL angefordert.
- Signierte URLs bleiben weiterhin nur im Speicher. Die Integration schreibt sie nicht in State, Attribute, eigene Logs, Recorder oder Diagnostics; ihre Fehlermeldungen nutzen pseudonymisierte Gerätekennungen.
- Alle bestehenden Entity-IDs, Unique-IDs und Automationen bleiben unverändert. Es werden keine Geräte-Schreibbefehle eingeführt; die Wallbox bleibt read-only. WebRTC wird weiterhin nicht angeboten (`device not supports`); der lokale 404 war ein Folgefehler der ungültigen HLS-Daten.
- Qualität: 152 Tests grün, Ruff und Formatierung sauber. Unabhängige Code-Freigabe nach Gegenprüfung der HA-Quellen ohne verbleibende Blocker.


---

## [0.2.7] - 2026-11-27

### Deutsch

- Die vier verifizierten DPS-Integer-Codes werden anhand der Geräte-Specifications ausgelegt: `Wert / 10**scale` mit dem `scale` des Geräts und fest hinterlegten, live bestätigten Einheiten sowie passenden Device-/State-Classes. Damit gleicht die Anzeige der Original-`tuya`-Integration, ohne einen geratenen festen Faktor.
- Für das Balkonkraftwerk erscheinen `cur_power` in W (`power`/`measurement`), `cur_voltage` in V (`voltage`/`measurement`), `cur_current` in mA mit empfohlener Anzeige in A (`current`/`measurement`) und `add_ele` in kWh (`energy`/`total_increasing`). Diese Sensoren tragen lesbare Namen ohne „(Rohwert)“ und behalten ihre bisherigen Entity-IDs.
- Unbekannte Codes, Kalibrierungswerte wie `power_coe`, Temperatur-, Feuchte- und Akku-Codes sowie fehlende oder ungültige Specifications bleiben unverändert roh. Die Auslegung wird beim Setup eingefroren; später eintreffende oder geänderte Specifications wirken erst nach einem Reload. Die Befehlspfade für Switch, Number, Light, Climate und Cover wurden nicht angefasst; die Wallbox bleibt read-only.
- Alle bestehenden Unique-IDs, Entity-IDs und Automationen bleiben stabil. Neu hinzu kommt `add_ele`, sofern das Gerät den Code meldet – ohne gültige Specification als Rohwert, mit gültiger Specification als Messsensor. `cur_power`, `cur_voltage` und `cur_current` behalten ihre Entity-IDs und erhalten nur bei gültiger Specification Einheiten und Classes.
- Diagnostics geben weiterhin keine Specifications-Metadaten aus; Redaction, Pseudonymisierung und die DE/EN-Übersetzungen wurden entsprechend erweitert und geprüft.
- Qualität: 142 Tests grün, Ruff und Formatierung sauber. Unabhängige Code-Freigabe nach drei Prüfrunden ohne verbleibende Blocker.


---

## [0.2.6] - 2026-11-27

### Deutsch

- Behebt einen Fehler, durch den der `dé EV Charger` trotz vorhandener IoT-Core-Shadow-Daten als unverfügbar angezeigt wurde. Tuya lehnt die klassischen Endpunkte `status`, `functions` und `specifications` für dieses Gerät mit den errno `2003`/`2009` („function not support“ bzw. „not support this device“) ab; die Werte liegen jedoch weiterhin frisch im Thing-Shadow vor.
- Die Antwortcodes `2003`/`2009` werden nun als erwartetes Merkmal von IoT-Core-only-Geräten erkannt. Ein fehlgeschlagener Legacy-Status markiert das Gerät nicht mehr als Fehler, löst keine Repairs aus und verändert keine bestehenden Entity-IDs, Automationen oder Konfigurationen.
- Sensoren aus dem Thing-Shadow richten ihre Verfügbarkeit nach den tatsächlich vorhandenen und erfolgreich aktualisierten Shadow-Daten statt nach dem Legacy-Status. Damit bleiben die 16 Lader-Sensoren verfügbar, sobald der Shadow Werte liefert; echte Shadow-Fehler und offline-Geräte bleiben weiterhin `unavailable`.
- Ein fehlgeschlagener oder abgelehnter Shadow-Abruf markiert die Sensoren jetzt ausdrücklich als nicht aktuell; veraltete Werte bleiben nicht `available`. Wird der Legacy-Status nicht unterstützt, wird ein zuvor gespeicherter Status verworfen, damit keine alten DPS-Werte als aktuell erscheinen. Echte IoT-Core-Berechtigungsfehler lösen weiterhin einen Repair aus.
- Diagnostics weist nun beide Aktualisierungsstatusse (`last_update_success`, `shadow_last_update_success`) pro Gerät aus; ohne sensible Werte. Echte Fehler (Autorisierung, Netzwerk, Rate-Limits, ungültige Antworten) werden unverändert erkannt; Redaction und Pseudonymisierung bleiben intakt. Es wurden keine Übersetzungsschlüssel geändert.
- Qualität: 117 Tests grün, Ruff und Formatierung sauber. Unabhängige Freigabe durch Claude Sonnet 5.5 ohne verbleibende Blocker.


---

## [0.2.5] - 2026-11-27

### Deutsch

- UX: Bekannte DPS-Codes erhalten lesbare, de/en-lokalisierte Namen statt technischer Codes. Da die Skalierung pro Gerät unterschiedlich sein kann, bleiben alle DPS-Werte ausdrücklich als Rohwerte gekennzeichnet; es werden keine Einheiten, Device-Classes oder Statistiken erfunden.
- Der doppelten Helligkeitssteuerung wird nur vorgebeugt, wenn die Light tatsächlich denselben Code nutzt. Andernfalls bleibt `bright_value_v2` wie in 0.2.4 als Number verfügbar. Alle 73 bestehenden Entity-IDs, Automationen und Konfigurationen bleiben unverändert.
- Bestehende Switches behalten ihre Platzierung auf der Gerätekarte; es werden keine Entity-Kategorien nachträglich geändert. `work_state_debug` ist nun als Diagnose gekennzeichnet, und die Firmware aus dem Shadow erscheint als Geräte-Firmware. Zustandsübersetzungen gibt es nur für live belegte Werte (`101` = Bereitschaft, `300` = Lädt); die Anzeigenamen einiger Shadow-Sensoren wurden präzisiert (z. B. „Configured maximum current“), ihre Entity-IDs bleiben gleich.
- Fehler und Repairs nutzen vollständig lokalisierte Sätze statt englischer Rohmeldungen. Auch andere Befehlsfehler als Code 1106 werden als verständlicher `HomeAssistantError` gemeldet; Debug-Logs behalten Fehlercodes, aber keine sensiblen Rohtexte.
- Die Kamera folgt jetzt derselben Verfügbarkeitslogik wie die übrigen Plattformen; die Stream-URL wird weiterhin nie gespeichert oder protokolliert. Regionsnamen vermeiden doppelte Klammern, Geräte ohne Namen erhalten einen freundlichen Platzhalter statt der internen ID.
- Alle Plattformen deklarieren `PARALLEL_UPDATES`. Die Mindestversion steigt auf Home Assistant 2025.8.0, weil `OptionsFlowWithReload` dort eingeführt wurde.
- Qualität: 109 Tests grün, Ruff und Formatierung sauber. Zwei unabhängige Review-Runden durch Claude Sonnet 5.5, abschließend ohne verbleibende Release-Blocker.


---

## [0.2.4] - 2026-11-27

### Deutsch

- Qualitäts-Audit der Integration ohne Funktionsverlust: alle bestehenden Plattformen, Entitäten, Services, Automationen, Dashboards und Konfigurationen bleiben erhalten.
- API-Härtung: HTTP-Status werden geprüft (401/403/429/5xx), Token-Refresh ist gegen parallele Requests abgesichert, kurze Token-Laufzeiten werden begrenzt und die Geräteliste unterstützt Pagination.
- Coordinator: Shadow-Werte werden alle 60 Sekunden aktualisiert und bei leerer oder fehlgeschlagener Antwort sofort erneut versucht; neue Lader-Sensoren erscheinen dynamisch, sobald Daten eintreffen. Fehlgeschlagene Statuslesevorgänge markieren betroffene Geräte als unverfügbar.
- Setup-Fehler werden korrekt als `ConfigEntryNotReady`/`ConfigEntryAuthFailed` gemeldet; Repairs werden gedrosselt und beim Entfernen des Eintrags gelöscht. Ein abgelehnter Befehl (1106) erzeugt einen Repair und eine lokalisierte `ServiceValidationError`.
- Datenschutz: Redaction und Pseudonymisierung für Tokens, Secrets, Access-ID/Secret-Werte, Geräte-IDs, UIDs, Stream-URLs und `m3u8`; Diagnostics enthalten weiterhin keine vertraulichen Werte.
- Stabilität der Entity-IDs: Light- und Cover-DPS-Codes werden in fester Reihenfolge gewählt. Der Switch-Filter behält bewusst alle live beobachteten Boolean-, Enum-, Integer- und String-Codes bei und schließt nur doppelte Light-Codes aus.
- UX/DE/EN: lokalisierte Regionsauswahl, Reauth ohne erneute Validierung alter Daten, korrekte Options-Texte zu deaktivierten Entitäten und präzisere Sensorbezeichnungen. Die Doku beschreibt jetzt eindeutig, dass nur zur Laufzeit kein App-Login nötig ist.
- Tests/CI: 81 Tests grün, `pytest.ini` mit `strict-markers`/`strict-config`, `validate.yml` mit Concurrency und Timeouts, Ruff und Formatierung sauber.


---

## [0.2.3] - 2026-11-27

### Deutsch

- Die Climate-Entity nutzt jetzt `native_current_temperature`, `native_target_temperature` und `_attr_native_temperature_unit`. Damit verschwinden die Deprecation-Warnungen, die ab Home Assistant 2027.11 zum Fehler würden.
- Ein doppelt gesetztes `TARGET_TEMPERATURE`-Feature bei Geräten mit `mode`-DPS wurde entfernt.
- Version und Dokumentation auf 0.2.3 nachgezogen; 49 Tests grün, Ruff sauber.


---

## [0.2.2] - 2026-11-27

### Deutsch

- Live-Fix: Tuya liefert `values` von Integer-Funktionen teilweise als JSON-String. Der Client normalisiert solche Werte jetzt zu einem Dictionary; die `number`-Plattform überspringt ungültige oder unvollständige Bereiche statt beim Setup abzubrechen.
- Zwei neue Regressionstests (JSON-String-Normalisierung und robustes Number-Setup); insgesamt 49 Tests grün, Ruff sauber.
- Version und Dokumentation auf 0.2.2 nachgezogen.


---

## [0.2.1] - 2026-11-27

### Deutsch

- CI: Der Autostart der Reauth-Flows wird im Auth-Fehler-Test während der Teardown-Phase unterdrückt; damit laufen alle 47 Tests auch auf dem GitHub-Runner sauber.
- HACS-Metadaten: Repository-Topics und eigene Brand-Assets (`icon.png`, `icon@2x.png`) ergänzt; die HACS-Validierung ist damit vollständig grün.
- Dokumentation und Version auf 0.2.1 nachgezogen.


---

## [0.2.0] - 2026-11-27

### Deutsch

- Thing-Shadow-Client (`GET /v2.0/cloud/thing/{id}/shadow/properties`) mit 16 flachen Lader-Sensoren für Spannung, Strom, Leistung, Energie, Ladestrom und Firmware.
- `camera`-Plattform mit kurzlebigen HLS-URLs aus `POST /v1.0/devices/{id}/stream/actions/allocate`; keine URL in State, Attributen, Logs, Recorder oder Diagnostics.
- Coordinator lädt Shadow-Daten einmal pro Gerät, meldet fehlende IoT-Core-Autorisierung als Repair und startet bei Auth-Fehlern den Reauth-Flow.
- Optionen für Shadow und Kamera; `OptionsFlowWithReload` lädt den Eintrag nach dem Speichern neu.
- Redaction um `stream_url`, `url`, `m3u8` und `token` erweitert; Diagnostics enthalten nur Shadow-Codes, keine Werte.
- 47 Tests grün, Ruff-Prüfung und Formatierung sauber, Live-Probe mit 8 Geräten und 23 Shadow-Properties erfolgreich.
- Testabhängigkeit `PyTurboJPEG` ergänzt: HA importiert `turbojpeg` beim Laden der Kamera-Plattform.


---

## [0.1.0] - 2026-11-27

### Deutsch

- Live-Machbarkeitsbeweis für reinen Projekt-Token (Access ID/Secret) ohne App-Login.
- Config Flow mit Access ID, Access Secret und Region; Reauth und Intervall-Optionen.
- Async OpenAPI-Client mit HMAC-SHA256, Token-Cache und Fehlerklassen.
- `DataUpdateCoordinator` für Geräteliste, Status, Funktionen und Spezifikationen.
- Dynamische Entitäten: Switch, Sensor, Number, Light, Climate, Cover.
- Diagnostics mit Redaction und Repairs für API-/Regionsprobleme.
- Unit-Tests und Dokumentation (de/en).
