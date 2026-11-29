# Architektur `tuya_project_cloud` (Stand 2026-11-27)

[English](architektur.en.md)

## 1. Ziel und Scope

Home-Assistant-Custom-Integration, die **ausschließlich die Tuya OpenAPI** mit Access ID + Access Secret nutzt. Kein App-Login zur Laufzeit, kein User Code, kein QR-Scan, kein Passwort. Das App-Konto wird nur einmalig in der Tuya-Konsole verknüpft.

**Bewiesener Scope (Live 2026-11-27):** Geräte, die über `GET /v1.0/iot-01/associated-users/devices` mit dem Projekt-Token sichtbar sind. Lesen und Steuern über `GET/POST /v1.0/devices/...` sind mit dem Projekt-Token verifiziert. Ergänzt: IoT-Core-Shadow (`GET /v2.0/cloud/thing/{id}/shadow/properties`, 23 DPS-Werte) und Stream-Allokation (`POST /v1.0/devices/{id}/stream/actions/allocate`, HLS).

**Nicht im Scope:** Geräte ohne App-Konto-Verknüpfung (unsichtbar), `iot-03`-Familie ( für dieses Projekt nicht autorisiert), LAN/local_key, Pulsar-Push (spätere Phase).

## 2. Entscheidungen

| Entscheidung | Begründung |
|---|---|
| Eigener.async API-Client (`aiohttp`) statt `tuya-connector-python` | Das offizielle SDK ist sync (2021), nutzt `requests` und damit Executor-Threads. Die Signatur ist stabil und klein; ein eigener Async-Client vermeidet Blocking und gibt volle Kontrolle über Timeouts, Redaction und Fehler. HA-seitig werden dennoch bestehende Patterns wiederverwendet. |
| Nur `v1.0/devices` + `v1.0/iot-01/associated-users` | Live bewiesen. `iot-03` liefert `28841105 no permissions`. |
| `DataUpdateCoordinator` (Polling) | Kein Push-Kanal im Projekt-only-Modus. Coordinator ist der HA-Standard für Polling und liefert `available`, `last_update_success`, Repairs-Integration. |
| `entry.runtime_data` | Aktueller HA-Standard, kein globals `hass.data`. |
| Dynamische Entitäten aus `functions` + `status` | Geräte sind produktspezifisch; keine feste DPS-Tabelle. Entity-Descriptions pro Plattform mit Code→Entity-Mapping. |
| Repair-Issues für Auth/Region/API-Autorisierung | Nutzer-korrigierbare Zustände (falsche Region, fehlende API-Freischaltung) gehören in den Repair Registry. |
| Diagnostics mit Redaction | Tokens, Secrets und personenbezogene DPS-Werte dürfen nie in Diagnostics erscheinen. |
| IoT-Core-Shadow für Laderdaten | Die klassischen `/status`, `/functions` und `/specifications` liefern beim Charger keine Werte; nur der Thing-Shadow ist autorisiert und liefert 23 DPS. |
| Flache Sensoren statt JSON-Attribute | `x_metrics` und `x_charger_info` werden in `shadow.py` zerlegt, skaliert und als eigene Sensoren mit `device_class`/Einheit/`state_class` abgebildet. |
| Kamera mit frischer RTSP- und HLS-Allokation | `stream_source()` allokiert pro Streamstart eine neue Quelle: RTSP für die Pan/Tilt-Kamera, HLS für Kameras mit `wireless_lowpower=true` oder dem Paar `wireless_awake` + `wireless_powermode`. Seit 0.4.1 ist der lokale HLS-Re-Proxy mit opakem Token für batteriebetriebene Kameras der Hauptpfad; bei netzversorgten Kameras wird er erst nach dem anderen Typ als Ausweichpfad versucht. Der Proxy hält signed URLs, AES-Keys und Segmente nur im Speicher und liefert seit 0.4.2 ein gleitendes Vier-Segment-Fenster mit steigender `EXT-X-MEDIA-SEQUENCE`, stabilen lokalen Segment-URIs, Version 6 mit `EXT-X-DISCONTINUITY-SEQUENCE`, genau einer `EXT-X-DISCONTINUITY` beim Allokationswechsel und seit 0.4.28 2-s-Erkennung mit mindestens 2 s Abstand zwischen erzwungenen Reallokationen bei erstarrter Playlist. Seit 0.4.3 rebasiert er PCR/PTS/DTS neu allokierter Segmente, weil FFmpeg den HLS-Offset nicht anwendet. Meldet der Worker eine unbrauchbare Quelle, setzt `Stream.update_source()` eine neu allokierte Quelle ein (Mindestabstand 10 s). Keine Stream-URL erscheint in State, Logs oder Diagnostics. Stillbilder rufen `ffmpeg.async_get_image()` über die Manifest-Abhängigkeit `ffmpeg` auf. Seit 0.4.15 bleibt der opake Token je Gerät über Reloads stabil, `restore()` belebt Routen laufender Worker, und HA's `preload_stream`-Pref verhindert den blockierenden `Stream.stop()`-Pfad. Seit 0.4.19 wird die Rebase-Referenz gegen das Maximum aller im Playlist-Fenster gemessenen DTS abgesichert, damit übersprungene Segmente keine DTS-Rücksprünge erzeugen. Seit 0.4.20 bildet ausschließlich der erste echte Video-PES-DTS die Grundlage des Rebase; PCR-only-Fragmente werden kurz erneut geholt und nicht gecacht. Seit 0.4.21 wird der Delta pro Segment aus dem eigenen rohen DTS und einem monotonen Ziel berechnet, weil Tuya innerhalb einer Generation unterschiedliche DTS-Basen liefert. Seit 0.4.22 erkennt der Proxy den PMT-Videoeintrag frischer Segmente und blendet Mainstream-Fragmente aus, damit HA nicht ein vom Worker nicht mehr demuxbares zweites Video-Stream-Objekt erhält. Seit 0.4.23 wartet er im ersten Fenster auf eine klare Format-Mehrheit, bevor er Segmente bekannt gibt, und entfernt bereits bekannte Fragmente mit abweichendem Fingerprint; ein 10-s-Fallback verhindert ein dauerhaftes Warten. Seit 0.4.24 gilt eine 2:1-Mehrheit aus zwei Mainstream- und einem Substream-Fragment nicht mehr als klar; der Fallback setzt nach 10 s immer das neueste lesbare Format. Keine Stream-URL erscheint in State, Logs oder Diagnostics.muxtes zweites Video-Stream-Objekt erhält. |
| `OptionsFlowWithReload` | Shadow- und Kamera-Optionen erfordern einen Neuaufbau der Plattformen; HA lädt den Entry nach dem Speichern automatisch neu. |

## 3. Datenfluss

```
Config Flow (access_id, access_secret, region)
        │
        ▼
  TuyaOpenApi (async, HMAC-SHA256, Token-Refresh)
        │
        ├─ GET /v1.0/token?grant_type=1
        ├─ GET /v1.0/iot-01/associated-users/devices  → Geräteliste
        ├─ GET /v1.0/devices/{id}/functions           → Command-Vokabular
        ├─ GET /v1.0/devices/{id}/status              → DPS-Werte
        ├─ GET /v1.0/devices/{id}/specifications      → Typen/Constraints
        ├─ POST /v1.0/devices/{id}/commands           → Steuerung
        ├─ GET /v2.0/cloud/thing/{id}/shadow/properties → Laderdaten (alle 60 s, sofortiger Retry bei leerer Antwort)
        └─ POST /v1.0/devices/{id}/stream/actions/allocate → kurzlebige RTSP- oder HLS-URL
        │
        ▼
  TuyaProjectCloudCoordinator (DataUpdateCoordinator)
        │  async_config_entry_first_refresh
        ▼
  Plattformen: switch | sensor | light | climate | cover | number | camera
        │  Entity-Description: dps_code oder shadow_code → HA-Entity
        ▼
  Diagnostics / Repairs
```

## 4. Module

| Datei | Verantwortung |
|---|---|
| `const.py` | Domain, Konfigurationsschlüssel, Regions→Base-URL, DPS-Code-Konstanten, Plattformen |
| `api.py` | `TuyaOpenApi`: Signatur, Token, Geräteliste, Status, Functions, Specifications, Commands, Thing-Shadow, Stream-Allokation. Eigene Fehlerklassen. |
| `shadow.py` | `ShadowSensorDescription`, Mapping der 16 Lader-Sensoren, JSON-Zerlegung und Skalierung |
| `interpret.py` | Auslegung der vier verifizierten DPS-Integer-Codes mit `scale` aus den Specifications und fest hinterlegten Einheiten/Classes; beim Setup eingefroren, alle anderen Codes bleiben roh |
| `config_flow.py` | `user`-Step (ID, Secret, Region), Duplikatprüfung, `reauth`, Options (Intervall, Shadow, Kamera) mit Reload |
| `coordinator.py` | `DataUpdateCoordinator[dict[str, TuyaDevice]]`, Geräte-Mapping, Shadow-Refresh alle 60 s, veraltete Geräte→unavailable, Fehler→Repairs/Reauth |
| `entity.py` | `TuyaProjectCloudEntity` (DPS) und `TuyaShadowEntity` (Shadow): `device_info`, `unique_id`, `available` |
| `switch.py`, `sensor.py`, `light.py`, `climate.py`, `cover.py`, `number.py`, `camera.py` | Dynamische Entitäten aus DPS- und Shadow-Codes bzw. RTSP-/HLS-Livestream |
| `stream_proxy.py` | Hauptpfad für batteriebetriebene Kameras seit 0.4.1, Ausweichpfad für netzversorgte Kameras: lokaler HLS-Re-Proxy mit opaken Tokens, Rewrite von Key/Segment-URLs, TTL-Caches, HA-Views und Entfernung aller Token-Routen und Proxy-Zustände beim Unload |
| `diagnostics.py` | Redaction von Token/Secret/`local_key`/Stream-URL/`m3u8`; nur Shadow-Codes, keine Werte |
| `repairs.py` | Auth-, Region-, API- und IoT-Core-Autorisierungs-Issues |
| `strings.json`, `translations/{de,en}.json` | UI-Texte und Repair-Beschreibungen |

## 5. Datenmodell

```python
@dataclass
class TuyaFunction:
    code: str
    type: str  # Boolean, Integer, Enum, String, Json
    values: dict  # min/max/step/scale oder Enum-Ranges


@dataclass
class TuyaShadowProperty:
    code: str
    value: Any = None
    dp_id: int | None = None
    time: int | None = None


@dataclass
class TuyaDevice:
    id: str
    name: str
    category: str
    product_id: str
    online: bool
    uid: str  # App-Account-UID, nicht ausgeben
    owner_id: str  # Home-ID, nicht ausgeben
    status: dict[str, Any]  # code → value
    functions: dict[str, TuyaFunction]
    specifications: dict[str, TuyaFunction]
    shadow: dict[str, TuyaShadowProperty]  # IoT-Core-Thing-Shadow
```

`local_key` wird bewusst **nicht** gespeichert – die Integration ist Cloud-only.

## 6. Entity-Mapping (erste Iteration)

| Plattform | Erkennung über DPS-Code / Kategorie |
|---|---|
| switch | Functions mit `switch`/`onoff`/`power`/`enable` im Code; Boolean und bestehende Enum-/Integer-/String-Codes bleiben aus Kompatibilitätsgründen erhalten, Light-Codes werden ausgeschlossen |
| sensor | Status-Codes ohne Function (Read-only), z. B. `battery`, `temperature`, `humidity`, `motion_record`; verifizierte Integer-Messcodes mit Skalierung und Klassen aus den Specifications |
| light | `switch_led`, `bright_value`, `colour_data`, `temp_value` |
| climate | `temp_set`, `mode`, `fan_speed`, `windspeed`, Kategorie `kt` |
| cover | `control`, `percent_control`, `position`, Kategorie `cl`/`curtain` |
| number | Integer-Functions mit `min`/`max`/`step`, die nicht bereits zu light/climate/cover gehören |
| sensor (Shadow) | Geräte mit `x_work_state`, `x_metrics`, `x_charger_info` o. ä.; 16 gemappte Sensoren mit `shadow_`-Präfix in der Unique-ID, die beim Eintreffen von Daten dynamisch ergänzt werden |
| camera | Kategorie `sp` oder Functions mit `stream`; RTSP über `stream_source()`, HLS für Low-Power-Geräte und als Fallback |

Für die vier verifizierten DPS-Integer-Codes (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) wird `Wert / 10**scale` mit dem `scale` aus den Geräte-Specifications angewendet; Einheiten und Device-/State-Classes sind fest hinterlegt und entsprechen der Original-`tuya`-Integration. Die Auslegung wird beim Setup eingefroren, damit Metadaten und Wert nicht auseinanderlaufen; ein Reload ist nötig, wenn Specifications später eintreffen. Ohne verlässliche Specification bleibt der Rohwert erhalten. Die `x_*`-Shadow-Skalierung (Spannung/Strom/Leistung/Energie aus `x_metrics` ×0,1, `x_charger_info.e` ×0,1) stammt weiterhin aus Community-Referenzen und ist `(unbelegt im Detail)`; Zeiten und Rohzähler mit unklarer Einheit werden nicht abgebildet. Lesbare Status-Codes mit passenden Hinweisen (`battery`, `temperature`, `humidity`, …) werden als `sensor` mit `EntityCategory.DIAGNOSTIC` erzeugt. Völlig unbekannte Codes werden nicht geraten und nicht gesteuert.

## 7. Fehler- und Reauth-Strategie

| Fehler | Reaktion |
|---|---|
| `sign invalid`, `1004`, `1005`, 401 | `ConfigEntryAuthFailed` aus Setup **oder Coordinator** → Reauth-Flow |
| `28841105` (API nicht autorisiert) | Repair-Issue „api_not_authorized“, Entitäten trotzdem aus Status, keine Commands |
| `28841105` auf Thing-Shadow | Repair-Issue „iot_core_not_authorized“, übrige Sensoren bleiben verfügbar |
| `1106 illegal permission` | Repair-Issue „command_not_authorized“ und `ServiceValidationError` mit lokalisierter Meldung; weitere Befehle bleiben möglich |
| Timeout / 5xx / 429 | `ConfigEntryNotReady` beim Setup, `UpdateFailed` im Coordinator, Backoff |
| Falsche Region → leere Liste | Repair-Issue „region_mismatch“ |
| Stream-Allokation fehlgeschlagen | `stream_source()` liefert `None`; Setup und andere Entitäten bleiben gesund |
| Quelle abgelaufen / ungültige Stream-Daten | Die Kamera allokiert erneut und ruft `stream.update_source()` mit der frischen Quelle auf (10 s Mindestabstand) |

## 8. Tests

- `tests/test_api.py`: Signatur-Vektoren, Token-Refresh und -Lock, HTTP-Status/429, Pagination, Fehlerklassen, Shadow-Mapping, Stream-Allokation.
- `tests/test_config_flow.py`: user/reauth/duplicate, Options inkl. Shadow/Kamera.
- `tests/test_coordinator.py`: Geräte-Mapping, Auth→Reauth, Shadow-Refresh und -Retry, veraltete Geräte, Repair-Throttling, Command-1106, IoT-Core-Autorisierung.
- `tests/test_init.py`: Setup/Fehlerpfade/Unload, `runtime_data`, Repairs-Cleanup, Forwarding der `camera`-Plattform.
- `tests/test_entities.py`: DPS- und Shadow→Entity-Mapping, dynamische Shadow-Sensoren, stabile Light-/Cover-Codes, Kompatibilität der Switch-Codes.
- `tests/test_camera.py`: RTSP-/HLS-Auswahl, Fallback-Kette, Offline-Fall, Option, Stream-Fehler, Erneuerung abgelaufener Quellen, Drosselung, Status-Callback, frische Stillbild-Quelle und Delegation an den HA-WebRTC-Provider.
- `tests/test_device_description.py`, `tests/test_webrtc.py`, `tests/test_webrtc_sdp.py`: offizielle Tuya-Kategorie-Codes/DE-EN-Labels, IPC-MQTT-Signalisierung mit getrennten Kandidatenpuffern und Timeout-Fehler sowie SDP-Normalisierung nach xtend/offizieller Demo.
- `tests/test_stream_proxy.py`: URL-Rewrite ohne Geheimnisse, gleitendes HLS-Fenster, steigende `MEDIA-SEQUENCE`, Reallokation erstarrter Playlists, Timestamp-Rebasing über Allokationswechsel, begrenzte Body-/Metadaten-Caches, unbekannte Tokens und 404-Verhalten der Views.
- `tests/test_hls_ts.py`: PCR/PTS/DTS-Kodierung inklusive Präfix-Nibbles und Markerbits, 33-Bit-Wraparound, PES ohne optionalen Header und AES-128-Roundtrip mit PKCS7-Padding.
- `tests/test_diagnostics.py`: Redaction inkl. Stream-URL/`m3u8`, nur Shadow-Codes im Output.

Ist: 291 Tests grün (0.4.28; 288 in 0.4.27; 286 in 0.4.26; 0.4.25 CodeQL-Wartung ohne Laufzeitänderung; 248 in 0.4.24, 245 in 0.4.23, 243 in 0.4.22, 240 in 0.4.21, 239 in 0.4.20, 237 in 0.4.19, 236 in 0.4.18, 235 in 0.4.17, 234 in 0.4.16, 233 in 0.4.15, 230 in 0.4.14, 230 in 0.4.13, 230 in 0.4.12, 230 in 0.4.11, 223 in 0.4.10, 221 in 0.4.9, 220 in 0.4.8, 217 in 0.4.7, 216 in 0.4.6, 213 in 0.4.5, 211 in 0.4.4), `ruff check` und `ruff format --check` sauber (Python 3.14). Mindestversion ist Home Assistant 2025.8.0, weil `OptionsFlowWithReload` dort eingeführt wurde. Die Geräte-Metadaten tragen seit 0.3.1 zusätzlich den Shared-Identifier `tuya`, damit HA Einträge aus `tuya_project_cloud`, `tuya` und Xtend Tuya unter „Verknüpfte Geräte“ gruppiert. `pytest.ini` setzt `asyncio_mode = auto`, `strict-markers` und `strict-config`; `validate.yml` nutzt Concurrency und Timeouts. Die Kamera-Tests benötigen zusätzlich `PyTurboJPEG` für `homeassistant.components.camera` und `ha-ffmpeg` für die `ffmpeg`-Manifest-Abhängigkeit.

## 9. Iterationsplan

1. **Iteration A:** `const.py`, `api.py`, `config_flow.py`, `coordinator.py`, `__init__.py`, `manifest.json`, `strings.json`,translations – plus API/Config-Flow/Coordinator-Tests.
2. **Iteration B:** `entity.py` + `switch.py`, `sensor.py`, `number.py` – plus Entity-Tests.
3. **Iteration C:** `light.py`, `climate.py`, `cover.py` – plus Tests.
4. **Iteration D:** `diagnostics.py`, `repairs.py` – plus Redaction-/Repairs-Tests. ✅ abgeschlossen
5. **Iteration E:** README de/en, `hacs.json`, `pytest.ini`, `requirements_test.txt`, Changelog de/en, Architektur/Machbarkeit de/en. ✅ abgeschlossen
6. **Iteration F:** Shadow-Client, `shadow.py`, `camera.py`, Optionen, Redaction, de/en-Doku gemäß Ausbauplan. ✅ abgeschlossen
7. **Iteration G:** Live-Probe der neuen Client-Methoden (8 Geräte, 23 Shadow-Properties, HLS-Allokation) ohne Geheimnisausgabe. ✅ abgeschlossen
8. **Iteration H:** lokaler HLS-Re-Proxy mit stabiler Quelle für HA/go2rtc, URL-/Key-Rewrite und pseudonymisierten Fehlerpfaden. ✅ abgeschlossen
9. **Iteration I (0.4.0):** frische Allokation pro Streamstart wie HA Core und Xtend Tuya, RTSP für netzversorgte und HLS für batteriebetriebene Kameras, Fallback-Kette und Stillbild über `ffmpeg`. ✅ abgeschlossen
10. **Iteration J (0.4.1):** Rückkehr zum lokalen HLS-Re-Proxy für die Videowiedergabe batteriebetriebener Kameras; RTSP bleibt direkt, Stillbilder bleiben direkt über `ffmpeg`, Proxy-Renewal ohne Registry-Wechsel. Im HA-Live-Test blieb der Worker jedoch erneut nach zwei Paketen stehen. ✅ abgeschlossen, von K ersetzt
11. **Iteration K (0.4.2):** Der lokale HLS-Re-Proxy des Türspions liefert eine konforme Live-Playlist mit gleitendem Vier-Segment-Fenster, monotoner `EXT-X-MEDIA-SEQUENCE`, stabilen lokalen Segment-URIs, einer Diskontinuität am Allokationswechsel und 30-s-Reallokation bei erstarrter Tuya-Playlist. RTSP und Stillbildpfad unverändert. ✅ abgeschlossen
12. **Iteration L (0.4.3):** Der Proxy rebasiert PCR/PTS/DTS der entschlüsselten Segmente über Allokationswechsel hinweg, weil FFmpeg HLS-Diskontinuitäten nicht auf die Zeitstempel anwendet. Ein 91,7-s-Live-Soak mit HA-Validierung ergab 2734 Frames, 3 Allokationen und 0 Zeitstempel-Sprünge. RTSP- und Stillbildpfad unverändert. Code, Laborsoak und HA-Live-Verifikation abgeschlossen (140 s durchgehend `streaming`, 0 Zeitstempel-Sprünge und 0 Stream-Fehler). ✅ abgeschlossen
13. **Iteration M (0.4.4):** UX-Excellence-Audit aller sichtbaren Entitäten und Übersetzungen. DPS-Aliase bekamen eigene Anzeigenamen, unbekannte Codes eine klare `Code:`-Kennzeichnung, funktional irreführende Namen (`humanoid_filter`, `sd_format`) wurden korrigiert bzw. mit Warnhinweis versehen, und Diagnostics nutzt eine verständliche Redaktionsbeschreibung. DE/EN bleiben key- und platzhaltergleich; vier neue Regressionstests sichern Eindeutigkeit und Sicherheitshinweise. Stream-, Entity-ID-, Unique-ID- und Schreibpfade unverändert. ✅ abgeschlossen
14. **Iteration N (0.4.5):** Nach dem erweiterten Sonnet-5.5-Review: `sd_format` ist bei neuen Installationen deaktiviert, der letzte doppelte Anzeigename (`basic_device_volume`/`volume`) aufgelöst, die Proxy-Doku ist auf den Hauptpfad für batteriebetriebene Kameras korrigiert, und zwei weitere Regressionstests sichern SD-Default und Wallbox-Read-only. Stream-Code, Entity-IDs, Unique-IDs, Automationen, Device-Identifiers und Schreibpfade unverändert. ✅ abgeschlossen
15. **Iteration O (0.4.6):** Der More-info-Dialog des Türspions blieb in der Ladeanimation, weil der Proxy Upstream-MIME-Typen mit Parametern ungeprüft an `web.Response` weitergab und ein blockierter alter Streamworker die `camera/stream`-Antwort verzögern konnte. MIME-Typen werden jetzt normalisiert, der Stopp eines fehlgeschlagenen Workers ist auf zwei Sekunden begrenzt, und drei Regressionstests sichern beide Pfade. Entity-IDs, Unique-IDs, Automationen und Schreibpfade bleiben unverändert. ✅ abgeschlossen; UI-Beleg des Türspions nach Installation erbracht, PAN-Instabilität führte zu 0.4.7
16. **Iteration P (0.4.7):** Ein 8-Minuten-UI-Soak zeigte, dass die direkt allokierte signierte RTSP-URL der netzversorgten Kamera nach etwa fünf Minuten abläuft; go2rtc behält die tote URL, `update_source()` ersetzt sie nicht, und der WebRTC-Player verschwindet bei weiterhin `streaming` meldendem HA. Alle Kameras nutzen jetzt den lokalen HLS-Re-Proxy mit stabiler URL und Hintergrund-Erneuerung; Stillbilder und die direkte Fallback-Kette bleiben unverändert. Kamera-Tests und Doku sind angepasst. ✅ Code abgeschlossen, UI- und Soak-Prüfung nach Installation in den Release Notes
17. **Iteration Q (0.4.8):** Der PAN-HLS-Stream enthält fehlerhafte ADTS-AAC-Frames; HA aktiviert `aac_adtstoasc` und bricht das Muxen ab. Der Proxy entfernt Audioeinträge aus der PMT und ersetzt Audio-Pakete durch Null-Pakete, ohne Paketanzahl, AES-Ausrichtung oder Timestamp-Rebasing zu verändern. Drei neue TS-Tests sichern PMT-CRC, Null-Pakete und video-only-Segmente. ⚠️ Wirkungslos, weil Tuya ungültige PMT-CRCs sendet.
18. **Iteration R (0.4.9):** Der Proxy liest die PMT-PID aus der PAT, toleriert die defekte CRC und schreibt die PMT ohne Audioeintrag mit frischer CRC neu. Ein realer 843-Pakete-Auszug zeigt 24 geänderte Pakete und eine gültige PMT-CRC. Vier neue TS-Tests sichern PAT-Erkennung, CRC-Neuberechnung, Null-Pakete und video-only-Segmente. ⚠️ Im laufenden PAN-Stream wirkungslos, weil die Audioentfernung am Rebase hing.
19. **Iteration S (0.4.10):** Audio wird beim Ausliefern jedes verschlüsselten Segments entfernt, auch bei übersprungenem Rebase und fehlenden Allokationsmetadaten (Fallback über lokale Key-Zeile). Zwei neue Proxy-Tests sichern beide Pfade. ⚠️ Im Livestream wirkungslos, weil nicht block-aligned Segmente an der alten `decrypt()`-Prüfung scheiterten.
20. **Iteration T (0.4.11):** Verschlüsselung wird über die vollständige TS-Paketsynchronisation erkannt; `decrypt_segment()`/`encrypt_segment()` verarbeiten partielle AES-Blöcke und lassen den cipher tail unverändert. Sieben neue Tests sichern Roundtrips für 5/829/840/862 Pakete, Sync-Erkennung und Tail-Erhaltung. ⚠️ Im Livestream weiterhin wirkungslos.
21. **Iteration U (0.4.12):** Maskierte DEBUG-Diagnose zeigte `no audio found` trotz nachgewiesener Audiospur. ✅ Ursache eingegrenzt.
22. **Iteration V (0.4.13):** Die lokale Key-Zeile des Segments hat Vorrang vor Allokationsmetadaten; DEBUG zeigt `sync=47, packet_aligned=False`. ✅ Padding als Ursache eingegrenzt.
23. **Iteration W (0.4.14):** PKCS7-Padding wird nach dem Entschlüsseln entfernt und vor dem Wiederverschlüsseln wieder angehängt; die Audioentfernung wirkt jetzt auf echte 155856-/162064-Byte-PAN-Segmente. ✅ Code abgeschlossen, UI- und Soak-Prüfung nach Installation in den Release Notes
24. **Iteration X (0.4.15):** Das PAN-Frontend erhielt nach einem Reload kurz eine HLS-URL, der Proxy lieferte die Playlist aber mit `404`, weil der Unload die Token-Route eines noch laufenden Workers entfernte; zusätzlich hielt ein blockierter Worker das HA-Stream-Lock über `Stream.stop()` ohne Timeout. Der Token ist jetzt pro Gerät stabil und wird mit frischem Coordinator re-registriert; `restore()` belebt laufende Routen, und `preload_stream` verhindert den blockierenden Stopp. Maskierte DEBUG-Stufen zeigen nur einen Token-Hash. Risiko: Streams starten früher und bleiben länger aktiv (mehr CPU/Netzwerk); ein manuell deaktiviertes Preload wird beim Neuladen überschrieben. 233 Tests grün. ✅ Code abgeschlossen, UI- und Soak-Prüfung nach Installation in den Release Notes
25. **Iteration Y (0.4.16):** Der PAN-Player verschwand weiterhin nach ~40 s, obwohl der Proxy-Stream lief. Die HA-Playlist blieb bei `MEDIA-SEQUENCE:0` stehen; der Worker meldete `Packet corrupt`. DTS-Messungen zeigten 3–5 s Rücksprünge an Allokationsgrenzen. Ursache: Der globale `next_dts`-Zähler wurde nur beim Abruf aktualisiert und hinkte hinter der sichtbaren Playlist her, wenn Segmente übersprungen wurden. Jedes Segment merkt sich jetzt die DTS des letzten sichtbaren Segments; der Rebase-Offset nutzt diese Referenz. Risiko: Ein zwischenzeitlich aus dem Fenster gefallenes Segment kann die Referenz um eine Segmentdauer zurücksetzen; der Test deckt genau diesen Fall ab. 234 Tests grün. ❌ Live-Prüfung: DTS-Rücksprünge blieben an Diskontinuitäten, PAN-Player wechselte weiterhin zu WebRTC.
26. **Iteration Z (0.4.17):** Die 0.4.16-Referenz kam aus Segmenten ohne gemessenen `last_dts` und blieb daher hinter der Playlist zurück. Jedes Segment trägt jetzt eine Referenz aus der Playlist-Reihenfolge: gemessener DTS des vorangehenden Segments plus ein Frame, sonst die aus `#EXTINF` vorhergesagte DTS-Position. Beim Rebase hat der gemessene DTS des direkten Vorgängers Vorrang. Risiko: Eine zu hohe Vorhersage erzeugt eine kleine Lücke statt eines Rücksprungs; das ist für HA harmlos. Zwei neue Regressionstests decken übersprungene und nie abgerufene Segmente ab. 235 Tests grün. ❌ Live-Messung: Rücksprünge blieben an allen Diskontinuitäten (1,5–7,5 s).
27. **Iteration AA (0.4.18):** Der generationsweise Offset wurde nur einmal aus der Playlist-Referenz des ersten Segments berechnet; lag diese hinter dem bereits ausgelieferten Maximal-DTS, startete die gesamte neue Generation zu tief. Die Referenz wird jetzt gegen `state.next_dts` plus ein Frame abgesichert. Risiko: Ein zu hohes Maximum erzeugt eine kleine Lücke statt eines Rücksprungs; das ist für HA harmlos. Ein numerischer DEBUG-Eintrag dokumentiert Referenz, Roh-DTS, Ziel und Offset ohne URLs oder Tokens. Neuer Regressionstest `test_rebase_never_drops_below_served_maximum`. 236 Tests grün. ❌ Live-Prüfung: Clampgriff nie, drei Rücksprünge von ~1,45 s pro 90 s.
28. **Iteration AB (0.4.19):** `state.next_dts` blieb hinter DTS zurück, die bereits aus anderen Positionen des Fensters ausgeliefert wurden. Der Offset wird jetzt gegen das Maximum aller `first_dts`/`last_dts` im Fenster plus ein Frame abgesichert. Risiko: Eine zu hohe Referenz erzeugt eine kleine Lücke statt eines Rücksprungs; das ist für HA harmlos. 237 Tests grün, numerischer DEBUG-Nachweis ohne Geheimnisse. ❌ Live-Prüfung: zwei Rücksprünge pro 90 s, PAN-Player nur `readyState=2` bei `currentTime≈6 s`, danach WebRTC ohne Video; Forensik wies die Abweichung von genau `137520` Ticks nach.
29. **Iteration AC (0.4.20):** Der Offset wurde aus dem ersten angeforderten Segment einer Allokation berechnet. Dieses ist oft ein PCR-only-Fragment (`first=137520`) ohne Video-PES, während die vollständigen Videosegmente roh bei `0` beginnen; der gecachte Offset verschob sie zu tief. `pes_timestamps()` liefert jetzt ausschließlich PES-DTS-Werte, unvollständige Fragmente werden bis zu sechsmal im 0,4-s-Abstand erneut geholt und nie gecacht. Risiko: maximal 2,4 s zusätzliche Latenz; ohne Video-PES bleibt das Segment ungepatcht, aber ohne falschen Dauer-Offset. Zwei neue Regressionstests, 239 Tests grün. ❌ Live-Prüfung: Offset blieb generationsweise gecacht; Segment 50 bei `9755427`, Segment 53 bei `9617907` (Rücksprung 1,07 s), PAN-Player `readyState=2` → `hls:false`.
30. **Iteration AD (0.4.21):** Der Delta wird jetzt pro Segment aus dessen eigenem rohen DTS und einem monotonen Ziel aus Playlist-Referenz, Fenster-Maximum und globalem Zähler berechnet. Der generationsweise Offset-Cache und das Überspringen älterer Generationen entfallen. Risiko: kleine Vorwärtslücken statt Rücksprünge, für HA harmlos. Neuer Regressionstest für rohe Basen `137520` und `0` in einer Generation, 240 Tests grün. ✅ Code abgeschlossen, UI- und Soak-Prüfung nach Installation in den Release Notes
31. **Iteration AE (0.4.22):** Segmentforensik zeigte, dass Tuya jede neue Allokation mit einem 1920×1080/29,97-fps-Mainstream-Fragment beginnt; danach folgen 640×360/15-fps-Substream-Segmente. FFmpeg legte für das gemischte Fenster ein zweites Video-Stream-Objekt an, während HA den beim Worker-Start gemerkten Stream weiter demuxte und keine Pakete mehr erhielt. Der Proxy liest jetzt den PMT-Videoeintrag jedes neuen Segments einmalig, ermittelt die Mehrheit im Fenster und blendet abweichende Formate bereits im ersten ausgelieferten Fenster aus. Risiko: vorübergehend weniger als vier Segmente und keine sofortige Übernahme eines formatswechselnden Anbieters; beide Fälle bleiben konsistent. Zwei neue Regressionstests, 243 Tests grün. ✅ Code abgeschlossen, UI- und Soak-Prüfung nach Installation in den Release Notes
32. **Iteration AF (0.4.23):** Die Live-Prüfung von 0.4.22 zeigte, dass die Drei-Segment-Mehrheit für das allererste Fenster zu spät kommt: Tuya liefert dort gelegentlich nur ein einzelnes Mainstream-Fragment, das FFmpeg als erstes Video-Stream-Objekt übernimmt und an dem HA anschließend festklebt. Der PMT-Fingerprint trennt die Formate zuverlässig, greift aber erst nach dem Advertising. Der Proxy gibt jetzt solange eine leere, aber gültige Live-Playlist heraus, bis zwei Segmente dasselbe Format zeigen oder die Drei-Segment-Mehrheit greift; das erste echte Segment trägt eine Diskontinuität. Bekannte Segmente mit abweichendem Fingerprint werden nachträglich entfernt. Ein 10-s-Fallback verhindert ein dauerhaftes Warten. Risiko: bis zu 10 s späterer Streamstart bei nur einem Formatfragment und verzögerte Übernahme echter Formatwechsel. Zwei neue Regressionstests, 245 Tests grün. ❌ Dauerprüfung: 8-Minuten-Soak mit 15-s-Stalls ab ~260 s, `readyState=4` nur in 10/32 Proben; Quality Gate mit `claude-sonnet-5-5` lehnte die Dauerfreigabe ab.
33. **Iteration AG (0.4.24):** Der Soak von 0.4.23 zeigte, dass die 2:1-Mehrheit aus zwei Mainstream- und einem Substream-Fragment als „klar“ galt und den falschen Videoeintrag dauerhaft pinpte. Außerdem beendete der 10-s-Fallback nur das Warten, ohne ein Zielformat zu setzen, sodass die Nachfilterung inaktiv blieb. Ein Format gilt jetzt bei mindestens zwei identischen Fragmenten ohne Gegenformat oder bei mindestens drei Vorkommen des dominanten Formats, die zugleich das neueste Fragment sind; der Fallback setzt immer das neueste lesbare Format. Risiko: bis zu 10 s späterer Streamstart bei zwei Mainstream- und einem Substream-Fragment, verzögerte Formatwechsel und kurz übersprungene Segmente mit unlesbarem PMT. Drei neue Regressionstests, 248 Tests grün. ❌ Dauerprüfung: 48 Proben über 471 s, 19/47 Stall-Intervalle, `readyState=4` nur 11/48, Zeitfortschritt ~26 % der Wandzeit; Quality Gate nicht freigegeben. Details in den Release Notes.
34. **Iteration AH (0.4.24, Messung ohne Codeänderung):** Das Quality Gate verlangte vor jedem weiteren Fix eine Durchsatzmessung. Der Proxy empfing in maskierten DEBUG-Logs kontinuierlich 24–40 Segmente pro Minute, ohne Format-Warten, ohne Verwerfungen und ohne Stale-Allokation. Die Variant-Playlist des HA-Stream-Endpunkts dagegen hielt dreimal 2,05 s (`durSum=6,15`) und erhöhte `#EXT-X-MEDIA-SEQUENCE` nur in Schüben von drei bis vier Segmenten alle 25–35 s; dazwischen stand sie still, und der Player zeigte `readyState=2` mit `duration ≈ currentTime`. Damit liegt die verbleibende Drosselung hinter dem Proxy im HA-Stream-/HLS-Pfad, nicht in der PMT-Formatwahl. Ein scheinbarer DTS-Sprung von ~550 s in den Rebase-Logs erwies sich als Artefakt vermischter Logs zweier Kameras ohne Routenkennung und wird nicht als Ursache gewertet. Keine Codeänderung, keine Versionserhöhung; DEBUG-Overrides wieder auf `DEFAULT`. Offen: HA-seitige Segmentveröffentlichung bzw. ein gut belegter Proxy-seitiger Hebel.
35. **Iteration AI (0.4.24, Einzelkamera-Messung ohne Codeänderung):** Die Zähler der ersten Messung waren über beide Kameras gemischt und deshalb nicht belastbar. In einem zweiten Lauf mit nur aktivem PAN-Stream lieferte der Proxy in 180 s 122 Segmentanfragen bzw. 101 verschiedene Segmente (≈ Echtzeit), während die HA-Variant-Playlist nur um 24 Sequenzen vorrückte (49 s Medienzeit, 19/35 Halteintervalle, `readyState=4` in 10/36). Die Rebase-Logs zeigen zwei Zeitachsen derselben Kamera mit je kontinuierlichem DTS-Fortschritt (+0,45 s bzw. +2,05 s an den alle 31 s liegenden Allokationsgrenzen) – kein Zeitstempel-Sprung. Mit `stream`-DEBUG erscheinen ausschließlich `libav.hls`/`libav.mpegts`-Warnungen „Packet corrupt“, die laut HA-Core-Issue #75134 bekanntes und meist harmloses Rauschen sind; keine Worker-Neustarts, Timeouts oder anderen Fehler. `camera.get_stream_source` wurde in dieser HA-Version entfernt, daher konnte die Zahl der *advertisierten* Proxy-Segmente nur über die tatsächlich ausgelieferten Segmente bestimmt werden. Ein Runtime-Test mit deaktiviertem `preload_stream` brachte keinen belastbaren Hebel und wurde auf `true` zurückgesetzt. Fazit: Der Proxy erfüllt die Zuverlässigkeitsanforderung; die verbleibende Drosselung liegt im HA-Stream-/HLS-Veröffentlichungspfad. Ohne belegten Hebel keine weitere Versionserhöhung.
36. **Iteration AJ (0.4.26):** Die Gerätebeschreibung liest jetzt `product_name` und setzt `model`/`model_id` wie die offizielle HA-Tuya-Integration; ein neuer diagnostischer Sensor zeigt den offiziellen Tuya-Kategorie-Code mit DE/EN-Label. Bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen bleiben unverändert. Ein experimenteller nativer HA-WebRTC-Pfad nutzt dieselbe Access-ID/Secret-Anmeldung, Cloud-WebRTC-Config, IPC-MQTT-Hub und SDP-Helper nach offizieller Doku, `webrtc-demo-go` und Xtend Tuya; er ist standardmäßig aus, der HLS-Proxy bleibt Hauptpfad. `stream_type=1` und der User/Device-WebRTC-Endpunkt wurden live widerlegt; unsere Offers erreichen den MQTT-Hub, aber Tuya antwortet nicht. Das Quality Gate monierte zuerst default-aktives WebRTC, gemeinsame Kandidatenpuffer, fehlenden Timeout-Fehler, blockierendes Setup und fehlende Versionsgrenze; diese Punkte plus Capability-Flag, altem MQTT-Client und spätem Disconnect-Callback sind behoben. Die Soak-Runde deckte zusätzlich auf, dass die überschriebenen WebRTC-Hooks bei deaktivierter Option go2rtc-Offers mit `Tuya WebRTC is not available` blockierten; sie delegieren jetzt an die HA-Basisimplementierung. 274 Tests grün, Ruff sauber, drei UX-Runden grün. ❌ Dauerprüfung: 8-Minuten-Soak mit laufendem Video bis 261 s, danach verschwand der Frontend-Player, während der Proxy weiter Segmente empfing und der HA-Worker mit `Immediate exit requested` endete; keine Dauerfreigabe für PAN; der WebRTC-Pfad ist nicht als stabil freigegeben. Final Gate mit `claude-sonnet-5-5` nach Abschluss der DE/EN-Doku: **REJECT** (fehlender bestandener PAN-Dauer-Soak, kein Vergleichsbeleg für den unveränderten Proxy-Pfad).

37. **Iteration AK (0.4.26, Dauerbetriebsdiagnose ohne Code-Änderung):** Die zuvor als Stream-Regression gewerteten Soak-Abbrüche bei ~111 s gingen auf das CDP-Messharness zurück: Der Tab wurde ohne `Page.bringToFront` geöffnet, blieb im Hintergrund, und die Wiedergabe wurde gedrosselt. Mit HAs `OUTPUT_IDLE_TIMEOUT = 30` beendete der Streamworker danach den Ausgabe-Idle; die folgenden HTTP-404 kamen von der abgelaufenen Playlist. Eine 5-Minuten-Playlist-Sonde mit wach gehaltenem `fetch(inst.url)` lieferte 57/57 HTTP-200-Proben (`seq` 6→39, `dseq=0`, `discontinuities=0`), zeigte aber `currentTime` deutlich hinter der Wandzeit. Lösung: Das Vordergrund-Harness bringt den Tab in den Vordergrund, setzt Fokus und Sichtbarkeit und spielt aktiv ab; die DEBUG-Overrides von `tuya_project_cloud` und `stream` wurden danach auf `DEFAULT` zurückgesetzt. Risiko: Ein tatsächlich im Hintergrund liegender Browser bleibt ein HA-Idle-Timeout-Anwendungsfall, den die Integration nicht erzwingen kann. Ergebnis: 10,5-Minuten-Soak, 125 Proben durchgehend sichtbar/fokussiert, `withVideo=125`, `playingTicks=125`, `timeResets=0`, `maxTime=151,81 s`, keine 404, keine Konsolenfehler. `stream_proxy.py` bleibt gegenüber `origin/main` unverändert; die lokalen WebRTC-/Gerätetyp-Änderungen betreffen den HLS-Hauptpfad nicht. Damit ist der frühere REJECT-Punkt „fehlender bestandener PAN-Soak“ empirisch erledigt; der Gate ist nach aktualisierter Doku erneut zu bewerten.

38. **Iteration AL (0.4.26, Xtend-Feature-Abbildung):** Alle relevanten Xtend-Tuya-Fähigkeiten wurden in einer DE/EN-Matrix erfasst und priorisiert. Ursache der verbleibenden Lücke: Unsere Kameraerkennung kannte nur `sp`, während Xtend auch `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` und sechs IPC-DPS-Codes nutzt. Lösung: `camera.py` ergänzt die Kategorien und eine reine Code-Präsenzprüfung; riskante Xtend-Wege (auth-deaktivierender HTTP-Debug-View, Rohdiagnostik mit `local_key`, Cloud-DP-Mutation, Multi-Account, IR-Plattform) bleiben bewusst ausgeschlossen. Risiko: Geräte mit IPC-Code erhalten additiv eine Kamera-Entität; bestehende Entity-IDs, Unique-IDs, Device-Identifiers und Automationen sind unverändert. Ergebnis: zwölf neue Regressionstests, 286 Tests grün, Ruff sauber, vollständige DE/EN-Matrix; der HLS-Hauptpfad und `stream_proxy.py` bleiben unverändert.

39. **Iteration AM (0.4.27, Xtend-Streampfad und Ladestrom):** Der kontinuierliche PAN-Stream von Xtend Tuya beruht auf nativem HA-WebRTC mit benutzergebundenem Token und zugehöriger `uid` im IPC-MQTT-Hub; der HLS-Proxy ist dort nur Fallback. Bei uns bleibt die Anmeldung ausschließlich über `accessid`/`secret`; ein User-Passwort-, QR- oder Code-Login zur Laufzeit wäre ein Auth-Wechsel mit neuen Geheimnissen und ist ausgeschlossen. `rc=0` beim Publish belegt nur die lokale paho-Übergabe, nicht die Gerätezustellung; der Token-/Hub-Kontext ist die wahrscheinlichste, aber nicht bewiesene Ursache der ausbleibenden Antwort. Risiko: WebRTC bleibt experimentell und standardmäßig aus; der HLS-Hauptpfad und `stream_proxy.py` sind unverändert. Lösung: Zwei risikoarme Quickwins übernommen – der Offer-Header lässt `sub_dev_id`/`tid` weg (Xtend-Async-Pfad), und die MQTT-Konfigurationsgültigkeit folgt `expire_time` mit 30-s-Guard und 60–3600-s-Grenzen. Ergebnis: zwei neue Regressionstests, 288 Tests grün, Ruff sauber, keine ID- oder Automationsänderung. Parallel wurde der dé EV Charger geprüft: Ohne Bestätigungs-DPS für `x_charge_current` beweist ein Cloud-Erfolg keine geänderte Stromstärke; der Schreibpfad bleibt gesperrt, der Testplan (Cloud-Erfolg + Readback + gerichtete Messstromänderung) wurde nicht ausgeführt. Auth-deaktivierende Debug-Views, Rohdiagnostik, Cloud-DP-Mutation und Multi-Account bleiben weiterhin ausgeschlossen.

40. **Iteration AN (0.4.28, HLS-Durchsatz):** Ursache des PAN-Ruckelns war die Generationwechsel-Logik im Proxy: Bei vollem Vier-Segment-Fenster übernahm sie nur ein frisches Segment pro Allokation (~0,25×), und der Stale-Zweig setzte `last_new` ohne echten Fortschritt. Lösung: Alle frischen Segmente werden übernommen, die Identität ist der signaturfreie Segmentpfad, bekannte Namen gelten nur über die vorherige Allokation, und `last_new` folgt nur tatsächlich gesendeten Segmenten. Die Erkennung erstarrter Playlists geht von 30 s auf 2 s, der Mindestabstand erzwungener Erneuerungen beträgt 2 s. Risiko: höhere Allokationsrate und mögliche Wiederholung älterer Segmentnamen bei echten Replays; Fenstergrenze, Diskontinuität und DTS-Rebase halten die Zeitachse monoton. Ergebnis: drei neue Regressionstests, 291 Tests grün, Ruff sauber; zwei 9-Minuten-Vordergrund-Soaks mit 1,627×/1,686× Fortschritt, 0,23/0,0 Stalls/min, `readyState=4` in 92,4 %/96,6 %, keine Zeit-Rücksetzer, keine 404/429/5xx, keine Konsolenfehler. Zwischenstände mit 30-s-Stale (~0,26×) und dreigenerationiger Dedup (0,792×, 3,61 Stalls/min) wurden verworfen. Keine ID- oder Automationsänderung; Wallbox read-only.

Nach jeder Iteration: Annahmen dokumentieren, Tests verifizieren, Architektur anpassen. Der Einsatz in der laufenden HA-Instanz ist für 0.2.4 verifiziert: HACS-Upgrade installiert, Config Entry `loaded`, 8 Geräte und 73/73 Entity-IDs unverändert (0 fehlend, 0 neu).
