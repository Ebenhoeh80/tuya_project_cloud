# Tuya Project Cloud für Home Assistant

[English](README.en.md)

Eine Home-Assistant-Custom-Integration, die Geräte **ausschließlich über die Tuya OpenAPI** mit einem eigenen Cloud-Projekt (Access ID + Access Secret) steuert. **Zur Laufzeit kein App-Login, kein App-Passwort, kein QR-Code und kein User-Token.** Das App-Konto wird einmalig in der Tuya-Konsole verknüpft, damit dessen Geräte in der OpenAPI sichtbar sind.

## Status

**Stand 0.4.29 (30.11.2026):** Die Aufbereitung nach dem Vorbild der Original-Tuya-Integration ist umgesetzt: CJK-freie Geräte-, Produkt- und Modellnamen, dynamisches Nachladen neu erscheinender Entitäten auf allen Plattformen, lesbare Namen für `countdown_2` bis `countdown_8`, ein neues `icons.json`, klar getrennte Fehlermeldungen, konservativer Registry-Cleanup und gehärtete Diagnostics. Zusätzlich gibt es den rein lesenden Service `tuya_project_cloud.get_device_status`, opt-in-Einstellungen für Entity-Kategorien und Einheits-Normalisierung sowie zusätzliche, präsenzgesteuerte Charger-Shadow-Sensoren mit DE/EN-Zustandstexten. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen bleiben unverändert; die Wallbox bleibt read-only. Ergebnis: 308 Tests grün, `ruff check` und `ruff format --check` sauber. Der HLS-Proxy bleibt unverändert Hauptpfad; die Veröffentlichung erfolgt erst nach bestandenem Final Gate.

Machbarkeit am 27.11.2026 live bewiesen: Token, Geräteliste, Status, Funktionen und ein idempotenter Steuerbefehl (`POST /v1.0/devices/{id}/commands`) funktionieren mit dem reinen Projekt-Token. Ebenfalls live umgesetzt: Der `dé EV Charger` liefert über den IoT-Core-Shadow 23 DPS-Werte, aus denen 16 Sensoren entstehen; der Türspion liefert über `stream/actions/allocate` ein kurzlebiges HLS-Livebild. Siehe [Machbarkeitsbericht](docs/machbarkeit.md), Abschnitte 10 und 11.

Zuvor 0.4.28: 291 Tests grün, Ruff sauber, Mindestversion Home Assistant 2025.8.0. Der HLS-Proxy übernimmt jetzt alle frischen Segmente einer Allokation, erkennt ein erstarrtes Upstream-Fenster nach 2 s und begrenzt erzwungene Erneuerungen auf mindestens 2 s Abstand; Segmentnamen werden über die vorherige Allokation hinweg dedupliziert, ältere Namen dürfen jedoch wiederkehren, damit Tuyas Namenswiederverwendung den Live-Fenster nicht aushungert. Ein 9-Minuten-Vordergrund-Soak mit aktiver PAN-Wiedergabe lief ohne 404, Zeit-Rücksetzer oder Konsolenfehler durch. Der Xtend-WebRTC-Streampfad wurde geprüft: Er setzt einen benutzergebundenen Token voraus und ist mit unserer festen Anmeldung über `accessid`/`secret` nicht direkt übernehmbar; zwei risikoarme Quickwins (Offer-Header ohne leere Felder, MQTT-Gültigkeit aus `expire_time`) sind umgesetzt, der HLS-Proxy bleibt Hauptpfad. Der Ladestrom des dé EV Chargers bleibt read-only, weil ein Cloud-Erfolg ohne Bestätigungs-DPS keine geänderte Stromstärke am Gerät beweist (siehe [Machbarkeitsbericht](docs/machbarkeit.md)). Neu in 0.4.26 sind der Gerätetyp-Sensor mit offiziellen Tuya-Kategorie-Codes, die um Xtend-Kategorien und IPC-DPS-Codes erweiterte Kameraerkennung (siehe [Feature-Matrix](docs/xtend-feature-matrix.md)) und der experimentelle native WebRTC-Signalisierungspfad, der standardmäßig aus ist (Option `enable_webrtc`); die Dauerfreigabe für PAN bleibt an den Final Gate gebunden: Ein 10,5-Minuten-Vordergrund-Soak mit aktiver Wiedergabe lief am 29.11.2026 fehlerfrei durch (125 Proben, keine 404, keine Zeit-Rücksetzer); frühere Abbrüche bei ~111 s waren ein CDP-Hintergrund-Artefakt zusammen mit HAs `OUTPUT_IDLE_TIMEOUT = 30`, kein `stream_proxy`-Fehler (siehe CHANGELOG 0.4.26). Der Stand 0.4.24 umfasste 248 grüne Tests; 0.4.25 war ein reines CodeQL-Wartungsrelease ohne Laufzeitänderung. Der HLS-Proxy wartet seit 0.4.23 im ersten Fenster auf eine klare Videoformat-Mehrheit und entfernt Mainstream-Fragmente mit abweichendem PMT-Videoeintrag, damit FFmpeg und HA dauerhaft dasselbe Video-Stream-Objekt demuxen. Seit 0.4.24 akzeptiert er keine 2:1-Mehrheit aus zwei Mainstream- und einem Substream-Fragment mehr und setzt nach dem 10-s-Fallback immer das neueste lesbare Format. Seit 0.4.22 blendet er Mainstream-Fragmente generell aus. Der HLS-Proxy normalisiert seit 0.4.6 Upstream-MIME-Typen und begrenzt das Stoppen eines fehlgeschlagenen Streamworkers, damit der More-info-Dialog beim Türspion nicht in der Ladeanimation hängen bleibt. Sichtbare Entitätsnamen sind seit 0.4.4 eindeutig und beschreibend (DPS-Aliase mit eigenen Namen inklusive `basic_device_volume`, gekennzeichnete Codes, Warnung beim Formatieren der Speicherkarte), DE/EN vollständig lokalisiert. Seit 0.4.5 ist der destruktive `sd_format`-Schalter bei neuen Installationen standardmäßig deaktiviert. Seit 0.4.7 laufen beide Kameras für das Video über den lokalen HLS-Re-Proxy mit gleitendem Vier-Segment-Fenster, steigender `EXT-X-MEDIA-SEQUENCE`, stabilen lokalen Segment-URIs und 30-s-Reallokation bei erstarrter Playlist: Eine frisch allokierte RTSP-URL läuft nach etwa fünf Minuten ab, und go2rtc kann ihre Kopie nicht durch `Stream.update_source()` ersetzen. Ohne Proxy-Route bleibt die direkte RTSP/HLS-Fallback-Kette erhalten. Seit 0.4.3 rebasiert der Proxy die PCR/PTS/DTS-Zeitstempel der entschlüsselten Segmente bei jeder frischen Allokation, sodass HA keinen ~30-s-Sprung mehr sieht; FFmpeg ignoriert HLS-Diskontinuitäten bekanntermaßen. Seit 0.4.9 erkennt der Proxy die PMT über die PAT-Programmtabelle, tolerant gegenüber Tuyas ungültiger CRC, entfernt fehlerhafte ADTS-Audioeinträge mit frischer CRC und ersetzt Audio-Pakete durch Null-Pakete, damit HA's `aac_adtstoasc`-Filter das Muxen nicht abbricht. Seit 0.4.10 geschieht das für jedes ausgelieferte verschlüsselte Segment, auch wenn das Timestamp-Rebasing ein älteres Segment überspringt. Seit 0.4.11 funktioniert es auch bei Segmenten, deren Paketanzahl nicht durch vier teilbar ist: vollständige AES-Blöcke werden entschlüsselt, der unvollständige Rest bleibt bytegleich erhalten. Stillbilder nutzen weiterhin die direkt allokierte Quelle über `ffmpeg`. Seit 0.4.15 bleibt der opake Proxy-Token je Gerät auch über einen Integrations-Reload stabil, sodass ein noch laufender Worker seine Playlist nicht mehr mit `404` anfragt; die Integration setzt zusätzlich HA's `preload_stream`-Pref, damit der blockierende `Stream.stop()`-Pfad beim Inaktivwerden des Players vermieden wird. Seit 0.4.19 wird die Rebase-Referenz gegen das Maximum aller im Playlist-Fenster gemessenen DTS abgesichert. Seit 0.4.20 wird der Offset einer neuen Allokation ausschließlich aus dem ersten echten Video-PES-DTS berechnet; PCR-only-Fragmente werden kurz erneut geholt und nie gecacht. Seit 0.4.21 wird der Delta zusätzlich pro Segment statt pro Allokation berechnet, weil Tuya innerhalb einer Generation unterschiedliche rohe DTS-Basen liefern kann. Damit bleiben die DTS auch dann monoton, wenn HA Segmente überspringt und die Playlist-Referenz hinter dem tatsächlichen Maximum zurückbleibt. Signierte URLs, AES-Keys und Gerätekennungen erscheinen nicht in State, Attributen, eigenen Logs, Recorder oder Diagnostics. UI-Nachweis vom 28.11.2026: In einem frischen Browser-Tab mit aktivem HA-WebSocket zeigt der More-info-Dialog des Türspions ein laufendes Video (`readyState=4`, 1920×1080, fortlaufende Wiedergabezeit, keine Player-Fehler). Frühere Ladeanimationen in automatisierten Proben gingen auf einen wiederverwendeten Tab im Back-Forward Cache zurück. Die PAN-Kamera lieferte auf dem direkten RTSP-Pfad im 8-Minuten-Soak nur rund fünf Minuten Video; 0.4.7 verlegt auch sie auf den Proxy, die erneute Dauerprüfung nach Installation ist in den Release Notes dokumentiert.

Seit 0.3.1 tragen die Registry-Einträge zusätzlich den gemeinsamen `tuya`-Identifier; dadurch erscheinen sie unter „Verknüpfte Geräte“ zusammen mit den Einträgen von `tuya` und Xtend Tuya. Dieses Verknüpfungsverhalten setzt Home Assistant 2026.8 oder neuer voraus; auf älteren Versionen kann der gemeinsame Identifier Registry-Einträge verschiedener Tuya-Integrationen zusammenführen. Live-Verifikation für 0.3.1: nach HACS-Upgrade und bestätigtem Neustart 17/17 Checks grün – 8 Geräte, 85 Entitäten, unveränderte Entity-/Unique-ID-Hashes, alle Geräte verknüpft, das Beispielgerät mit `tuya` und `xtend_tuya`, 0 `unavailable`, 0 `unknown`, 0 Repairs, 0 Automationen, keine neuen Stream-Fehler; unabhängige Freigabe durch Claude Sonnet 5.5 ohne verbleibende Blocker.

Die Installation ist für 0.3.0 live verifiziert: HACS-Upgrade, bestätigter Neustart und 13/13 Checks grün – 8 Geräte, 85/85 unveränderte Entity-IDs und Unique-IDs gegenüber 0.2.8, Config Entry `loaded`, beide Kameras mit `STREAM`, 0 `unavailable`, 0 `unknown`, 0 Repairs, keine neuen Stream-Fehler. Zwei 10-Minuten-Soaks über die volle Ressourcen-Gültigkeit liefen fehlerfrei; aktive Frontend-Wiedergabe bleibt `(unbelegt)`. 0.2.6 behebt, dass der `dé EV Charger` trotz frischer IoT-Core-Shadow-Werte als unverfügbar erschien: Tuya lehnt für dieses Gerät die klassischen `status`/`functions`-Endpunkte ab (errno `2003`/`2009`), weshalb die Shadow-Sensoren ihre Verfügbarkeit jetzt aus den tatsächlichen Shadow-Daten ableiten. Bestehende Entity-IDs, Automationen und Konfigurationen bleiben unverändert.

## Voraussetzungen

- Home Assistant 2025.8.0 oder neuer (wegen `OptionsFlowWithReload`).

1. Tuya-IoT-Projekt in der [Tuya Developer Console](https://platform.tuya.com/) anlegen.
2. Access ID und Access Secret notieren.
3. In der Konsole **Link App Account** nutzen und das Smart-Life-/Tuya-App-Konto per QR bestätigen. Die Geräte des App-Kontos werden dadurch im Projekt sichtbar.
4. Die Geräte-API unter **Service API → Add Authorization** freischalten. Ohne diese Freischaltung antwortet Tuya mit `28841105`.
5. Für Laderdaten IoT Core aktivieren und das Cloud-Projekt autorisieren; sonst verweigert die Thing-Shadow-API den Zugriff.

> Die Integration benötigt keinen App-Login zur Laufzeit. Das einmalige Verknüpfen eines App-Kontos in der Tuya-Konsole ist jedoch nötig, damit Geräte in der OpenAPI erscheinen. Geräte ohne diese Verknüpfung sind für jedes Cloud-Projekt unsichtbar.

## Installation

1. In HACS → Integrationen → Benutzerdefiniertes Repository hinzufügen.
2. Repository `Ebenhoeh80/tuya_project_cloud`, Kategorie `Integration`.
3. Integration „Tuya Project Cloud“ installieren und Home Assistant neu starten.
4. Einstellungen → Geräte & Dienste → Integration hinzufügen → „Tuya Project Cloud“.
5. Access ID, Access Secret und Region eingeben.

Alternativ: `custom_components/tuya_project_cloud` nach `/config/custom_components/` kopieren.

## Konfiguration

| Feld | Bedeutung |
|---|---|
| Access ID | Client ID des Tuya-Projekts |
| Access Secret | Client Secret des Tuya-Projekts |
| Region | `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

Unter Optionen lassen sich das Abfrageintervall (10–900 s, Standard 30 s), das Lesen der IoT-Core-Shadow-Daten und die Kamera-Plattform einstellen. Laderwerte werden dabei einmal pro Minute aktualisiert; bei leerer Antwort wird sofort erneut versucht. Die experimentelle WebRTC-Option `enable_webrtc` ist standardmäßig aus. Neu und ebenfalls standardmäßig aus sind `use_entity_categories` (Konfigurations-/Diagnosebereiche) und `normalize_units` (bekannte Tuya-Einheiten und Device-Classes). Beide Optionen sind Opt-in, damit bestehende Dashboards und Verläufe nicht still verändert werden. Optionen lösen einen Reload des Eintrags aus.

## Unterstützte Entitäten

Die Integration erzeugt Entitäten dynamisch aus den DPS-Funktionen und Statuscodes jedes Geräts:

| Plattform | Erkennung |
|---|---|
| Switch | Functions mit `switch`, `onoff`, `power`, `enable`, …; Boolean und bestehende Enum-/Integer-/String-Codes bleiben erhalten, Light-Codes sind ausgeschlossen |
| Sensor | Lesbare Statuscodes wie `battery`, `temperature`, `humidity`, …; vier verifizierte Integer-Messcodes mit `scale` aus den Specifications und fest hinterlegten Einheiten/Klassen |
| Number | Integer-Functions mit `min`/`max`/`step` |
| Light | `switch_led`/`led_switch`, optional `bright_value` |
| Climate | Kategorie `kt`/`ykq`/`hvac` oder `temp_set` |
| Cover | Kategorie `cl`/`curtain`/`jc` oder `control`/`position` |
| Sensor (Shadow) | Geräte mit IoT-Core-`x_*`-Properties: Arbeitszustand, Spannungen, Ströme, Leistung, Energie, Ladestrom, Firmware; neue Sensoren erscheinen, sobald Daten eintreffen |
| Sensor (Gerätetyp) | Seit 0.4.26 ein Diagnose-Sensor pro Gerät mit dem offiziellen Tuya-Kategorie-Code und einer DE/EN-Lesebezeichnung; bleibt auch bei offline-Geräten verfügbar |
| Camera | Kategorie `sp` oder Functions mit `stream`: RTSP für netzversorgte Kameras, lokaler HLS-Re-Proxy als Hauptpfad für batteriebetriebene Kameras |

Zusätzlich entstehen seit dem Arbeitsstand 30.11.2026 nur bei tatsächlich vorhandenen Shadow-Properties weitere schreibgeschützte Sensoren: Phasenleistung L1–L3, Ladegerät-Temperatur, laufende Ladedauer, Steuerpilot-Spannung, Start/Dauer/Energie der letzten Ladung, letzte Störung mit DE/EN-Zustandstext und Lademodus. Der Service `tuya_project_cloud.get_device_status` gibt zwischengespeicherte, redaktierte Status- und optional Shadow-Werte zurück; er sendet keinen Befehl und akzeptiert `device_id` sowie `include_shadow`.

Unbekannte Codes werden nicht geraten und nicht gesteuert. Für die vier verifizierten Integer-Messcodes `cur_power`, `cur_voltage`, `cur_current` und `add_ele` übernimmt die Integration `scale` aus den Geräte-Specifications und verwendet fest hinterlegte, live bestätigte Einheiten sowie passende Device-/State-Classes – entsprechend der Original-`tuya`-Integration, aber ohne festen Skalierungsfaktor. Die Auslegung wird beim Setup festgehalten; Änderungen der Specifications wirken erst nach einem Reload. Alle übrigen DPS-Werte bleiben ausdrücklich Rohwerte. Für den Lader werden nur live beobachtete und plausibel skalierte Shadow-Werte abgebildet; nicht eindeutige Zeiten und Zähler-Rohwerte bleiben außen vor. Es werden keine Schreibbefehle an die Wallbox gesendet.

## Technische Grenzen

- Nur Cloud-Polling (`cloud_polling`), kein LAN, kein `local_key`, kein Pulsar-Push (derzeit).
- Die `iot-03`-Endpunktfamilie wird bewusst nicht verwendet; sie ist für das getestete Projekt nicht autorisiert (`28841105`).
- Geräte müssen über „Link App Account“ im Projekt sichtbar sein.
- Tuya-Rate-Limits gelten pro Projekt (z. B. Commands ~4/s).
- Diagnostics redaktieren Tokens, Secrets, `local_key`, UID, Standortdaten, Stream-URLs und `m3u8`; Geräte-IDs werden pseudonymisiert. Der lesende Status-Service nutzt dieselbe Redaction und gibt keine Rohgeräte-ID im Ergebnis zurück.
- Livevideo läuft als `camera`-Plattform mit einer bei jedem Streamstart frisch allokierten RTSP-Quelle – derselbe Weg, den HA-Core und Xtend Tuya nutzen. Batteriebetriebene Kameras (erkannt über `wireless_lowpower=true` oder das Paar `wireless_awake` + `wireless_powermode` in Status/Functions) nutzen HLS, weil ihr RTSP-Stream in der live Probe schlief. Für batteriebetriebene Kameras ist der lokale HLS-Re-Proxy mit stabiler `index.m3u8` seit 0.4.1 der Hauptpfad; für netzversorgte Kameras bleibt RTSP der Hauptpfad, und der Proxy ist nur ein Ausweichpfad, falls beide direkten Allokationen scheitern. Seit 0.4.2 begrenzt er die Playlist auf vier Segmente, erhöht `EXT-X-MEDIA-SEQUENCE` beim Herausfallen alter Segmente und allokiert nach 30 s neu, wenn Tuya keine neuen Segmente mehr liefert. Seit 0.4.3 verschiebt er die PCR/PTS/DTS-Werte neu allokierter Segmente auf die bisherige Zeitleiste, weil FFmpeg den HLS-Discontinuity-Offset nicht anwendet. Meldet der Worker eine unbrauchbare Quelle, setzt `Stream.update_source()` eine neue Allokation ein (Mindestabstand 10 s). Die Integration schreibt keine Stream-URLs in State, Attribute, eigene Logs, Recorder oder Diagnostics. Stillbilder nutzen dieselbe frische Quelle. Der 144-Bit-Pfad-Token des Proxy-Pfads ist opak und enthält keine Tuya-Geheimnisse, gewährt aber Zugriff auf den Livestream und sollte nicht öffentlich geteilt werden. Seit 0.4.26 kann die Kamera optional native HA-WebRTC-Hooks und einen experimentellen Tuya-IPC-Signalisierungspfad mit derselben Access-ID/Secret-Anmeldung nutzen (Option `enable_webrtc`, standardmäßig aus); der HLS-Proxy bleibt der wirksame Hauptpfad. Ist die Option aus oder die Signalisierung nicht vorbereitet, delegieren die WebRTC-Hooks an HA/go2rtc statt den Offer abzulehnen. Das Gerätemodell zeigt `product_name` aus der Geräteliste (Fallback `product_id`), die Modell-ID `product_id`.
- Die DPS-Skalierung folgt `Wert / 10**scale` mit dem `scale` aus den Specifications des Geräts; Einheiten und Klassen der vier verifizierten Codes sind fest hinterlegt. Ohne verlässliche Specification bleibt der Rohwert sichtbar.
- Die Skalierung der `x_*`-Werte stammt aus Community-Referenzen, nicht vom Hersteller; `(unbelegt)`.

## Entwicklung

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements_test.txt
.venv\Scripts\pytest tests/
```

Architektur und Annahmen (jeweils de/en): [docs/architektur.md](docs/architektur.md) / [docs/architektur.en.md](docs/architektur.en.md), [docs/machbarkeit.md](docs/machbarkeit.md) / [docs/machbarkeit.en.md](docs/machbarkeit.en.md), [docs/api-testplan.md](docs/api-testplan.md) / [docs/api-testplan.en.md](docs/api-testplan.en.md), [docs/xtend-feature-matrix.md](docs/xtend-feature-matrix.md) / [docs/xtend-feature-matrix.en.md](docs/xtend-feature-matrix.en.md).

## Lizenz

MIT
