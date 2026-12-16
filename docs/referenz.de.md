# `tuya_project_cloud` — Referenzspezifikation

**Dokumentstatus:** aktuelle Referenzspezifikation
**Integrationsversion:** 0.4.40 (Manifest-`version`)
**Repository-Basis:** `main`, Tag `v0.4.40`, 2026-12-04
**Sprachregel:** Englisch ist die Primärfassung; die deutsche Fassung ist diese Datei ([`referenz.md`](referenz.md)).
**Zielgruppe:** Maintainer, Reviewende, zukünftige Entwickler und LLM-Coding-Agents.

> Dieses Dokument ist eine Spezifikation, kein Tutorial. Jede nicht offensichtliche Aussage ist auf Quellcode, Tests, Changelog oder eine bestehende Dokumentation zurückgeführt. Aussagen, die nur abgeleitet sind, sind als solche markiert.

---

## 0. Lesehinweise

### 0.1 Evidenzstufen

| Stufe | Bedeutung | Typische Quelle |
|---|---|---|
| **Hoch** | Direkt im aktuellen Quellcode sichtbar **und** durch einen automatisierten Test abgedeckt. | `custom_components/tuya_project_cloud/*.py`, `tests/test_*.py` |
| **Mittel** | Im Quellcode oder Changelog dokumentiert, aber nicht unabhängig getestet, oder aus mehreren konsistenten Quellen abgeleitet. | `CHANGELOG.md`, `README.md`, Live-Messungen |
| **Niedrig** | Plausible Annahme, offene Frage oder externe Voraussetzung; vor Verlass muss sie neu geprüft werden. | dieses Dokument, inline markiert |

### 0.2 Reihenfolge der Maßgeblichkeit

1. Aktueller Quellcode unter `custom_components/tuya_project_cloud/`.
2. Automatisierte Tests unter `tests/` (441 bestanden zum Basisstand).
3. `CHANGELOG.md` / `CHANGELOG.de.md` für Historie, gemessene Live-Ergebnisse und widerlegte Hypothesen.
4. `README.md`, `docs/architektur.md`, `docs/machbarkeit.md`, `docs/api-testplan.md`, `docs/xtend-feature-matrix.md` für Kontext und Produktabsicht.

Bei Widerspruch zwischen diesem Dokument und einer älteren Unterlage gewinnt der aktuelle Code. Abschnitt 18 listet die bekannten Abweichungen.

### 0.3 Versionsgrenze

Basis ist **0.4.40**. Spätere Änderungen sind nicht Gegenstand. Historische Aussagen im `CHANGELOG.md`, die Verhalten vor 0.4.40 beschreiben, sind als Historie zu lesen und nicht als aktuelles Verhalten.

---

## 1. Executive Summary

`tuya_project_cloud` ist eine Home-Assistant-Custom-Integration, die **ausschließlich mit der Tuya-OpenAPI-Cloud** spricht. Sie nutzt ein Tuya-**Cloud-Projekt** (`access_id` + `access_secret`) und das Projekt-Token (`grant_type=1`). Sie benötigt **keinen** App-Konto-Login, verwendet **nicht** das Tuya-Mobile-SDK und führt **keine** lokale LAN-Steuerung aus.

Kernfähigkeiten in 0.4.40:

- **Cloud-Geräteerkennung und Polling** über die Associated-User-Geräteliste mit direktem Projekt-Fallback (`/v1.0/devices`).
- **Entitäten für zehn Plattformen:** switch, binary_sensor, sensor, number, select, light, fan, climate, cover, camera.
- **IoT-Core-Thing-Shadow** für Wallbox-Telemetrie und ein sicherer Ladestrom-Schreibpfad, begrenzt auf `x_charge_current`.
- **Kamera-Livebild** mit zwei unabhängigen Transporten:
  - direkte, kurzlebige **RTSP**-Allokationen für netzbetriebene Kameras mit proaktiver Erneuerung;
  - ein lokaler **HLS-Reverse-Proxy** für Batteriekameras und Fallback, der signierte Tuya-URLs verbirgt und MPEG-TS umschreibt.
- **Experimentelles natives WebRTC** über den IPC-MQTT-Hub des Projekts (Opt-in, standardmäßig aus).
- **HA-native Oberflächen:** Config Flow, Reauth, Options Flow, Diagnostics mit Redaktion, Repairs, Übersetzungen (DE/EN), ein rein lesender Status-Service und eine konservative Device-Registry-Bereinigung.
- **Härtung:** HMAC-Signatur, Single-Flight-Token-Refresh, begrenzter Retry für 429/5xx, SSRF-resistentes Proxy-Fetching, Secret-Redaktion in Logs und Diagnostics.

Die Integration ist **funktional reif für die Geräteflotte des Maintainers** (neun Cloud-Geräte wurden live verifiziert, darunter ein `dé EV Charger` und Tuya-IPC-Kameras). Sie ist **noch keine Home-Assistant-Quality-Scale-Integration**: Es gibt keine `quality_scale.yaml`, und einige Silver-/Gold-Anforderungen (etwa formale Coverage-Erklärungen und vollständige Übersetzungsabdeckung über DE/EN hinaus) sind nicht erklärt.

**Gesamtbewertung: B** — starke Engineering-Disziplin und ungewöhnlich tiefe Regressionstests, mit Restrisiken bei Cloud-API-Annahmen, Proxy-DNS-Behandlung und dem experimentellen WebRTC-Pfad. Siehe §17.

---

## 2. Scope, Nicht-Ziele und Randbedingungen

### 2.1 Im Scope

- Tuya-Cloud-Projekt-Authentifizierung und Token-Lebenszyklus.
- Geräteerkennung, Metadaten, DPS-Status, Functions und Specifications.
- IoT-Core-Thing-Shadow-Lesen und der einzige Schreibpfad für Ladestrom.
- Entitäten-Mapping und Zustandsinterpretation.
- Kamera-Stream-Allokation, HLS-Proxy, MPEG-TS-Umschreibung und WebRTC-Signalisierung.
- HA-Config/Options/Reauth, Services, Diagnostics, Repairs, Übersetzungen.
- Fehlerbehandlung, Retries, Sicherheitsgrenzen und Testevidenz.

### 2.2 Ausdrückliche Nicht-Ziele

- Lokale (LAN-)Tuya-Protokollsteuerung. Die Integration ist `iot_class: cloud_polling` (`manifest.json`).
- Tuya-App-Konto-Login oder User-Context-Token. Es wird ausschließlich das Projekt-Token verwendet.
- Cloud-Push/Subscription. Zustandsänderungen werden gepollt.
- Entfernen von Features. Die Projektregel „keine Features entfernen“ gilt für jede Änderung.
- Umschreiben von Entity-IDs, Unique-IDs, Device-Identifiers oder bestehenden Schreibpfaden. Diese sind Kompatibilitätsverträge.

### 2.3 Harte Randbedingungen

| Randbedingung | Evidenz | Stufe |
|---|---|---|
| Keine Secrets, Tokens, `local_key`, UID, Stream-URLs oder Rohgeräte-IDs in Doku, Logs oder Release-Artefakten. | `utils.py`-Redaktion; `diagnostics.py`; Log-Disziplin in `stream_proxy.py`; Projektregeln | Hoch |
| Bestehende Entity-IDs / Unique-IDs / Device-Identifiers bleiben stabil. | `entity.py`, `discovery.py`, „Risk“-Abschnitte im Changelog | Hoch |
| Der Wallbox-Schreibpfad ist auf `x_charge_current` begrenzt. | `const.py` `CHARGE_CURRENT_CODE`; `coordinator.async_set_charge_current`; `charger_control.py` | Hoch |
| Öffentliche Doku ist Englisch zuerst mit deutschem `.de.md`-Gegenstück. | `CHANGELOG.md` 0.4.37; Repository-Konvention | Hoch |
| Mindest-Home-Assistant-Version ist 2026.8.0; HACS installiert das Release-ZIP. | `hacs.json` | Hoch |

---

## 3. Systemkontext und Architektur

### 3.1 Laufzeitkomponenten

```mermaid
flowchart LR
    subgraph HA[Home Assistant]
        CF[Config Flow / Optionen / Reauth]
        CO[TuyaProjectCloudCoordinator]
        ENT[Entitätsplattformen<br/>switch, sensor, binary_sensor,<br/>number, select, light, fan,<br/>climate, cover, camera]
        PROXY[Lokaler HLS-Proxy<br/>/api/tuya_project_cloud/stream]
        WR[WebRTC-Manager<br/>optional]
        DIAG[Diagnostics / Repairs / Service]
    end

    subgraph TUYA[Tuya Cloud]
        API[OpenAPI<br/>openapi.tuyaeu.com usw.]
        SHADOW[IoT Core<br/>Thing Shadow]
        MQTT[IPC-MQTT-Hub]
        STREAM[Signierte HLS-/RTSP-<br/>kurzlebige URLs]
    end

    CF --> API
    CO -->|HMAC-signiertes HTTPS| API
    CO -->|Shadow lesen / issue| SHADOW
    ENT --> CO
    ENT -->|Stream allokieren| API
    ENT --> PROXY
    PROXY -->|Playlist, Key, Segment holen| STREAM
    WR -->|Config + Offer/Candidate| API
    WR -->|SDP-Signalisierung| MQTT
    DIAG --> CO
```

Der gesamte Cloud-Verkehr nutzt eine von Home Assistant verwaltete `aiohttp`-Session. Zugangsdaten liegen nur im Config Entry und im Speicher; die Integration persistiert selbst nichts.

### 3.2 Modulinventar

Die Zeilenzahlen sind Basiswerte 0.4.39 und nur indikativ, keine API.

| Modul | Zeilen | Verantwortung | Stufe |
|---|---:|---|---|
| `__init__.py` | 195 | Setup/Unload, Plattform-Forwarding, Status-Service, Registry-Bereinigung, Ladetick | Hoch |
| `api.py` | 648 | Tuya-OpenAPI-Client: Signatur, Token, Retry, Discovery, Shadow, Streams, MQTT/WebRTC-Config | Hoch |
| `const.py` | 124 | Domain, Endpunkte, Regionen, Defaults, Fehlercodes, Plattformliste | Hoch |
| `coordinator.py` | 414 | Polling, Metadaten-Cache, Shadow-Frische, Kommandos, Ladestrom-Bestätigung, Repairs | Hoch |
| `config_flow.py` | 282 | User-, Reauth- und Options-Flow; Credential-Normalisierung | Hoch |
| `entity.py` | 136 | Basis-Entitäten, `DeviceInfo`, Shadow-Basis | Hoch |
| `discovery.py` | 41 | Additiver dynamischer Entity-Adder | Hoch |
| `dps.py` | 194 | DPS → Entity-Descriptions; Enum-/Range-Helfer | Hoch |
| `interpret.py` | 256 | Verifizierte Integer-DPS-Skalierung/Einheiten | Hoch |
| `shadow.py` | 518 | 32 Shadow-Sensor-Descriptions, Wertextraktion, Firmware | Hoch |
| `device_description.py` | 205 | Lokalisierte Kategorie-Labels und öffentliche Gerätemetadaten | Hoch |
| `utils.py` | 142 | Redaktion, Pseudonymisierung, Label-/Unit-/Coercion-Helfer | Hoch |
| `switch.py` | 160 | DPS-Schalter + Ladestrom-Mittelungsschalter | Hoch |
| `binary_sensor.py` | 100 | Additive, rein lesende Boolean-Statussensoren | Hoch |
| `sensor.py` | 203 | DPS-, Gerätetyp-, interpretierte und Shadow-Sensoren | Hoch |
| `number.py` | 307 | DPS-Zahlen + Ladestrom-Sollwert und Feinziel | Hoch |
| `select.py` | 103 | Enum-DPS-Selects | Hoch |
| `light.py` | 126 | Licht mit Helligkeit/Farbtemperatur | Hoch |
| `fan.py` | 204 | Spec-gesteuerte Fan-Entitäten | Hoch |
| `climate.py` | 234 | Climate mit verifizierten Enum-Modi | Hoch |
| `cover.py` | 155 | Cover mit Position | Hoch |
| `camera.py` | 510 | Kamera-Entitäten, RTSP-/HLS-Auswahl, Erneuerung | Hoch |
| `stream_proxy.py` | 1234 | HLS-Reverse-Proxy, SSRF-Prüfungen, Caching, TS-Rebase | Hoch |
| `hls_ts.py` | 422 | MPEG-TS-Timestamp-/Audio-/AES-Helfer | Hoch |
| `webrtc.py` | 886 | WebRTC-Config, MQTT-Hub, SDP-Offer-/Candidate-Behandlung | Hoch |
| `webrtc_sdp.py` | 312 | SDP-Normalisierung für Tuya-Antworten | Hoch |
| `charge_controller.py` | 305 | Fehlerdiffusions-(Sigma-Delta-)Ladestrom-Mittelung | Hoch |
| `charger_control.py` | 72 | Erlaubte Stufen, Installationslimit, sichere Stufenwahl | Hoch |
| `repairs.py` | 90 | Issue-Erzeugung/-Löschung | Hoch |
| `diagnostics.py` | 133 | Redigierte Config-Entry- und Geräte-Diagnostics | Hoch |

### 3.3 Startsequenz

```mermaid
sequenceDiagram
    participant HA
    participant Init as __init__.py
    participant API as TuyaOpenApi
    participant CO as Coordinator
    participant P as Plattformen
    participant R as Repairs

    HA->>Init: async_setup_entry(entry)
    Init->>API: neuer Client(access_id, secret, region)
    Init->>CO: neuer Coordinator(hass, entry, client)
    Init->>CO: async_config_entry_first_refresh()
    CO->>API: GET /v1.0/token?grant_type=1
    API-->>CO: access_token, refresh_token, uid, expire_time
    CO->>API: GET Associated Devices (oder /v1.0/devices)
    loop jedes Gerät
        CO->>API: GET /status
        CO->>API: GET /functions (einmalig)
        CO->>API: GET /specifications (einmalig)
        CO->>API: GET Shadow (wenn fällig)
    end
    CO-->>Init: Daten-Dict
    Init->>Init: async_cleanup_device_registry()
    Init->>P: Setup für 10 Plattformen weiterleiten
    Init->>CO: charge_controller.async_tick alle 15 s planen
    CO->>R: async_update_issues(...) bei Statusänderung
```

Eigenschaften:

- Setup-Fehler werden getrennt: Authentifizierung → `ConfigEntryAuthFailed`; API-/OS-Fehler → `ConfigEntryNotReady` (HA wiederholt). **Hoch**, `__init__.py:137-154`.
- Die Registry-Bereinigung läuft **nur** nach einem erfolgreichen, nicht leeren Refresh und löst nur Geräte mit dem eigenen Identifier aus diesem Config Entry. **Hoch**, `__init__.py:99-125` + `tests/test_init.py::test_registry_cleanup_is_conservative`.
- Der Ladetick wird per `async_track_time_interval` registriert und mit dem Entry entladen. **Hoch**, `__init__.py:161-167`.

### 3.4 Poll-Zyklus

```mermaid
sequenceDiagram
    participant CO as Coordinator
    participant API as TuyaOpenApi
    participant D as TuyaDevice-Cache

    CO->>API: async_get_devices()
    API-->>CO: Liste roher Geräte
    loop jedes rohe Gerät
        CO->>D: bekannte Metadaten wiederverwenden oder neu anlegen
        CO->>API: GET /devices/{id}/status
        alt erstmalig
            CO->>API: GET /functions
            CO->>API: GET /specifications
        end
        alt Shadow aktiv, online, fällig
            CO->>API: GET /v2.0/cloud/thing/{id}/shadow/properties
        end
    end
    CO->>CO: _known = devices
    CO->>CO: Repairs aktualisieren, wenn (api_denied, iot_denied, count) sich ändert
    CO-->>Entitäten: async_update_listeners()
```

- Status wird **bei jedem** Poll geholt; statische Metadaten (`functions`, `specifications`) nur, solange sie fehlen. **Hoch**, `coordinator.py:185-245`.
- Shadow-Refresh ist auf `SHADOW_REFRESH_INTERVAL = 60 s` gedrosselt und wird bei leerem Shadow schnell wiederholt. **Hoch**, `coordinator.py:247-273` + `tests/test_coordinator.py::test_shadow_is_throttled_within_refresh_interval`, `test_shadow_is_retried_while_empty`.
- Ein Gerätefehler markiert nur dieses Gerät als veraltet (`last_update_success = False`); der Poll insgesamt gilt weiter als erfolgreich. **Hoch**, `coordinator.py:199-208` + `test_partial_device_error_keeps_device`.
- Ein nicht unterstützter Legacy-Endpunkt (`2003`/`2009`) ist bei IoT-Core-only-Geräten **erwartet** und markiert sie nicht als fehlerhaft. **Hoch**, `coordinator.py:189-198` + `test_unsupported_legacy_status_is_not_a_failure`.

### 3.5 Kommandopfad (DPS-Schreiben)

```mermaid
sequenceDiagram
    participant E as Entität
    participant CO as Coordinator
    participant API as TuyaOpenApi
    participant R as Repairs

    E->>CO: async_send_command(device_id, code, value)
    CO->>API: POST /v1.0/devices/{id}/commands
    alt Erfolg
        CO->>R: command_not_authorized löschen
        CO->>CO: async_request_refresh()
    else errno 1106
        CO->>R: command_not_authorized anlegen
        CO-->>E: ServiceValidationError(command_not_authorized)
    else anderer API-/Verbindungsfehler
        CO-->>E: HomeAssistantError(send_command_failed)
    end
```

**Hoch**, `coordinator.py:292-321` + `tests/test_coordinator.py::test_denied_command_creates_repair_and_localized_error`, `test_successful_command_clears_repair`.

### 3.6 Ladestrom-Schreibpfad

Dies ist der sicherheitskritischste Pfad der Integration.

```mermaid
sequenceDiagram
    participant E as Number-Entität
    participant CO as Coordinator
    participant API as TuyaOpenApi
    participant SH as Thing Shadow

    E->>CO: async_set_charge_current(id, requested)
    CO->>CO: online, Shadow-Erfolg, Alter <= 120 s, Stufen vorhanden prüfen
    CO->>CO: pick_level(requested, allowed_levels)
    CO->>CO: _charge_lock erwerben
    CO->>SH: Frische im Lock erneut prüfen
    CO->>SH: async_issue_shadow_property(x_charge_current, target)
    loop bis zu 8 Versuche, 3 s Abstand
        CO->>SH: GET Shadow
        alt Wert == target und time geändert
            CO-->>E: target (Erfolg)
        end
    end
    CO-->>E: HomeAssistantError(charge_current_unconfirmed)
```

**Hoch**, `coordinator.py:323-414` + `tests/test_charger_control.py`.

### 3.7 Kamera-HLS-Pfad

```mermaid
sequenceDiagram
    participant CAM as TuyaCamera
    participant API as TuyaOpenApi
    participant PX as TuyaStreamProxy
    participant TU as Tuya-HLS-Upstream

    CAM->>API: POST /stream/actions/allocate {type: hls}
    API-->>CAM: signierte Playlist-URL (nie geloggt)
    CAM->>PX: register(device_id, coordinator)
    CAM-->>HA: lokale stabile URL /api/tuya_project_cloud/stream/{token}/playlist.m3u8
    HA->>PX: GET Playlist
    PX->>TU: GET signierte Playlist
    PX->>PX: Segment-/Key-URIs auf lokale Ressourcen-URLs umschreiben
    PX-->>HA: umgeschriebene Playlist (Sliding Window, fortlaufende Sequence)
    HA->>PX: GET Segment/Key
    PX->>TU: GET Segment/Key
    PX->>PX: entschlüsseln, Audio entfernen, Timestamps rebasen
    PX-->>HA: MPEG-TS-Bytes
```

**Hoch**, `camera.py:371-496`, `stream_proxy.py:574-1129` + `tests/test_stream_proxy.py`.

### 3.8 WebRTC-Pfad (experimentell, Opt-in)

```mermaid
sequenceDiagram
    participant CAM as TuyaCamera
    participant WR as TuyaWebRTCManager
    participant API as TuyaOpenApi
    participant MQTT as Tuya-IPC-MQTT
    participant CAMERA as Tuya-Kamera

    CAM->>WR: async_prepare(device_id)
    WR->>API: GET /v1.0/devices/{id}/webrtc-configs
    WR->>API: POST /v1.0/iot-03/open-hub/access-config
    WR->>MQTT: CONNECT / SUBSCRIBE ipc-Topics
    HA->>WR: async_handle_offer(offer_sdp, session_id)
    WR->>MQTT: Offer (+ Candidates, Closing Candidate, Resolution) publizieren
    MQTT->>CAMERA: Offer
    CAMERA-->>MQTT: Answer / Candidates
    MQTT-->>WR: verschlüsselte IPC-Nachricht
    WR->>HA: WebRTCAnswer / WebRTCCandidate
```

**Hoch** für den Codepfad; **Mittel** für die Tuya-Zuverlässigkeit, weil die Option ausdrücklich experimentell ist und standardmäßig aus bleibt. `camera.py` deaktiviert die nativen Hooks, wenn `async_prepare` scheitert. **Hoch**, `camera.py:232-242`.

---

## 4. Konfiguration und Authentifizierung

### 4.1 Erster Config Flow

`TuyaProjectCloudConfigFlow.async_step_user` fragt genau drei Felder ab:

| Feld | Typ | Default | Validierung |
|---|---|---|---|
| `access_id` | Text, Autocomplete aus | — | getrimmt; nicht leer; keine Leerzeichen |
| `access_secret` | Passwort, Autocomplete aus | — | getrimmt; nicht leer; keine Leerzeichen |
| `region` | Select | `eu` | eine von `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

Die Validierung ruft `TuyaOpenApi.async_validate()` auf, das ein Token **und** die Geräteliste holt. Damit sind Authentifizierung und API-Berechtigung vor dem Anlegen des Entries belegt. **Hoch**, `config_flow.py:118-157`, `api.py:611-614`.

Credential-Hygiene:

- Eingefügte Werte werden getrimmt (`normalize_credentials`).
- Leere oder Leerzeichen enthaltende Werte erzeugen `credentials_format` und erreichen **nie** die Cloud.
- Das Secret-Feld ist ein maskiertes Passwort-Select.
- Tests: `test_pasted_credentials_are_trimmed_before_validation`, `test_malformed_credentials_never_reach_the_cloud`, `test_the_secret_field_is_masked`.

Die Unique ID ist die `access_id`; doppelte Entries werden abgebrochen. Der Entry-Titel ist lokalisiert, z. B. `Tuya Cloud – Europe (Central)`.

### 4.2 Reauthentifizierung

`async_step_reauth` delegiert immer an `async_step_reauth_confirm` und validiert **nie** die alten Daten, die HA hereinreichen könnte. Der Nutzer muss neue Zugangsdaten eingeben. Bei Erfolg lädt HA den Entry neu und aktualisiert die Unique ID; existiert bereits ein anderer Entry mit der neuen `access_id`, wird abgebrochen.

**Hoch**, `config_flow.py:159-225` + `tests/test_config_flow.py::test_reauth_success_updates_credentials`, `test_reauth_invalid_auth_keeps_old_data`.

### 4.3 Optionen

Optionen werden über `OptionsFlowWithReload` verwaltet: Speichern lädt den Entry neu.

| Option | Default | Bereich / Wirkung | Stufe |
|---|---|---|---|
| `scan_interval` | 30 s | 10–900 s; Status-Polling-Takt | Hoch |
| `enable_shadow` | `true` | IoT-Core-Shadow lesen; für Wallbox-Werte nötig | Hoch |
| `enable_camera` | `true` | Kamera-Entitäten anlegen | Hoch |
| `enable_webrtc` | `false` | Experimentelle native WebRTC-Signalisierung | Hoch |
| `enable_charge_control` | `true` | Ladestrom-Sollwert/Ziel/Mittelung anlegen | Hoch |
| `use_entity_categories` | `false` | Config-/Diagnose-Entitäten in HA-Kategorien verschieben | Hoch |
| `normalize_units` | `false` | Bekannte Tuya-Einheiten/-Device-Classes normalisieren | Hoch |

Das Deaktivieren einer Plattform macht ihre Entitäten unavailable; es löscht sie nicht und ändert keine Entity-IDs. **Hoch**, Options-Beschreibung in `strings.json` und `config_flow.py:236-282`.

### 4.4 Identität und Device-Registry

- Device-Identifier verwenden nur die eigene Domain dieser Integration (`tuya_project_cloud`, Geräte-ID). Die Integration darf keine Device-Einträge der offiziellen Tuya- oder Xtend-Tuya-Integration übernehmen oder überschreiben. **Hoch**, `entity.py`, `tests/test_entities.py::test_device_info_uses_only_own_identifier`.
- Registry-Felder folgen der offiziellen Integration: Produktname → `model`, Produkt-ID → `model_id`, Kategorie als lokalisierte Beschreibung. **Hoch**, `entity.py:18-60`, `device_description.py`.
- Entitätsnamen nutzen `_attr_has_entity_name = True` und wiederholen den Gerätenamen nicht. **Hoch**, `tests/test_entities.py::test_main_entities_do_not_duplicate_device_name`.

---

## 5. Tuya-OpenAPI-Client

Dieser Abschnitt ist in `api.py` implementiert und – soweit nicht anders vermerkt – durch `tests/test_api.py` abgedeckt.

### 5.1 Request-Signatur

Tuya's kanonische Signatur wird exakt nachgebildet:

```text
body_hash = SHA256(body)                       # leerer Body → SHA256("")
string_to_sign = METHOD + "\n" + body_hash + "\n\n" + path
material = access_id + token? + timestamp + nonce + string_to_sign
sign = HMAC_SHA256(access_secret, material).hexdigest().upper()
```

- `timestamp` ist Millisekunden seit Epoch als String.
- `nonce` ist eine zufällige UUID4-Hex-Zeichenkette.
- Header: `client_id`, `sign`, `sign_method: HMAC-SHA256`, `t`, `nonce`, optional `access_token`, optional `Content-Type: application/json`.
- JSON-Bodies werden kompakt mit `ensure_ascii=False` serialisiert.

**Hoch**, `api.py:162-223` + `test_sign_matches_canonical_form`, `test_sign_with_token_includes_token`.

> **Kompatibilitätshinweis:** Der Empty-Body-Hash ist der SHA-256 eines leeren Byte-Strings (`e3b0c442…b855`). Jede Änderung der Body-Serialisierung muss exakt diesen Wert erhalten.

### 5.2 Token-Lebenszyklus

| Schritt | Verhalten | Stufe |
|---|---|---|
| Initiales Token | `GET /v1.0/token?grant_type=1`, unauthentifiziert | Hoch |
| Gespeicherte Felder | `access_token`, `refresh_token`, `uid`, `expires_at` | Hoch |
| Ablaufschutz | Token gilt nur, solange `now < expires_at - 60 s` | Hoch |
| Mindestlebensdauer | `expires_at = now + max(expire_time, 90)` | Hoch |
| Refresh | `GET /v1.0/token/{refresh_token}` (URL-kodiert), rotiert beide Tokens | Hoch |
| Single-Flight | Refresh und initialer Fetch sind durch `_token_lock` geschützt | Hoch |
| 401/403 | Token löschen, einmal refreshen, einmal wiederholen, sonst Auth-Fehler | Hoch |
| errno 1010/1011 | gleicher Pfad wie HTTP 401/403 | Hoch |
| errno 1004/1005 oder `"sign invalid"` | Authentifizierungsfehler, kein Retry | Hoch |

Tests: `test_get_token_and_cache`, `test_short_token_lifetime_is_clamped`, `test_concurrent_requests_share_one_token_refresh`, `test_refresh_token_stores_rotated_token`, `test_expired_token_response_uses_refresh_once`.

Die `uid` aus der Token-Antwort wird für den IPC-MQTT-Hub und den User-Stream-Fallback benötigt. Sie wird nie geloggt.

### 5.3 Endpunkt-Katalog

Alle Endpunkte nutzen die Regions-Basis-URL aus `const.REGIONS`. „Auth“ bedeutet Projekt-Access-Token, sofern nicht anders angegeben.

| ID | Methode | Pfad | Auth | Zweck |
|---|---|---|---|---|
| T0 | GET | `/v1.0/token?grant_type=1` | nein | Projekt-Token |
| T1 | GET | `/v1.0/token/{refresh_token}` | nein | Token rotieren |
| D1 | GET | `/v1.0/iot-01/associated-users/devices?size=100[&last_row_key=…]` | ja | primäre Discovery |
| D2 | GET | `/v1.0/devices?page_no={n}&page_size=100` | ja | direkter Projekt-Fallback |
| S1 | GET | `/v1.0/devices/{device_id}/status` | ja | DPS-Status |
| S2 | GET | `/v1.0/devices/{device_id}/functions` | ja | schreibbare Functions |
| S3 | GET | `/v1.0/devices/{device_id}/specifications` | ja | vollständige DPS-Spec |
| C1 | POST | `/v1.0/devices/{device_id}/commands` | ja | DPS-Kommando |
| H1 | GET | `/v2.0/cloud/thing/{device_id}/shadow/properties` | ja | Thing Shadow |
| H2 | POST | `/v2.0/cloud/thing/{device_id}/shadow/properties/issue` | ja | Shadow-Schreiben |
| V1 | POST | `/v1.0/devices/{device_id}/stream/actions/allocate` | ja | Stream-Allokation |
| V2 | POST | `/v1.0/users/{uid}/devices/{device_id}/stream/actions/allocate` | ja | Fallback-Allokation |
| W1 | GET | `/v1.0/devices/{device_id}/webrtc-configs` | ja | WebRTC-Config |
| M1 | POST | `/v1.0/iot-03/open-hub/access-config` | ja | IPC-MQTT-Hub |

### 5.4 Endpunkt-Verträge

#### 5.4.1 Discovery — D1 (primär)

- Request: `size=100`; optional `last_row_key`-Cursor, URL-kodiert.
- Akzeptierte Antwortform: `result.devices[]` **oder** `result.list[]`.
- Pagination: bis zu 20 Seiten; stoppt, wenn `has_more` nicht truthy ist, kein Cursor zurückkommt oder der Cursor sich wiederholt. Ist die Grenze erreicht, obwohl weitere Seiten gemeldet werden, wird eine feste Warnung protokolliert; Cursor und IDs werden nie protokolliert (0.4.40, `test_associated_pagination_cap_is_logged`).
- Fehler dieses Endpunkts werden gemerkt, brechen die Discovery aber nicht ab, wenn der Fallback Geräte liefern kann.

**Hoch**, `api.py:377-410`, `test_device_pagination`, `test_device_pagination_accepts_list_and_devices`.

#### 5.4.2 Discovery — D2 (Fallback)

- Wird genutzt, wenn D1 **keine Geräte** geliefert hat (nicht schon, wenn D1 eine Exception warf).
- Request: `page_no` von 1 bis 20, `page_size=100`.
- Akzeptierte Antwortform: `result.list[]` **oder** `result.devices[]`.
- Stoppt bei `has_more` false; ist `total` ein Integer und `page * 100 < total`, wird weitergeblättert. Dieselbe 20-Seiten-Grenze gilt; beim Erreichen wird eine feste Warnung protokolliert (0.4.40, `test_project_pagination_cap_is_logged`).
- Ergebnisse werden nach `id` dedupliziert (letztes Vorkommen gewinnt).
- Scheitern beide Pfade, wird zuerst der Projekt-Fehler geworfen, dann der Associated-Fehler.

**Hoch**, `api.py:412-451`, `test_project_device_fallback_on_empty_associated_list`, `test_project_device_fallback_deduplicates_ids`.

#### 5.4.3 Status — S1

- Antwort: `result[]` aus `{code, value}` → Dict `code → value`.
- Fehlerhafte Einträge ohne `code` werden ignoriert.
- Fehlt `result`, ist die Liste leer. Ein `null`- oder Nicht-Listen-`result` löst `TuyaApiError` („… response is malformed“) aus, sodass nur dieses Gerät veraltet wird (0.4.40, `test_malformed_payload_is_an_api_error`).
- Nicht unterstützter Endpunkt → `TuyaUnsupportedError` (errno 2003/2009), wird als „nur Shadow“ behandelt.

**Hoch**, `api.py:453-462`, `test_status_mapping`, `test_unsupported_endpoint_error`.

#### 5.4.4 Functions und Specifications — S2/S3

- `functions`: `result.functions[]` → `TuyaFunction(code, type, values)`.
- `specifications`: verschmilzt `result.functions[]` und `result.status[]`; Status-Einträge erhalten `is_status_spec=True`.
- `values` kann als Dict **oder** als JSON-kodierter String kommen; beides wird normalisiert.
- Nur `.values.range`-Listen gelten als Enum-Optionen.
- Eine `null`-Liste ist leer; ein Nicht-Listen-Wert für `functions` oder `status` löst `TuyaApiError` („malformed“, 0.4.40) aus.

**Hoch**, `api.py:464-495`, `test_functions_mapping`, `test_functions_normalize_string_values`, `tests/test_select.py::test_enum_options_accept_lists_and_json_text`.

#### 5.4.5 Kommandos — C1

- Request-Body: `{"commands": [{"code": code, "value": value}]}`.
- HTTP-Erfolg ist notwendig, aber nicht hinreichend: Aufrufer müssen auffrischen und – wo Sicherheit zählt – den Zustand bestätigen.
- errno 1106 → `TuyaAuthorizationError`, sichtbar als Repair und lokalisierter Validierungsfehler.
- 2003/2009 → `TuyaUnsupportedError`.

**Hoch**, `api.py:497-502`, `test_send_command`, `test_authorization_error`.

#### 5.4.6 Thing Shadow — H1/H2

- H1-Antwort: `result.properties[]` aus `{code, value, dp_id, time}` → `TuyaShadowProperty`.
- Eine `null`-Liste `properties` ist leer; ein Nicht-Listen-Wert löst `TuyaApiError` („malformed“, 0.4.40) aus.
- H2-Body: `{"properties": "<kompakter JSON-String aus {code: value}>"}`. Tuya erwartet den inneren Wert als **String**, nicht als Objekt.
- Ein erfolgreicher H2-Aufruf bedeutet nur, dass die Cloud die Anfrage akzeptiert hat; das Gerät kann sie noch ablehnen oder verzögern. Deshalb liest der Ladepfad den Shadow zurück.

**Hoch**, `api.py:504-537` + `tests/test_charger_control.py::test_write_is_confirmed_by_readback_and_touches_only_the_setpoint`.

#### 5.4.7 Stream-Allokation — V1/V2

- Request-Body: `{"type": "hls"}` oder `{"type": "rtsp"}`.
- Antwort: `result.url`, eine kurzlebige signierte URL.
- V1 wird immer zuerst versucht.
- V2 wird **nur** versucht, wenn V1 mit `TuyaUnsupportedError` oder einem API-Fehler mit `code == 404` scheitert **und** eine UID vorhanden ist.
- Generische API-Fehler lösen keinen Fallback aus; das verhindert, dass Berechtigungsfehler gegen einen zweiten Endpunkt wiederholt werden.

**Hoch**, `api.py:539-576`, `test_stream_allocation`, `test_stream_allocation_user_fallback_once`, `test_stream_fallback_requires_uid`, `test_stream_fallback_not_used_for_generic_api_error`.

#### 5.4.8 WebRTC-Config — W1

- `GET /v1.0/devices/{device_id}/webrtc-configs` → `result`-Dict.
- Der Client prüft, dass `auth` und `moto_id` nicht-leere Strings sind.
- Cache: `WEBRTC_CONFIG_TTL = 300 s` im `TuyaWebRTCManager`.
- Die ICE-Server-Liste wird dem Frontend angeboten; das Auth-Token nicht.

**Hoch**, `api.py:602-609`, `webrtc.py:247-328`, `tests/test_webrtc.py::test_prepare_fetches_config_once`, `test_client_configuration_contains_cloud_ice_servers`.

#### 5.4.9 IPC-MQTT-Hub — M1

- Request-Body:
  - `uid`
  - `link_id = "tuya-iot-app-sdk-python." + uuid1()`
  - `link_type = "mqtt"`
  - `topics = "ipc"`
  - `msg_encrypted_version = "2.0"`
- Antwort: `result`-Dict mit Broker-Zugangsdaten und Ablauf.
- Das Link-ID-Präfix ist bewusst gewählt: Tuya routet IPC-Downlink-Nachrichten nur an Hubs mit diesem SDK-Präfix.
- Die Config wird mit einer begrenzten, aus dem Server-Ablauf abgeleiteten TTL gecacht.

**Hoch**, `api.py:583-600`, `webrtc.py:67-84`, `tests/test_api.py::test_mqtt_config_uses_project_token_and_topic`, `tests/test_webrtc.py::test_mqtt_config_ttl_uses_server_expiry_with_bounds`.

### 5.5 Fehlermodell und Codetabelle

Ausnahmehierarchie:

```text
TuyaApiError
├── TuyaAuthenticationError       (Zugangsdaten, Signatur, Token)
├── TuyaAuthorizationError        (Projekt/API/Kommando nicht berechtigt; trägt errno)
├── TuyaUnsupportedError          (Legacy-Endpunkt nicht verfügbar; trägt errno)
└── TuyaConnectionError           (Netz, Timeout, 429/5xx; optional retry_after)
```

| Code | Bedeutung | Behandlung | Stufe |
|---|---|---|---|
| HTTP 401/403 | Request abgelehnt | Token löschen, ein Refresh + Retry, sonst Auth-Fehler | Hoch |
| HTTP 429 | Rate Limit | `Retry-After` beachten (0–60 s begrenzt), einmal wiederholen | Hoch |
| HTTP 5xx | Serverfehler | einmal wiederholen, dann `TuyaConnectionError` | Hoch |
| HTTP 4xx (sonst) | Client-Fehler | `TuyaApiError(code=status)` | Hoch |
| 1004/1005 | Signaturfehler | `TuyaAuthenticationError` | Hoch |
| 1010 | Token ungültig | einmal Refresh, dann Auth-Fehler | Hoch |
| 1011 | Access Token abgelaufen | einmal Refresh, dann Auth-Fehler | Hoch |
| 1106 | Permission denied | `TuyaAuthorizationError` → Repair | Hoch |
| 2003 | Function not supported | `TuyaUnsupportedError` (bei IoT-Core-only erwartet) | Hoch |
| 2009 | Device not supported | `TuyaUnsupportedError` | Hoch |
| 28841105 | API not authorized | `TuyaAuthorizationError` → Repair | Hoch |
| `"sign invalid"` | Signaturtext | `TuyaAuthenticationError` | Hoch |

### 5.6 Retry, Rate Limits und Timeouts

- Jeder Request hat ein **20-s-Gesamtzeitlimit**. **Hoch**, `api.py:231`.
- Netz-/Timeout-/OS-Fehler werden `TuyaConnectionError`; ungültiges JSON wird `TuyaApiError`.
- **429** wird genau einmal wiederholt; die Verzögerung ist der geparste `Retry-After`-Wert, auf 0–60 s begrenzt. **Hoch**, `api.py:256-271`, `_retry_after`.
- **5xx** wird genau einmal ohne Verzögerung wiederholt. **Hoch**, `api.py:272-283`.
- **401/403 und 1010/1011** werden genau einmal nach einem Token-Refresh wiederholt.
- Es gibt **keinen allgemeinen exponentiellen Backoff** im API-Client. Backoff existiert nur im `ChargeController` bei wiederholten Ladestrom-Schreibfehlern (60 s, Verdopplung, Deckel 300 s).
- Im Repository stehen **keine veröffentlichten Tuya-Quotenzahlen**. Die Integration setzt dokumentiertes OpenAPI-Verhalten voraus und reagiert auf 429. Jede Aussage über ein konkretes Requests-per-Minute-Limit wäre **Niedrig** und wird bewusst weggelassen.

### 5.7 Discovery-Semantik und Fehlerisolierung

- Associated-User-Discovery ist primär; der direkte Projekt-Endpunkt ist ein **additiver Fallback**, kein Ersatz.
- Eine leere Associated-Liste gilt als „Fallback nutzen“, nicht als „keine Geräte“.
- Ein Teilfehler verwirft kein Gerät: Es bleibt mit `last_update_success = False` erhalten und wird auf Entitätenebene unavailable.
- Eine leere Geräteliste ist ein gültiges Ergebnis. Ein erfolgreicher Poll mit null Geräten erzeugt das Issue `region_mismatch` (`repairs.async_update_issues`, `device_count == 0`); ein Poll mit Geräten entfernt es. Siehe §7.3 und §18.

**Hoch** für die ersten drei Punkte; **Hoch** für den letzten (der Code zeigt nur die vier in `repairs.py` erzeugten Issue-Typen).

---

## 6. Datenmodell

### 6.1 Kerndataclasses

```python
TuyaFunction(code, type, values, is_status_spec=False)
TuyaShadowProperty(code, value, dp_id, time)
TuyaDevice(
    id,
    name,
    category,
    product_id,
    product_name="",
    online=False,
    last_update_success=True,
    uid="",
    owner_id="",
    status={},
    functions={},
    specifications={},
    shadow={},
    shadow_last_update_success=True,
)
```

`TuyaDevice` ist mutabel und wird über Polls hinweg wiederverwendet. Statische Metadaten werden in `_known` gecacht; Status und Shadow werden beim Refresh ersetzt. **Hoch**, `api.py:99-136`, `coordinator.py:103`, `coordinator.py:152-182`.

### 6.2 Coordinator-Daten

`TuyaProjectCloudCoordinator.data` ist `dict[device_id, TuyaDevice]`. Plattformen lesen über `CoordinatorEntity` daraus. Die Shadow-Frische wird separat in `_last_shadow_refresh[device_id] = time.monotonic()` geführt und als `shadow_age(device_id)` angeboten.

### 6.3 Shadow-Sensor-Modell

`ShadowSensorDescription` ergänzt:

| Feld | Bedeutung |
|---|---|
| `code` | Shadow-Property-Code |
| `json_path` | Pfad in eine JSON-wertige Property |
| `scale` | Multiplikator für numerische Werte |
| `value_map` | optionales Raw-→-normalisiert-Mapping |

`shadow_value()` extrahiert und normalisiert Werte; `shadow_firmware()` liest das Firmware-Feld für `DeviceInfo`. **Hoch**, `shadow.py:34-42`, `shadow.py:160-260`, `tests/test_entities.py::test_shadow_sensors`.

### 6.4 Speicherung und Persistenz

Die Integration speichert **keine Datenbank und keine Dateien**. Zustand lebt im Speicher und in HAs Config-/Entity-/Device-Registries. Ladestrom-Ziel und Mittelungszustand nutzen `RestoreNumber` / `RestoreEntity`, werden also vom HA-Restore-State-Helfer persistiert. **Hoch**, `number.py:225-260`, `switch.py:110-137`.

---

## 7. Coordinator, Frische und Repairs

### 7.1 Polling-Takt

| Daten | Takt | Bedingung | Stufe |
|---|---|---|---|
| Geräteliste + Status | `scan_interval` (Default 30 s) | immer | Hoch |
| Functions | einmal pro Gerät | bis nicht leer | Hoch |
| Specifications | einmal pro Gerät | bis nicht leer | Hoch |
| Shadow | höchstens alle 60 s | `enable_shadow`, online | Hoch |
| Ladetick | alle 15 s | Mittelung pro Gerät aktiv | Hoch |

`SHADOW_REFRESH_INTERVAL = 60` und das Ladestrom-Frischefenster `CHARGE_SHADOW_STALE_AFTER = 120.0` sind bewusst unabhängig: Der Controller toleriert einen verpassten Shadow-Refresh, bevor er die Arbeit verweigert. **Hoch**, `const.py:38-40`, `coordinator.py:334-342`.

### 7.2 Verfügbarkeit

Entitäten sind grundsätzlich nur verfügbar, wenn der Coordinator erfolgreich war **und** das Gerät online ist und `last_update_success` true ist. Shadow-gestützte Entitäten benötigen zusätzlich einen erfolgreichen, frischen Shadow-Read. Ladestrom-Entitäten verlangen `age <= 120 s` und gültige Stufen. **Hoch**, `entity.py`, `number.py:174-186`, `tests/test_entities.py::test_stale_device_is_unavailable`, `test_shadow_sensors_unavailable_without_fresh_shadow`.

### 7.3 Repairs

Vier Issue-Typen existieren (`const.py:120-124`, `repairs.py`):

| Issue | Auslöser | Gelöscht, wenn |
|---|---|---|
| `api_not_authorized` | Status-/Function-Aufruf liefert errno 28841105 | nächster Poll ohne diesen Fehler |
| `iot_core_not_authorized` | Shadow-Aufruf liefert errno 28841105 | nächster Poll ohne diesen Fehler |
| `command_not_authorized` | Kommando liefert errno 1106 | erfolgreiches Kommando |
| `region_mismatch` | erfolgreicher Poll liefert null Geräte | nächster Poll mit mindestens einem Gerät |

Issues werden nur angelegt/gelöscht, wenn sich das Tupel `(api_denied, iot_denied, device_count)` ändert; das vermeidet Registry-Churn. **Hoch**, `coordinator.py:280-289`, `tests/test_coordinator.py::test_issues_are_written_only_on_state_change`.

`async_create_fix_flow` ist absichtlich informativ und liefert keinen Flow. **Hoch**, `repairs.py:17-23`, `tests/test_repairs.py::test_fix_flow_is_informational`.

### 7.4 Device-Registry-Bereinigung

`async_cleanup_device_registry` löst Registry-Geräte aus dem eigenen Config Entry, wenn sie:

1. zu diesem Config Entry gehören,
2. den eigenen Identifier der Integration tragen,
3. in einem **erfolgreichen, nicht leeren** Coordinator-Ergebnis nicht mehr vorkommen.

Die Implementierung verwendet `async_update_device(..., remove_config_entry_id=entry.entry_id)`. Gemeinsame Geräte behalten daher andere Config-Entry-Zuordnungen; Geräte der offiziellen Tuya- oder Xtend-Tuya-Integration werden nie angefasst. Beim Setup entfernt `async_migrate_legacy_device_identifiers()` ausschließlich passende Legacy-Identifier `(tuya, Geräte-ID)` und erhält alle fremden Config-Entry-Zuordnungen. **Hoch**, `__init__.py:99-125`, `tests/test_init.py::test_registry_cleanup_is_conservative`.

---

## 8. Entitätenmodell

### 8.1 Plattformmatrix

| Plattform | Parallel Updates | Entitätsquellen | Besondere Regeln |
|---|---:|---|---|
| `switch` | 1 | DPS-Schaltercodes; Ladestrom-Mittelung | schließt Light-Codes aus; `sd_format` standardmäßig deaktiviert; Kategorien opt-in |
| `binary_sensor` | 0 | Boolean-DPS-Statuscodes | additiv, rein lesend |
| `sensor` | — | DPS-Sensorcodes, Gerätetyp-Sensor, interpretierte Sensoren, Shadow-Sensoren | DPS-Codes standardmäßig diagnostisch |
| `number` | — | DPS-Integer-Zahlen mit gültigen Ranges; Ladestrom-Sollwert/Ziel | Spec-gesteuerte Min/Max/Step |
| `select` | 1 | Zwei-Optionen-Enum-Specs | nur angebotene Optionen schreibbar |
| `light` | 1 | `LIGHT_CODES` | Helligkeit/Farbtemperatur, wo spezifiziert |
| `fan` | 1 | eindeutige Fan-Specs | keine doppelten Control-Codes |
| `climate` | 1 | verifizierte Enum-Specs | Modi/Presets/Fan-Modi nur aus echten Enums |
| `cover` | 1 | Cover-Control-Codes | Positionsunterstützung |
| `camera` | 0 | Kamera-Kategorien oder Stream-/Statuscodes | RTSP-/HLS-Auswahl, Proxy, WebRTC-Opt-in |

`PARALLEL_UPDATES` ist auf jeder Plattform deklariert und wird von `tests/test_entities.py::test_all_platforms_declare_parallel_updates` geprüft.

### 8.2 Basis-Entität und Device Info

`TuyaProjectCloudEntity` liefert:

- Coordinator-Bindung und Verfügbarkeit,
- `unique_id` aus Device-ID + Code,
- `DeviceInfo` nur mit dem eigenen Identifier der Integration,
- DPS-Lese-/Schreibhelfer, die Schreibvorgänge über `coordinator.async_send_command` leiten.

`TuyaShadowEntity` liefert Shadow-Wertextraktion und frischheitsabhängige Verfügbarkeit.

**Hoch**, `entity.py`.

### 8.3 DPS-Mapping

`dps.py` mappt verifizierte Codes auf Translation-Keys. Repräsentative Zuordnungen:

| Code-Gruppe | Beispiele | Entität |
|---|---|---|
| Sensoren | `battery`, `humidity`, `pm25`, `co2`, `temperature`, `cur_power`, `add_ele`, `voltage`, `current`, `signal` | sensor |
| Schalter | `switch`, `switch_1`, `onoff`, `enable`, `child_lock`, `basic_*`, `motion_*`, `ptz_*` | switch |
| Zahlen | `countdown_1`, `basic_device_volume`, `volume`, `wireless_lowpower` | number |
| Lichter | `switch_led`, `led_switch`, `light`, `switch_light` | light |
| Steuerungen | `control`, `control_2`, `switch` | fan/climate/cover je nach Spec |

Integer-Ranges werden nur aus einer validierten Specification übernommen, in der `min < max` und `step > 0` gilt. **Hoch**, `dps.py:49-66`, `tests/test_entities.py::test_range_normalization_is_spec_only`.

### 8.4 Interpretation und Einheiten

`interpret.py` skaliert nur Codes, deren Integer-Semantik gegen die offizielle Tuya-Integration verifiziert wurde. Die Interpretation wird beim Entity-Setup eingefroren, damit spätere Spec-Änderungen Metadaten und Werte nicht auseinanderlaufen lassen.

- Unbekannte oder Kalibrierungscodes bleiben roh.
- Ungültige Skalen behalten die Rohmetadaten.
- Erweiterte Interpretationen sind opt-in und einheitensicher.

**Hoch**, `interpret.py`, `tests/test_interpretation.py`.

`normalize_units` kanonisiert optional Tuya-Einheitenaliase (`c` → `°C`, `kw` → `kW`, `ug/m3` → `µg/m³`, …). Standardmäßig aus, weil es angezeigte Werte ändert. **Hoch**, `utils.py:55-87`, `tests/test_utils.py::test_normalize_unit_maps_common_tuya_aliases`.

### 8.5 Shadow-Sensoren

`CHARGER_SHADOW_SENSORS` enthält 32 Descriptions. Sie erscheinen nur, wenn das Gerät die zugrunde liegende Property oder das JSON-Feld tatsächlich meldet. Gruppen:

| Gruppe | Keys |
|---|---|
| Zustand | `work_state`, `work_state_debug`, `charge_mode`, `plug_and_charge`, `nfc_authorization`, `earth_free_option`, `earthing_action`, `product_variant` |
| Elektrisch | `voltage_l1..3`, `current_l1..3`, `power`, `phase_power_l1..3`, `cp_voltage`, `temperature` |
| Energie | `energy_session`, `energy_total`, `last_session_energy`, `last_session_duration`, `session_duration` |
| Konfiguration/Diagnose | `charge_current`, `max_current_cfg`, `firmware`, `rcd_type`, `heartbeat`, `last_session_start`, `last_alarm`, `last_alarm_time` |

Skalierungsbeispiele: `x_metrics` L1/L2/L3 Spannung ×0,1, Strom ×0,1, Leistung ×0,1, Session-Energie ×0,1; `x_charger_info.e` ×0,1. Enum-Werte werden auf übersetzte Zustände gemappt (`WORK_STATE_LABELS`, `DEBUG_STATES`, `ON_OFF_MAP`). **Hoch**, `shadow.py:44-260`, `tests/test_entities.py::test_extended_shadow_sensors_are_additive`.

### 8.6 Additive Discovery

`DynamicEntityAdder` führt eine Menge von Unique IDs und registriert einen Coordinator-Listener. Neue Geräte oder neu eintreffende Shadow-Daten können Entitäten hinzufügen, **ohne** bestehende Unique IDs zu berühren. **Hoch**, `discovery.py`, `tests/test_entities.py::test_platforms_add_devices_discovered_later`, `test_shadow_sensors_appear_when_shadow_arrives`.

---

## 9. Ladestromsteuerung

### 9.1 Erlaubte Stufen und Installationslimit

Der `dé EV Charger` meldet:

- `x_adjust_current` — rein lesende Liste erlaubter Stufen, z. B. `[6, 8, 10, 13, 16]`;
- `x_max_current_cfg` — Installationslimit;
- `x_charge_current` — der schreibbare Sollwert.

`allowed_levels()` parst die Liste, sortiert sie und begrenzt sie durch das Installationslimit. `pick_level()` rundet eine Anfrage **ab** auf eine erlaubte Stufe und überschreitet die Anfrage nie. Ein Wert unterhalb der niedrigsten Stufe wird vor jedem Schreiben abgelehnt.

**Hoch**, `charger_control.py`, `tests/test_charger_control.py::test_levels_are_parsed_sorted_and_capped_by_the_installation_limit`, `test_requests_round_down_and_never_exceed_the_request`.

### 9.2 Invarianten des Schreibpfads

`coordinator.async_set_charge_current` erzwingt in dieser Reihenfolge:

1. Gerät existiert, ist online, Shadow-Read erfolgreich, Shadow-Alter ≤ 120 s, Ladestromsteuerung unterstützt;
2. angefragter Wert wird auf eine erlaubte Stufe abgebildet (sonst `ServiceValidationError`);
3. ein coordinatorweiter Lock serialisiert Schreibvorgänge;
4. die Frische wird **innerhalb** des Locks erneut geprüft;
5. entspricht der aktuelle Sollwert bereits dem Ziel, wird nichts geschrieben;
6. nur `x_charge_current` wird geschrieben;
7. die Bestätigung erfolgt durch Shadow-Polling, bis zu 8-mal im Abstand von 3 s;
8. bestätigt wird nur, wenn Wert **und** Shadow-`time` sich geändert haben, damit ein veraltetes Echo nicht als Erfolg zählt;
9. andernfalls wird `charge_current_unconfirmed` geworfen.

**Hoch**, `coordinator.py:323-414`, `tests/test_charger_control.py` (alle Fälle).

### 9.3 Mittelungscontroller (Dither)

Zweck: Die Wallbox akzeptiert nur grobe Stufen. Abrunden verschenkt verfügbare Leistung. `ChargeDither` wechselt zwischen den beiden Nachbarstufen, sodass der zeitgewichtete Mittelwert dem feinen Ziel folgt. Es ist ein Fehlerdiffusions-(Sigma-Delta-)Verfahren in Ampere.

| Parameter | Wert | Bedeutung |
|---|---:|---|
| `DITHER_TICK` | 15 s | Controller-Schritt |
| `DITHER_MIN_DWELL` | 90 s | Mindestzeit zwischen Aufwärtswechseln |
| `DITHER_HYSTERESIS` | 0,15 A | Totband nahe einer Stufe |
| Stale-Schwelle | 120 s | Halten bei veraltetem Shadow |
| Backoff | 60 s × 2^(n−1), max. 300 s | nach fehlgeschlagenen Writes |

Regeln:

- Kein Credit wird akkumuliert, solange nicht geladen wird (`x_work_state == 300` bedeutet Laden).
- **Abwärts**wechsel ist sofort erlaubt, wenn das Ziel unter die aktuelle Stufe gesenkt wurde.
- Credit ist auf `span × min_dwell × 1.5` begrenzt.
- Dwell gilt für Aufwärtswechsel; `_guarded()` hält sonst.
- Der einzige Write ist `coordinator.async_set_charge_current`.
- Fehler führen zu Backoff und halten die letzte bestätigte Stufe.
- Ein belegter Charge-Lock überspringt den Tick.

**Hoch**, `charge_controller.py`, `tests/test_charge_controller.py`.

### 9.4 Ladestrom-Entitäten

| Entität | Unique-ID-Suffix | Verhalten |
|---|---|---|
| Ladestrom (Sollwert) | `_shadow_charge_current_control` | schreibt eine Stufe, per Readback bestätigt; Attribute zeigen `allowed_levels` |
| Ladestrom-Ziel | `_shadow_charge_current_target` | Feinziel; ohne Mittelung abrunden und einmal schreiben; mit Mittelung nur speichern |
| Ladestrom-Mittelung | `_shadow_charge_averaging` | aktiviert/deaktiviert Dithering; stellt Zustand wieder her, schreibt beim Start aber nie |

Alle drei sind additiv und werden nur angelegt, wenn das Gerät Ladestromsteuerung unterstützt und die Option aktiv ist. **Hoch**, `number.py:138-307`, `switch.py:110-160`, `tests/test_charge_controller.py::test_averaging_switch_is_additive_and_defaults_to_off`.

---

## 10. Kamera-Subsystem

### 10.1 Transportauswahl

`_prefers_hls(device)` liefert nur bei **gemeldetem** Low-Power-Zustand true:

- Ist `wireless_lowpower` vorhanden, entscheidet dessen expliziter Wert (`False` gewinnt);
- andernfalls müssen `wireless_awake` **und** `wireless_powermode` vorhanden sein.

Reine Capability-Präsenz genügt **nicht**. Das ist eine bewusste Korrektur, nachdem netzbetriebene Pan-Tilt-Kameras fälschlich auf einen schwarzen 1080p-HLS-Mainstream geroutet wurden. **Hoch**, `camera.py:355-369`, `tests/test_camera.py::test_low_power_function_codes_do_not_select_hls_proxy`, `test_single_power_code_keeps_rtsp_for_still_images`.

Pfadentscheidung:

| Gerät | Bevorzugt | Alternative | Standbild |
|---|---|---|---|
| Netzbetriebene Kamera | RTSP | HLS | frische direkte Allokation |
| Batteriekamera | HLS über Proxy | RTSP | frische direkte Allokation |
| Kamera, bei der beide Allokationen scheitern | lokale Proxy-URL, falls registriert | — | `None` |

**Hoch**, `camera.py:393-420`.

### 10.2 Direktes RTSP und Erneuerung

- Die beobachtete RTSP-Allokation läuft nach etwa fünf Minuten ab; die Integration erneuert proaktiv nach **240 s**. **Hoch**, `camera.py:74-77`.
- Eine fehlgeschlagene Quelle wird höchstens einmal pro **10 s** erneuert. **Hoch**, `camera.py:70-72`.
- HAs `Stream.stop()` ist auf **2 s** begrenzt, damit ein hängender Worker HAs Stream-Lock nicht blockiert. **Hoch**, `camera.py:79-83`, `tests/test_camera.py::test_blocked_stream_stop_cannot_stall_a_new_stream`.
- `preload_stream` wird pro Kamera aktiviert, um HAs blockierenden Stop-Pfad zu vermeiden. **Hoch**, `camera.py:180-195`, `test_camera_enables_stream_preload_when_added`.

### 10.3 HLS-Proxy

Lokale Route: `/api/tuya_project_cloud/stream/{token}/…`.

Eigenschaften:

| Eigenschaft | Wert | Stufe |
|---|---|---|
| Allocation-TTL | 30 s | Hoch |
| Resource-URL-TTL | 600 s | Hoch |
| Body-Cache-TTL | 60 s | Hoch |
| Fehler-Cooldown | 10 s | Hoch |
| Fetch-Timeout | 15 s | Hoch |
| Max. Redirects | 3 | Hoch |
| Max. Playlist | 2 MiB | Hoch |
| Max. Key | 4 KiB | Hoch |
| Max. Segment | 32 MiB | Hoch |
| Sliding Window | 4 Segmente | Hoch |
| Stale-Playlist-Timeout | 2 s | Hoch |

Sicherheits- und Korrektheitsregeln:

- Nur `http`/`https`-URLs öffentlicher Hosts werden geholt. `localhost`, `.local`, `.internal`, `.lan`, `.home.arpa`, numerische/hexadezimale IPv4-Kurzformen, private/Loopback-/Link-Local-/reservierte IPs und IPv4-gemappte IPv6 werden verweigert. **Hoch**, `stream_proxy.py:94-121`, `tests/test_proxy_security.py`.
- Redirects werden manuell verfolgt, jeder Hop erneut geprüft. **Hoch**.
- Bodies werden mit harten Größenlimits gelesen. **Hoch**.
- Upstream-URLs und Keys werden nie geloggt. **Hoch**, `tests/test_stream_proxy.py::test_proxy_never_logs_upstream_urls_or_keys`.
- Antworten tragen `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. **Hoch**, `tests/test_proxy_security.py::test_all_proxy_responses_carry_security_headers`.
- Tokens sind undurchsichtig und pro Gerät über Reloads hinweg stabil, damit ein laufender Worker eine gültige URL behält. **Hoch**, `stream_proxy.py:282-300`, `tests/test_stream_proxy.py::test_register_reuses_token_after_reload`.

### 10.4 MPEG-TS-Verarbeitung (`hls_ts.py`)

Der Proxy leitet nicht nur Bytes weiter:

- **AES-CBC-Entschlüsselung/-Verschlüsselung** für verschlüsselte Segmente, inklusive partieller Blockenden.
- **Audio-Entfernung** durch PMT-Umschreibung und Nullung der Audiopakete, mit CRC-Behandlung für Tuya's teils fehlerhafte Sections.
- **Timestamp-Rebasing**, damit aufeinanderfolgende Tuya-Allokationen für FFmpeg eine kontinuierliche DTS-Zeitachse bilden.
- **PCR- und 33-Bit-Wraparound**-Behandlung.
- **Video-Config-Fingerprinting**, um ein einzelnes Mainstream-Fragment nicht festzunageln.

**Hoch**, `hls_ts.py`, `tests/test_hls_ts.py` (21 Tests), `tests/test_stream_proxy.py` (viele Rebase-/Format-Fälle).

### 10.5 WebRTC

- Standardmäßig aus (`DEFAULT_ENABLE_WEBRTC = False`).
- `async_prepare` holt die Kamera-Config, validiert `auth`/`moto_id` und verbindet den IPC-MQTT-Hub.
- Scheitert die Vorbereitung, deaktiviert die Kamera die nativen Hooks; HAs normaler Provider-/HLS-Fallback bleibt verfügbar. **Hoch**, `camera.py:232-242`, `tests/test_camera.py::test_webrtc_prepare_failure_delegates_to_ha_provider`.
- Offers werden von Candidates und Extmap befreit; Candidates werden als vollständige SDP-Zeilen wieder hinzugefügt. Ein Closing Candidate und eine Resolution-Nachricht werden gesendet, weil Tuya Offers ohne sie ignoriert. **Hoch**, `webrtc.py:659-756`.
- Answers und Candidates kommen als verschlüsselte IPC-Nachrichten und werden in Reihenfolge ausgeliefert. **Hoch**, `tests/test_webrtc.py`.
- Kommt innerhalb von 5 s keine Answer, wird die Session geschlossen. **Hoch**, `webrtc.py:758-768`.

> **Status:** experimentell. README und Optionstext sagen das ausdrücklich. Es darf nicht als unterstützter Standardtransport dargestellt werden.

### 10.6 Bekannte Kamera-Fehlermuster und Gegenmaßnahmen

| Fehler | Gegenmaßnahme | Evidenz |
|---|---|---|
| Signierte HLS-Session friert nach ~40 s ein | Allokation vor TTL (30 s) und bei eingefrorener Playlist erneuern | `stream_proxy.py`-Konstanten; Changelog 0.4.15–0.4.18 |
| HA-Worker wiederholt abgelaufene URL endlos | explizites `update_source()` + begrenzter Stop | `camera.py`; Changelog 0.4.1 |
| Schwarzer 1080p-HLS-Mainstream bei netzbetriebener Pan-Tilt-Kamera | RTSP bevorzugen; Mainstream-Fragmente filtern | `camera.py`; Changelog 0.4.30 |
| DTS-Sprünge an Allokationsgrenzen | Rebase pro Generation anhand der Playlist-Reihenfolge | `stream_proxy.py`; Changelog 0.4.17–0.4.24 |
| Audiopakete brechen den Player | Audio aus verschlüsselten Segmenten entfernen | `hls_ts.py`; Changelog 0.4.9–0.4.10 |
| Reload invalidiert die URL eines laufenden Workers | stabiles Geräte-Token überlebt Reload | `stream_proxy.py`; Changelog 0.4.14 |

---

## 11. Home-Assistant-Integrationsflächen

### 11.1 Setup und Unload

- Setup leitet alle zehn Plattformen weiter.
- Unload entlädt Plattformen, entfernt die Proxy-Routen des Coordinators und schließt den WebRTC-Manager.
- Entry-Entfernung löscht alle Repair-Issues des Entries.

**Hoch**, `__init__.py:128-195`, `tests/test_init.py`.

### 11.2 Service: `tuya_project_cloud.get_device_status`

| Feld | Pflicht | Default | Bedeutung |
|---|---|---|---|
| `device_id` | ja | — | Tuya-Geräte-ID |
| `include_shadow` | nein | `false` | redigierte Shadow-Properties einbeziehen |

Der Service ist **rein lesend** und liefert gecachte Daten. Er kontaktiert nie das Gerät. Unbekannte Geräte werfen `device_not_found`. Werte laufen durch `redact_value`. **Hoch**, `__init__.py:55-96`, `services.yaml`, `tests/test_init.py::test_status_service_is_read_only_and_redacted`.

### 11.3 Diagnostics

`diagnostics.py` liefert Config-Entry- und Geräte-Diagnostics mit:

- keinen Entity-IDs, Namen oder Bildern in der Entity-Zusammenfassung;
- pseudonymisierten Device-IDs (`sha256(...)[:12]`);
- redigierten Optionen und Werten;
- keinen Spec-Metadaten, die Identifikatoren leaken könnten.

**Hoch**, `diagnostics.py`, `tests/test_diagnostics.py`.

### 11.4 Repairs

Siehe §7.3. Repairs sind informativ; es gibt keinen automatisierten Fix-Flow. **Hoch**.

### 11.5 Übersetzungen

- `strings.json` und `translations/en.json` müssen identisch sein (getestet).
- Alle Entity-Keys, Wallbox-Zustände, Fehlermeldungen und Formularfelder müssen übersetzt sein (getestet).
- DE und EN sind vollständig; weitere Sprachen werden nicht ausgeliefert.
- Unbekannte DPS-Codes werden mit ihrem Code statt mit einem erfundenen Namen beschriftet.

**Hoch**, `tests/test_translations.py` (15 Tests).

### 11.6 Quality-Scale-Position

Es gibt **keine `quality_scale.yaml`** in der Integration (geprüft: `Test-Path` false). Damit beansprucht die Integration keine Quality-Scale-Stufe.

Bewertung gegen die öffentliche HA-Quality-Scale (externes Rahmenwerk; **Mittel**, weil Stufen sich weiterentwickeln):

| Anforderungsbereich | Status | Anmerkung |
|---|---|---|
| Config Flow | erfüllt | User + Reauth + Options |
| Eindeutiger Config Entry | erfüllt | `access_id` |
| Reauthentifizierung | erfüllt | expliziter Reauth-Flow |
| Diagnostics | erfüllt | redigierte Entry-/Geräte-Diagnostics |
| Repairs | erfüllt | vier Issue-Typen |
| Entity-/Device-Registry | erfüllt | stabile IDs, nur eigene Integrations-Identifier |
| Übersetzungen | teilweise | nur DE/EN |
| Tests | stark | 441 Tests, aber kein Coverage-Prozent-Gate |
| Quality-Scale-Datei | fehlt | keine erklärte Stufe |
| Discovery | nicht anwendbar | Cloud-Projekt-Zugangsdaten erforderlich |

**Fazit:** Würde wahrscheinlich **Bronze** erfüllen und viel von **Silver**; die Behauptung wird aber nicht aufgestellt und sollte ohne `quality_scale.yaml` und Prüfung jeder Regel nicht aufgestellt werden.

---

## 12. Fehlerbehandlungsmatrix

| Situation | Erkennung | Sichtbares Ergebnis | Erholung | Stufe |
|---|---|---|---|---|
| Falsche Zugangsdaten | Token-Request scheitert | `invalid_auth` im Formular; `ConfigEntryAuthFailed` beim Setup | Reauth | Hoch |
| Cloud nicht erreichbar | `ClientError`/Timeout | `cannot_connect` im Formular; `ConfigEntryNotReady` | HA-Retry | Hoch |
| Token abgelaufen | 401/403 oder 1010/1011 | keins (transparent) | ein Refresh + Retry | Hoch |
| Rate Limit | HTTP 429 | keins (transparent) | `Retry-After` abwarten, ein Retry | Hoch |
| Serverfehler | HTTP 5xx | keins (transparent) | ein Retry | Hoch |
| API nicht berechtigt | errno 28841105 | Repair `api_not_authorized` | API in Tuya-Konsole freischalten | Hoch |
| IoT Core nicht berechtigt | errno 28841105 beim Shadow | Repair `iot_core_not_authorized` | IoT Core freischalten | Hoch |
| Kommando verweigert | errno 1106 | Repair + `command_not_authorized` | Berechtigung erteilen | Hoch |
| Gerät offline | `online=false` | Entitäten unavailable | nächster Poll | Hoch |
| Teilweiser Statusfehler | Exception pro Gerät | Gerät unavailable, andere fein | nächster Poll | Hoch |
| Legacy-Endpunkt nicht unterstützt | errno 2003/2009 | keins; Shadow-Pfad genutzt | — | Hoch |
| Ladestrom-Shadow veraltet | Alter > 120 s | `charge_control_unavailable` | Refresh abwarten | Hoch |
| Ladestrom-Ziel ungültig | unter niedrigster Stufe | `charge_current_invalid` mit Platzhaltern | gültigen Wert wählen | Hoch |
| Ladestrom-Write unbestätigt | 8×3 s Readback scheitert | `charge_current_unconfirmed` | Wert kann noch greifen; Sensor prüfen | Hoch |
| Proxy-Upstream verweigert | SSRF-Prüfung | 404/leer | — | Hoch |
| WebRTC-Vorbereitung scheitert | Config-/MQTT-Fehler | native Hooks aus; HLS bleibt | — | Hoch |

---

## 13. Sicherheit und Datenschutz

### 13.1 Umgang mit Secrets

| Secret | Speicherung | Exposition |
|---|---|---|
| `access_id` | Config Entry | Signatur und Header; nicht geloggt |
| `access_secret` | Config Entry | nur HMAC-Schlüssel; im UI maskiert; nie geloggt |
| Access-/Refresh-Token | Speicher | nur Header; nie geloggt |
| `uid` | Speicher | MQTT-Config/Stream-Fallback; nie geloggt |
| Stream-URL / Key | Speicher | nur Proxy; nie geloggt oder als Entity-Attribut exponiert |
| Device-ID | Coordinator-Daten | in Logs/Diagnostics pseudonymisiert; nur im Service-Ein-/Ausgabevertrag exponiert |

**Hoch**, `utils.py:90-127`, Log-Disziplin in `stream_proxy.py`, `diagnostics.py`.

### 13.2 Log-Disziplin

- Logmeldungen nutzen `error_label(err)` (`TypeName(code=…)`) statt roher Tuya-Meldungen.
- Device-IDs werden durch `sha256(id)[:12]` ersetzt.
- URLs werden per Key-Fragment und Regex redigiert.
- Ein Regressionstest stellt sicher, dass Erneuerungslogs keine URL und keine Device-ID enthalten.

**Hoch**, `utils.py`, `tests/test_coordinator.py::test_log_messages_do_not_contain_raw_device_id`, `tests/test_camera.py::test_renewal_logs_no_url_or_device_id`.

### 13.3 Proxy-Härtung

Der Proxy behandelt Tuya-Playlists als **nicht vertrauenswürdige Remote-Eingabe**:

- Scheme-Allow-List (`http`/`https`);
- Public-Host-Allow-List, inklusive numerischer/hexadezimaler IPv4 und IPv4-gemapptem IPv6;
- manuelles Redirect-Following mit erneuter Prüfung pro Hop;
- Body-Größenlimits;
- keine Weitergabe eigener Credentials an fremde Hosts (der Proxy holt die signierte URL unverändert, fügt aber keine eigenen Zugangsdaten hinzu);
- Security-Header auf jeder Antwort;
- undurchsichtige lokale Tokens statt Upstream-URLs im HA-Zustand.

**Hoch**, `stream_proxy.py`, `tests/test_proxy_security.py` (39 Tests).

### 13.4 Restrisiken

| Risiko | Schwere | Gegenmaßnahme | Stufe |
|---|---|---|---|
| DNS-Name löst nach der Prüfung auf eine private Adresse auf | Mittel | dokumentierte Grenze: aufgelöste DNS-Namen werden nicht erneut geprüft | Mittel |
| Lokaler Proxy-Endpunkt hat keine zusätzliche Auth außer HAs eigener | Niedrig–Mittel | HA-Authentifizierung und undurchsichtige, nicht ratbare Tokens | Mittel |
| Secrets liegen im HA-Config-Entry (von HA verschlüsselt) | Niedrig | HA-Standard; maskiertes UI | Hoch |
| WebRTC-Config/Auth-Werte werden im Speicher gehalten | Niedrig | nicht geloggt; validiert; Opt-in | Hoch |
| Cloud-Abhängigkeit: Tuya kann Endpunkte/Verhalten ändern | Mittel | defensives Parsen, Fallbacks, Tests | Mittel |

Die DNS-Rebinding-Lücke ist im Code-Kommentar und in `SECURITY.md` ausdrücklich dokumentiert; sie ist eine bekannte Grenze, keine Überraschung.

---

## 14. Performance und Grenzen

### 14.1 API-Lastmodell

Pro Poll mit `N` Geräten:

- 1 Discovery-Request (plus Paging),
- `N` Status-Requests,
- bis zu `N` Shadow-Requests, aber pro Gerät höchstens alle 60 s,
- Functions/Specifications nur bis zum Cache.

Bei 30 s Intervall und 9 Geräten sind das grob 9 Statusaufrufe pro 30 s plus Discovery plus höchstens 9 Shadow-Aufrufe pro 60 s. Das ist eine **Niedrig-/Mittel**-Schätzung; das exakte Tuya-Kontingent ist im Repository nicht dokumentiert.

### 14.2 Caches und TTLs

| Cache | TTL | Wirkung |
|---|---|---|
| Token | bis `expires_at - 60 s` | vermeidet Token-Aufruf pro Request |
| Functions/Specs | bis nicht leer | einmalige Metadatenkosten |
| Shadow | 60 s | begrenzt Wallbox-Polling |
| Stream-Allokation | 30 s | erneuert vor Tuya's ~40-s-Einfrieren |
| Proxy-Resource-URL | 600 s | erlaubt Segment-Replay |
| Proxy-Body | 60 s | begrenzt Speicher |
| WebRTC-Config | 300 s | vermeidet wiederholte Config-Aufrufe |
| MQTT-Config | Server-Ablauf, begrenzt | vermeidet Reconnect-Churn |

### 14.3 Gemessenes Verhalten (aus dem Changelog, hier nicht reproduzierbar)

- **0.4.28-Soak:** 12 Minuten, 35/36 Videoproben bei 640×360 mit `readyState=4`, Medienzeit 680,74 s Fortschritt bei 681 s Wandzeit, 0 Rücksetzer, 0 Stalls. **Mittel** (live gemessen, im Changelog dokumentiert).
- **0.4.26-Diagnose:** Scheinbare 30-s-Stream-Stopps wurden durch einen gedrosselten Hintergrund-Tab ausgelöst, der HAs `OUTPUT_IDLE_TIMEOUT = 30` triggert; kein Integrationsfehler. **Mittel**.
- **HLS-Durchsatz-Fix:** Der Proxy nahm zuvor nur etwa ein frisches Segment pro Refresh auf, rechnerisch etwa ein Viertel der nötigen Rate; der Fix nimmt jedes frische Segment auf. **Mittel** (Changelog 0.4.28).

> Diese Zahlen sind historische Evidenz, keine Benchmark-Garantie. Vor Performance-Aussagen auf der Zielinstallation neu messen.

---

## 15. Teststrategie und Abdeckung

### 15.1 Inventar

441 Tests in 21 Testmodulen plus `conftest.py` zum Basisstand. Die Suite läuft mit `pytest-homeassistant-custom-component`. Die Zahlen sind die pytest-Sammlung (`pytest --collect-only -q`) inklusive parametrisierter Fälle.

| Datei | Tests | Fokus |
|---|---:|---|
| `test_api.py` | 47 | Signatur, Token, Retry, Discovery, Streams, Seitenlimits, fehlerhafte Payloads |
| `test_camera.py` | 55 | Transportauswahl, Erneuerung, WebRTC-Delegation, Standbilder |
| `test_stream_proxy.py` | 50 | Playlist-Rewrite, Rebase, Caching, Sicherheit |
| `test_coordinator.py` | 26 | Polling, Frische, Repairs, Lokalisierung |
| `test_entities.py` | 47 | Plattformen, DPS-Mapping, Shadow-Sensoren, Kategorien |
| `test_charge_controller.py` | 23 | Dither-Mathematik, Dwell, Sättigung, Backoff |
| `test_charger_control.py` | 23 | Stufen, Limits, bestätigte Writes |
| `test_hls_ts.py` | 21 | TS-Timestamps, AES, Audio-Entfernung |
| `test_webrtc.py` | 9 | MQTT, Offers, Answers, Candidates |
| `test_webrtc_sdp.py` | 6 | SDP-Normalisierung |
| `test_proxy_security.py` | 39 | SSRF, Redirects, Größenlimits, Header |
| `test_config_flow.py` | 17 | User/Reauth/Options |
| `test_init.py` | 11 | Setup, Unload, Service, Cleanup |
| `test_repairs.py` | 3 | Issue-Lebenszyklus |
| `test_diagnostics.py` | 5 | Redaktion |
| `test_translations.py` | 15 | Key-Vollständigkeit |
| `test_interpretation.py` | 25 | Skalierung/Einheiten |
| `test_select.py` | 4 | Enum-Optionen |
| `test_utils.py` | 6 | Redaktion, Labels, Einheiten |
| `test_device_description.py` | 5 | Kategorien, Device Info |
| `test_room_sensor.py` | 4 | Raumsensor-Skalierung |
| `conftest.py` | — | Fixtures |

Summe der Tabelle: 441, passend zum Lauf (`441 passed`).

### 15.2 Risiko-zu-Test-Zuordnung

| Risiko | Tests |
|---|---|
| Signatur-/Token-Regression | `test_sign_*`, `test_get_token_*`, `test_concurrent_requests_share_one_token_refresh` |
| Retry-Sturm / Quota | `test_429_retries_once_before_connection_error`, `test_http_5xx_retries_once_then_connection_error` |
| Discovery verpasst Geräte | `test_project_device_fallback_*` |
| Versehentlicher Wallbox-Überstrom | `test_charger_control.py` (23), `test_charge_controller.py` (23) |
| Schreiben aus veraltetem Shadow | `test_stale_shadow_is_refused`, `test_controller_holds_when_offline_or_stale` |
| Stream-URL-Leak | `test_proxy_never_logs_upstream_urls_or_keys`, `test_renewal_logs_no_url_or_device_id` |
| SSRF | `test_proxy_security.py` |
| Entity-Identity-Drift | `test_device_info_*`, `test_light_code_selection_is_stable` |
| Lokalisierungslücken | `test_translations.py` |
| HLS-Timestamp-Korruption | Rebase-Fälle in `test_stream_proxy.py`, `test_hls_ts.py` |

### 15.3 Mocking-Strategie

Tests nutzen `pytest-homeassistant-custom-component` und mocken an der aiohttp-/API-Grenze. Dadurch bleiben Entity- und Coordinator-Logik echt, ohne Live-Tuya-Aufrufe. Es gibt keine Fixture-Suite roher Tuya-Antworten; Antwortformen werden pro Test konstruiert. **Hoch** (im Testcode sichtbar).

### 15.4 Testlücken

| Lücke | Wirkung | Stufe |
|---|---|---|
| Keine Live-Contract-Tests gegen Tuya | API-Formänderungen fallen erst in Produktion auf | Mittel |
| Kein Coverage-Schwellenwert in CI | Regressionen in ungetesteten Zweigen möglich | Mittel |
| `region_mismatch`-Issue nicht end-to-end geübt | Quasi-toter Codepfad | Hoch |
| WebRTC-Pfad nur mit Mocks getestet | Experimentelle Zuverlässigkeit unbekannt | Mittel |
| Kein Performance-/Soak-Test in CI | Stream-Regressionen brauchen manuelle Soaks | Mittel |
| Keine HA-Quality-Scale-Regeltests | Stufenbehauptungen ungeprüft | Mittel |

---

## 16. Lessons Learned

Diese Punkte stammen aus `CHANGELOG.md` und sind, wo möglich, durch Code/Tests gestützt.

1. **Ein Cloud-„Success“ ist keine Gerätezustandsänderung.** Kommandos und Shadow-Writes müssen durch Zurücklesen bestätigt werden. Der Ladepfad verlangt Wert **und** geänderte Shadow-Zeit. **Hoch.**
2. **Retry ohne Grenze ist ein DoS gegen sich selbst.** Token-Refresh, 429 und 5xx sind jeweils Single-Flight oder Single-Retry. **Hoch.**
3. **Discovery braucht mehr als eine Quelle.** Associated-User und direktes Projekt sehen unterschiedliche Gerätemengen; der Fallback ist additiv und dedupliziert. **Hoch.**
4. **HLS von einem Cloud-Anbieter ist kein stabiler Stream.** Signierte URLs laufen ab, Playlists frieren ein, Segmente wiederholen sich, und an Allokationsgrenzen springt die DTS. Der Proxy muss Identität, Erneuerung und Zeitachsenkontinuität besitzen. **Hoch.**
5. **Den Player messen, nicht die Playlist.** Mehrere frühe Fixes sahen in der Playlist korrekt aus, scheiterten aber im Browser; entscheidend waren dekodierte Frames, Helligkeit und laufende Medienzeit. **Mittel.**
6. **Gerätefähigkeit nicht aus einem einzelnen DPS-Code ableiten.** `wireless_powermode` kann bei einer netzbetriebenen Kamera eine Capability sein. Gemeldeten Zustand verlangen und explizites `False` bevorzugen. **Hoch.**
7. **Hintergrund-Tabs lügen.** Ein CDP-Harness ohne `Page.bringToFront` verursachte Drosselung, die wie ein Stream-Bug aussah. **Mittel.**
8. **Stabile Identifier sind ein Produktfeature.** Reloads, Umbenennungen und Plattformänderungen dürfen Entity-/Device-Identität nicht ändern. Jeder Release-Risk-Abschnitt wiederholt das. **Hoch.**
9. **Redaktion muss strukturell sein, nicht ad hoc.** Key-Fragment-Matching plus URL-Regex fängt Varianten (`AccessToken`, `hls_url_signed`, `M3U8`). **Hoch.**
10. **Ein lokaler Proxy ist eine Angriffsfläche.** Remote-Playlists als nicht vertrauenswürdig behandeln: Scheme-/Host-Allow-Lists, geprüfte Redirects, Größenlimits, Security-Header. **Hoch.**

---

## 17. Qualitätsbewertung

Skala: **A** exzellent, **B** gut mit bekannten Lücken, **C** ausreichend, **D** schwach, **E** inakzeptabel.

| Dimension | Note | Begründung |
|---|---|---|
| Funktionsumfang | **A−** | Zehn Plattformen, Wallbox-Steuerung, zwei Kameratransporte, Diagnostics/Repairs/Services. |
| API-Korrektheit und Resilienz | **B+** | Sorgfältige Signatur, Pagination, Token-Rotation, begrenzte Retries; weiterhin abhängig von undokumentiertem Tuya-Verhalten. |
| Sicherheit | **B** | Starke Redaktion und Proxy-Härtung; Restrisiken bei DNS-Rebinding und lokalem Endpunkt. |
| Testtiefe | **A−** | 441 Tests, starke Regressionen für echte Bugs; keine Live-Contracts, kein Coverage-Gate. |
| HA-Integrationsqualität | **B+** | Config/Reauth/Options, Diagnostics, Repairs, Übersetzungen, Registry-Hygiene; keine Quality-Scale-Datei. |
| Dokumentation | **B** | Diese Referenz ist umfassend; ältere Dokumente sind veraltet und teils widersprüchlich. |
| Wartbarkeit | **B+** | Klare Modulgrenzen, typisierte Dataclasses, Kommentare erklären das *Warum*; einige sehr große Module (`stream_proxy.py`, `webrtc.py`). |
| Operabilität | **B** | Gute Diagnostics und Repairs; Stream-Debugging erfordert weiterhin Live-Probing. |
| **Gesamt** | **B** | Produktionsfähig für die verifizierte Flotte, noch keine formal zertifizierte HA-Integration. |

---

## 18. Gap-Analyse

| # | Lücke | Evidenz | Wirkung | Priorität | Empfohlene Maßnahme |
|---|---|---|---|---|---|
| G1 | Keine `quality_scale.yaml` | Datei fehlt | Keine Stufenbehauptung; Marketplace-Review-Reibung | Hoch | Anlegen und gegen aktuelle HA-Regeln validieren |
| G2 | `docs/architektur.md` ist auf 2026-11-27 datiert und nennt 308 Tests / ältere Plattformliste | Doc-Header, §8 | Irreführung neuer Entwickler | Hoch | Als historisch markieren oder aktualisieren; auf diese Referenz verweisen |
| G3 | ~~`region_mismatch`-Repair wird nie erzeugt~~ (veraltete Aussage) | `repairs.py:61-72` erzeugt es bei `device_count == 0`; `coordinator.py:280-289` | Keine; die Doku war falsch | Geschlossen | In 0.4.40 korrigiert; keine Codeänderung nötig |
| G4 | DNS-Rebinding wird nach Auflösung nicht erneut geprüft | Kommentar in `stream_proxy.is_allowed_upstream` | Theoretische SSRF zu internen Hosts | Mittel | Hostnamen auflösen und jede aufgelöste IP vor dem Connect prüfen oder die aufgelöste Adresse pinnen |
| G5 | Lokaler Proxy hat kein Rate Limit pro Client | `stream_proxy.py` | Lokaler Missbrauch könnte Upstream-Requests verstärken | Niedrig–Mittel | Einfachen Token-Bucket pro Token/IP ergänzen |
| G6 | WebRTC experimentell und nur mock-getestet | Option default false; `tests/test_webrtc.py` | Unvorhersehbar bei anderen Kameramodellen | Mittel | Opt-in behalten; Felderfahrungen sammeln; Live-Testnotizen ergänzen |
| G7 | Nur DE/EN-Übersetzungen | `translations/` | Nicht-DE/EN-Nutzer sehen englischen Fallback | Niedrig | Community-Übersetzungen akzeptieren |
| G8 | Keine Live-Tuya-Contract-Tests | Testdesign | Stille API-Drift | Mittel | Geplanten, credential-gesteuerten Smoke-Test außerhalb der CI ergänzen |
| G9 | Kein Coverage-Schwellenwert | CI-Workflows | Ungetestete Zweige können durchrutschen | Mittel | `pytest --cov` mit realistischer Untergrenze ergänzen |
| G10 | `docs/machbarkeit.md` und `docs/api-testplan.md` beschreiben Experimente vom 2026-11-27 | Doc-Header | Historisch, keine aktuelle Referenz | Niedrig | Als Historie behalten, klar kennzeichnen |
| G11 | `stream_proxy.py` und `webrtc.py` sind groß | Zeilenzahlen | Review und Onboarding erschwert | Niedrig | Playlist/TS bzw. MQTT/Session beim nächsten Eingriff extrahieren |
| G12 | Kein Config-Entry-Migrationspfad | `VERSION = 1`, kein `async_migrate_entry` | Zukünftige Schemaänderungen brauchen Sorgfalt | Niedrig | Migration mit der ersten Schemaänderung ergänzen |
| G13 | Geräte-Ablösung hängt an erfolgreichem, nicht leerem Poll | `async_cleanup_device_registry` | Sicher, aber ein dauerhaft leeres Projekt löst nie stale Einträge ab | Niedrig | Dokumentieren; explizite Nutzeraktion erwägen |

### 18.1 Hier aufgelöste dokumentierte Widersprüche

| Ältere Aussage | Aktuelle Realität | Quelle |
|---|---|---|
| `docs/architektur.md`: „308 Tests“ | 431 Tests bei 0.4.39 | Testlauf, Changelog |
| `docs/architektur.md`: Plattformliste ohne Fan/Binary Sensor | 10 Plattformen inklusive Fan und Binary Sensor | `const.PLATFORMS` |
| `docs/architektur.md`: Kamera-Hauptpfad HLS | Netzbetriebene Kameras nutzen RTSP; HLS-Proxy für Batterie/Fallback | `camera.py`, Changelog 0.4.30 |
| README/Optionen: nur „HLS“ | RTSP + HLS + optionales WebRTC | `camera.py`, `webrtc.py` |

---

## 19. Priorisierter Auditor-Bericht

### P0 — vor dem nächsten Feature-Release zwingend

Keine. In 0.4.39 wurde kein Datenverlust-, Secret-Leak- oder destruktiver Schreibfehler gefunden.

### P1 — im nächsten Wartungsfenster beheben

1. **G1 Quality-Scale-Datei.** `quality_scale.yaml` anlegen, `hassfest` laufen lassen und entweder Bronze beanspruchen oder begründen, warum nicht.
2. **G3 Region-Mismatch-Repair.** Geschlossen: Das Issue wird bei einem erfolgreichen Poll mit null Geräten bereits erzeugt (siehe §18).
3. **G2 Veraltetes Architektur-Dokument.** Deutlichen „historisch“-Banner und Link auf diese Referenz ergänzen oder Testzahl und Plattformliste aktualisieren.

### P2 — planen und terminieren

4. **G4 DNS-Rebinding.** Hostnamen auflösen und jede aufgelöste Adresse vor dem Connect validieren; die bestehenden String-Prüfungen als erste Linie behalten.
5. **G8 Live-Contract-Smoke-Test.** Manueller/geplanter Job mit echten Zugangsdaten für Token, Discovery, Status, Shadow und Allokation.
6. **G9 Coverage-Gate.** Mit einer Untergrenze auf heutigem Niveau starten und schrittweise anheben.
7. **G6 WebRTC-Feldvalidierung.** Kameramodelle und Ergebnisse sammeln; Option standardmäßig aus lassen, bis ein zweites Modell funktioniert.

### P3 — opportunistisch

8. **G5 Proxy-Rate-Limiting.**
9. **G7 Weitere Übersetzungen.**
10. **G11 Modulaufteilung**, wenn `stream_proxy.py` oder `webrtc.py` das nächste Mal geändert wird.
11. **G12 Migrationsgerüst** mit der nächsten Config-Schemaänderung.

### Audit-Fazit

Die Integration liegt **deutlich über dem üblichen Custom-Integration-Basisniveau**. Ihre stärksten Eigenschaften sind der sicherheitsorientierte Ladepfad, die Tiefe der Stream-Regressionstests und die Konsistenz der Redaktion. Ihre schwächsten sind die formale HA-Qualitätszertifizierung, die veraltete ältere Dokumentation und die unvermeidbare Abhängigkeit von revers-engineertem Tuya-Cloud-Verhalten. **Empfehlung: Freigabe für weitere Produktionsnutzung; P1 vor dem Bewerben einer Quality-Scale-Stufe erledigen.**

---

## 20. Evidenzanhang

### 20.1 Primäre Code-Referenzen

| Thema | Datei |
|---|---|
| Signatur, Token, Endpunkte, Retries | `api.py` |
| Endpunkt-Konstanten, Regionen, Fehlercodes | `const.py` |
| Polling, Frische, Repairs, Ladestrom-Bestätigung | `coordinator.py` |
| Config/Reauth/Options | `config_flow.py` |
| Setup/Unload/Service/Registry-Cleanup | `__init__.py` |
| Entity-Basis und Device Info | `entity.py` |
| Dynamisches Hinzufügen von Entitäten | `discovery.py` |
| DPS-Descriptions | `dps.py` |
| Integer-Interpretation | `interpret.py` |
| Shadow-Sensoren | `shadow.py` |
| Kategorie-Labels | `device_description.py` |
| Redaktion/Helfer | `utils.py` |
| Ladestrom-Sicherheit | `charger_control.py` |
| Ladestrom-Mittelung | `charge_controller.py` |
| Kameratransport | `camera.py` |
| HLS-Proxy | `stream_proxy.py` |
| MPEG-TS-Helfer | `hls_ts.py` |
| WebRTC | `webrtc.py`, `webrtc_sdp.py` |
| Diagnostics/Repairs | `diagnostics.py`, `repairs.py` |

### 20.2 Testreferenzen

`tests/test_api.py`, `test_camera.py`, `test_charge_controller.py`, `test_charger_control.py`, `test_config_flow.py`, `test_coordinator.py`, `test_device_description.py`, `test_diagnostics.py`, `test_entities.py`, `test_hls_ts.py`, `test_init.py`, `test_interpretation.py`, `test_proxy_security.py`, `test_repairs.py`, `test_room_sensor.py`, `test_select.py`, `test_stream_proxy.py`, `test_translations.py`, `test_utils.py`, `test_webrtc_sdp.py`, `test_webrtc.py`.

### 20.3 Dokumentation und Historie

- `CHANGELOG.md` / `CHANGELOG.de.md` — pro Release Ursache/Lösung/Risiko/Ergebnis und gemessene Live-Proben.
- `README.md` / `README.de.md` — Nutzer-Scope, Setup, Grenzen.
- `SECURITY.md` / `SECURITY.de.md` — Meldeweg und Sicherheitsmodell.
- `docs/architektur.md` — historische Architektur (2026-11-27).
- `docs/machbarkeit.md` — Machbarkeitsstudie (2026-11-27).
- `docs/api-testplan.md` — Live-API-Testplan (2026-11-27).
- `docs/xtend-feature-matrix.md` — Vergleich mit Xtend Tuya.

### 20.4 Verwendete Verifikationsbefehle

```text
python -m pytest -q                      # 441 passed
ruff check .
ruff format --check .
git diff --check
git log -1 --format='%H %ci %s'         # Basis-Commit
```

CI-Workflows: `tests.yml` (pytest + Ruff), `validate.yml` (Hassfest + HACS), `codeql.yml`, `release-zip.yml`.

---

## 21. Offene Fragen und Unsicherheiten

| Frage | Warum wichtig | Aktueller Stand | Stufe |
|---|---|---|---|
| Veröffentlicht Tuya ein hartes Rate Limit für diese Endpunkte? | Polling-Defaults und Retry-Design | Nicht im Repo; nur reaktive 429-Behandlung | Niedrig |
| Unterstützen alle Kameramodelle natives WebRTC gleich? | Zuverlässigkeit des experimentellen Pfads | Nur auf den Modellen des Maintainers verifiziert | Niedrig |
| Bleiben die Legacy-Formen von `/v1.0/devices` und Associated-User erhalten? | Discovery-Fallback | Defensives Parsen vorhanden; kein Contract-Test | Mittel |
| Ist die 240-s-RTSP-Erneuerung in jeder Region sicher? | Stream-Kontinuität | Abgeleitet aus beobachtetem ~5-min-Ablauf | Mittel |
| Gibt es Gerätekategorien, die eigene Plattformen brauchen? | Entitätsabdeckung | Kategorieliste ist breit; Plattformen sind generisch | Mittel |
| Sollte `region_mismatch` automatisch erzeugt werden? | Nutzerführung | Umgesetzt: bei erfolgreichem Poll mit null Geräten | Geschlossen |

---

*Ende der Referenz. Englische Fassung: [`referenz.md`](referenz.md).*
