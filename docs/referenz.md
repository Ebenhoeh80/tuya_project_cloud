# `tuya_project_cloud` — Reference Specification

**Document status:** current reference specification
**Integration version:** 0.4.40 (manifest `version`)
**Repository baseline:** `main`, tag `v0.4.40`, 2026-12-04
**Language policy:** English is the primary version; the German counterpart is [`referenz.de.md`](referenz.de.md).
**Audience:** maintainers, reviewers, future developers and LLM coding agents.

> This document is a specification, not a tutorial. Every non-obvious statement is tied to source code, tests, the changelog or an existing document. Statements that are inferred rather than proven are marked as such.

---

## 0. How to read this document

### 0.1 Evidence levels

| Level | Meaning | Typical source |
|---|---|---|
| **High** | Directly visible in current source code **and** covered by an automated test. | `custom_components/tuya_project_cloud/*.py`, `tests/test_*.py` |
| **Medium** | Visible in source code or documented in the changelog, but not independently tested, or derived from several consistent sources. | `CHANGELOG.md`, `README.md`, live-probe notes |
| **Low** | Reasonable inference, open question or external assumption; must be re-verified before relying on it. | This document, marked inline |

### 0.2 Source-of-truth order

1. Current source code under `custom_components/tuya_project_cloud/`.
2. Automated tests under `tests/` (441 passing at the baseline).
3. `CHANGELOG.md` / `CHANGELOG.de.md` for history, measured live results and disproved hypotheses.
4. `README.md`, `docs/architektur.md`, `docs/machbarkeit.md`, `docs/api-testplan.md`, `docs/xtend-feature-matrix.md` for context and product intent.

Where this document and an older document disagree, the current code wins. Section 18 lists the known divergences.

### 0.3 Version boundary

The baseline is **0.4.40**. Later changes are out of scope. Historical statements in `CHANGELOG.md` that describe behaviour before 0.4.40 are labelled as history and must not be read as current behaviour.

---

## 1. Executive summary

`tuya_project_cloud` is a Home Assistant custom integration that talks **exclusively to the Tuya OpenAPI cloud** using a Tuya **cloud project** (`access_id` + `access_secret`) and the project token (`grant_type=1`). It does **not** require an app-account login, does **not** use the Tuya mobile-app SDK and does **not** perform local LAN control.

Core capabilities, all present in 0.4.40:

- **Cloud device discovery and polling** through the associated-user device list, with a direct-project fallback (`/v1.0/devices`).
- **Entity generation** for ten platforms: switch, binary sensor, sensor, number, select, light, fan, climate, cover, camera.
- **IoT Core thing-shadow** support for charger telemetry and a safe EV-charging control path limited to `x_charge_current`.
- **Camera live view** with two independent transports:
  - direct short-lived **RTSP** allocations for mains-powered cameras, with proactive renewal;
  - a local **HLS reverse proxy** for battery cameras and fallback, which hides signed Tuya URLs and rewrites MPEG-TS.
- **Experimental native WebRTC** signalling over the project's Tuya IPC MQTT hub (opt-in, off by default).
- **HA-native integration surfaces:** config flow, reauth, options flow, diagnostics with redaction, repairs, translations (DE/EN), a read-only status service, and a conservative device-registry cleanup.
- **Hardening:** HMAC signing, single-flight token refresh, bounded retry for 429/5xx, SSRF-resistant proxy fetching, secret redaction in logs and diagnostics.

The integration is **functionally mature for the maintainer's device fleet** (nine cloud devices were used for live verification, including a `dé EV Charger` and Tuya IPC cameras). It is **not yet a Home Assistant Quality Scale integration**: there is no `quality_scale.yaml`, and some Silver/Gold requirements (for example formal config-flow coverage declarations and full translation coverage beyond DE/EN) are not declared.

**Overall quality rating: B** — strong engineering discipline and unusually deep regression tests, with residual risks in cloud-API assumptions, proxy DNS handling and the experimental WebRTC path. See §17.

---

## 2. Scope, non-goals and constraints

### 2.1 In scope

- Tuya cloud-project authentication and token lifecycle.
- Device discovery, metadata, DPS status, functions and specifications.
- IoT Core thing-shadow reads and the single write path used for charging current.
- Entity mapping and state interpretation.
- Camera stream allocation, HLS proxying, MPEG-TS rewriting and WebRTC signalling.
- HA config/options/reauth, services, diagnostics, repairs, translations.
- Error handling, retries, security boundaries and test evidence.

### 2.2 Explicit non-goals

- Local (LAN) Tuya protocol control. The integration is `iot_class: cloud_polling` (`manifest.json`).
- Tuya app-account login or user-context tokens. Only the project token is used.
- Cloud push/subscription. State changes are polled.
- Removing features. The project rule "no features removed" applies to every change.
- Rewriting entity IDs, unique IDs, device identifiers or existing write paths. These are treated as compatibility contracts.

### 2.3 Hard constraints

| Constraint | Evidence | Level |
|---|---|---|
| No secrets, tokens, `local_key`, UID, stream URLs or raw device IDs in docs, logs or release artefacts. | `utils.py` redaction; `diagnostics.py`; `stream_proxy.py` logging discipline; project rules | High |
| Existing entity IDs / unique IDs / device identifiers remain stable. | `entity.py`, `discovery.py`, changelog "Risk" sections | High |
| The wallbox write path is limited to `x_charge_current`. | `const.py` `CHARGE_CURRENT_CODE`; `coordinator.async_set_charge_current`; `charger_control.py` | High |
| Public docs are English-first with a German `.de.md` counterpart. | `CHANGELOG.md` 0.4.37; repository convention | High |
| Minimum Home Assistant version is 2026.8.0 and HACS installs the release ZIP. | `hacs.json` | High |

---

## 3. System context and architecture

### 3.1 Runtime components

```mermaid
flowchart LR
    subgraph HA[Home Assistant]
        CF[Config flow / options / reauth]
        CO[TuyaProjectCloudCoordinator]
        ENT[Entity platforms<br/>switch, sensor, binary_sensor,<br/>number, select, light, fan,<br/>climate, cover, camera]
        PROXY[Local HLS proxy<br/>/api/tuya_project_cloud/stream]
        WR[WebRTC manager<br/>optional]
        DIAG[Diagnostics / Repairs / Service]
    end

    subgraph TUYA[Tuya Cloud]
        API[OpenAPI<br/>openapi.tuyaeu.com etc.]
        SHADOW[IoT Core<br/>thing shadow]
        MQTT[IPC MQTT hub]
        STREAM[Signed HLS / RTSP<br/>short-lived URLs]
    end

    CF --> API
    CO -->|HMAC-signed HTTPS| API
    CO -->|shadow read / issue| SHADOW
    ENT --> CO
    ENT -->|allocate stream| API
    ENT --> PROXY
    PROXY -->|fetch playlist, key, segment| STREAM
    WR -->|config + offer/candidate| API
    WR -->|SDP signalling| MQTT
    DIAG --> CO
```

All cloud traffic uses one `aiohttp` client session owned by Home Assistant. Credentials live only in the config entry and in memory; nothing is persisted by the integration itself.

### 3.2 Module inventory

Line counts are from the 0.4.39 baseline and are indicative, not an API.

| Module | Lines | Responsibility | Level |
|---|---:|---|---|
| `__init__.py` | 195 | Setup/unload, platform forwarding, status service, registry cleanup, charge tick registration | High |
| `api.py` | 648 | Tuya OpenAPI client: signing, token, retry, discovery, shadow, streams, MQTT/WebRTC config | High |
| `const.py` | 124 | Domain, endpoints, regions, defaults, error codes, platform list | High |
| `coordinator.py` | 414 | Polling, metadata caching, shadow freshness, commands, charge write confirmation, repairs | High |
| `config_flow.py` | 282 | User, reauth and options flows; credential normalisation | High |
| `entity.py` | 136 | Base entities, `DeviceInfo`, shadow entity base | High |
| `discovery.py` | 41 | Additive dynamic entity adder | High |
| `dps.py` | 194 | DPS → entity descriptions; enum/range helpers | High |
| `interpret.py` | 256 | Verified integer DPS scaling/units | High |
| `shadow.py` | 518 | 32 shadow sensor descriptions, value extraction and firmware | High |
| `device_description.py` | 205 | Localized category labels and public device metadata | High |
| `utils.py` | 142 | Redaction, pseudonymisation, label/unit/coercion helpers | High |
| `switch.py` | 160 | DPS switches + charge-averaging switch | High |
| `binary_sensor.py` | 100 | Additive read-only Boolean status sensors | High |
| `sensor.py` | 203 | DPS, device-type, interpreted and shadow sensors | High |
| `number.py` | 307 | DPS numbers + charge setpoint and fine target | High |
| `select.py` | 103 | Enum DPS selects | High |
| `light.py` | 126 | Light with brightness/colour temperature | High |
| `fan.py` | 204 | Spec-driven fan entities | High |
| `climate.py` | 234 | Climate with verified enum modes | High |
| `cover.py` | 155 | Cover with position | High |
| `camera.py` | 510 | Camera entities, RTSP/HLS selection, renewal | High |
| `stream_proxy.py` | 1234 | HLS reverse proxy, SSRF checks, caching, TS rebase | High |
| `hls_ts.py` | 422 | MPEG-TS timestamp/audio/AES helpers | High |
| `webrtc.py` | 886 | WebRTC config, MQTT hub, SDP offer/candidate handling | High |
| `webrtc_sdp.py` | 312 | SDP normalisation for Tuya answers | High |
| `charge_controller.py` | 305 | Error-diffusion (sigma-delta) charge-current averaging | High |
| `charger_control.py` | 72 | Allowed levels, installation limit, safe level choice | High |
| `repairs.py` | 90 | Issue creation/deletion | High |
| `diagnostics.py` | 133 | Redacted config-entry and device diagnostics | High |

### 3.3 Startup sequence

```mermaid
sequenceDiagram
    participant HA
    participant Init as __init__.py
    participant API as TuyaOpenApi
    participant CO as Coordinator
    participant P as Platforms
    participant R as Repairs

    HA->>Init: async_setup_entry(entry)
    Init->>API: new client(access_id, secret, region)
    Init->>CO: new coordinator(hass, entry, client)
    Init->>CO: async_config_entry_first_refresh()
    CO->>API: GET /v1.0/token?grant_type=1
    API-->>CO: access_token, refresh_token, uid, expire_time
    CO->>API: GET associated devices (or /v1.0/devices)
    loop each device
        CO->>API: GET /status
        CO->>API: GET /functions (once)
        CO->>API: GET /specifications (once)
        CO->>API: GET shadow (if due)
    end
    CO-->>Init: data dict
    Init->>Init: async_cleanup_device_registry()
    Init->>P: forward setup for 10 platforms
    Init->>CO: schedule charge_controller.async_tick every 15 s
    CO->>R: async_update_issues(...) on state change
```

Key properties:

- Setup failures are separated: authentication → `ConfigEntryAuthFailed`; API/OS errors → `ConfigEntryNotReady` (retried by HA). **High**, `__init__.py:137-154`.
- Registry cleanup runs **only** after a successful, non-empty refresh and only detaches devices carrying the integration's own identifier. **High**, `__init__.py:99-125` + `tests/test_init.py::test_registry_cleanup_is_conservative`.
- The charge tick is registered with `async_track_time_interval` and unloaded with the entry. **High**, `__init__.py:161-167`.

### 3.4 Poll cycle

```mermaid
sequenceDiagram
    participant CO as Coordinator
    participant API as TuyaOpenApi
    participant D as TuyaDevice cache

    CO->>API: async_get_devices()
    API-->>CO: list[raw device]
    loop each raw device
        CO->>D: reuse known metadata or create
        CO->>API: GET /devices/{id}/status
        alt first time
            CO->>API: GET /functions
            CO->>API: GET /specifications
        end
        alt shadow enabled, online, due
            CO->>API: GET /v2.0/cloud/thing/{id}/shadow/properties
        end
    end
    CO->>CO: store _known = devices
    CO->>CO: update repairs if (api_denied, iot_denied, count) changed
    CO-->>Entities: async_update_listeners()
```

- Status is fetched **every** poll; static metadata (`functions`, `specifications`) is fetched only while missing. **High**, `coordinator.py:185-245`.
- Shadow refresh is throttled to `SHADOW_REFRESH_INTERVAL = 60 s`, and retried quickly while the shadow is still empty. **High**, `coordinator.py:247-273` + `tests/test_coordinator.py::test_shadow_is_throttled_within_refresh_interval`, `test_shadow_is_retried_while_empty`.
- A device-level API error marks only that device stale (`last_update_success = False`); the poll as a whole still succeeds. **High**, `coordinator.py:199-208` + `test_partial_device_error_keeps_device`.
- An unsupported legacy endpoint (`2003`/`2009`) is **expected** for IoT Core-only devices and does not mark them failed. **High**, `coordinator.py:189-198` + `test_unsupported_legacy_status_is_not_a_failure`.

### 3.5 Command path (DPS write)

```mermaid
sequenceDiagram
    participant E as Entity
    participant CO as Coordinator
    participant API as TuyaOpenApi
    participant R as Repairs

    E->>CO: async_send_command(device_id, code, value)
    CO->>API: POST /v1.0/devices/{id}/commands
    alt success
        CO->>R: clear command_not_authorized
        CO->>CO: async_request_refresh()
    else errno 1106
        CO->>R: create command_not_authorized
        CO-->>E: ServiceValidationError(command_not_authorized)
    else other API/connection error
        CO-->>E: HomeAssistantError(send_command_failed)
    end
```

**High**, `coordinator.py:292-321` + `tests/test_coordinator.py::test_denied_command_creates_repair_and_localized_error`, `test_successful_command_clears_repair`.

### 3.6 Charge-current write path

This is the most safety-critical path in the integration.

```mermaid
sequenceDiagram
    participant E as Number entity
    participant CO as Coordinator
    participant API as TuyaOpenApi
    participant SH as Thing shadow

    E->>CO: async_set_charge_current(id, requested)
    CO->>CO: check online, shadow success, age <= 120 s, levels present
    CO->>CO: pick_level(requested, allowed_levels)
    CO->>CO: acquire _charge_lock
    CO->>SH: re-check freshness inside lock
    CO->>SH: async_issue_shadow_property(x_charge_current, target)
    loop up to 8 attempts, 3 s apart
        CO->>SH: GET shadow
        alt value == target and time changed
            CO-->>E: target (success)
        end
    end
    CO-->>E: HomeAssistantError(charge_current_unconfirmed)
```

**High**, `coordinator.py:323-414` + `tests/test_charger_control.py`.

### 3.7 Camera HLS path

```mermaid
sequenceDiagram
    participant CAM as TuyaCamera
    participant API as TuyaOpenApi
    participant PX as TuyaStreamProxy
    participant TU as Tuya HLS upstream

    CAM->>API: POST /stream/actions/allocate {type: hls}
    API-->>CAM: signed playlist URL (never logged)
    CAM->>PX: register(device_id, coordinator)
    CAM-->>HA: local stable URL /api/tuya_project_cloud/stream/{token}/playlist.m3u8
    HA->>PX: GET playlist
    PX->>TU: GET signed playlist
    PX->>PX: rewrite segment/key URIs to local resource URLs
    PX-->>HA: rewritten playlist (sliding window, continuous sequence)
    HA->>PX: GET segment/key
    PX->>TU: GET segment/key
    PX->>PX: decrypt, strip audio, rebase timestamps
    PX-->>HA: MPEG-TS bytes
```

**High**, `camera.py:371-496`, `stream_proxy.py:574-1129` + `tests/test_stream_proxy.py`.

### 3.8 WebRTC path (experimental, opt-in)

```mermaid
sequenceDiagram
    participant CAM as TuyaCamera
    participant WR as TuyaWebRTCManager
    participant API as TuyaOpenApi
    participant MQTT as Tuya IPC MQTT
    participant CAMERA as Tuya camera

    CAM->>WR: async_prepare(device_id)
    WR->>API: GET /v1.0/devices/{id}/webrtc-configs
    WR->>API: POST /v1.0/iot-03/open-hub/access-config
    WR->>MQTT: CONNECT / SUBSCRIBE ipc topics
    HA->>WR: async_handle_offer(offer_sdp, session_id)
    WR->>MQTT: publish offer (+ candidates, closing candidate, resolution)
    MQTT->>CAMERA: offer
    CAMERA-->>MQTT: answer / candidates
    MQTT-->>WR: encrypted IPC message
    WR->>HA: WebRTCAnswer / WebRTCCandidate
```

**High** for the code path; **Medium** for Tuya-side reliability, because the option is explicitly marked experimental and defaults to off. `camera.py` disables the native hooks if `async_prepare` fails. **High**, `camera.py:232-242`.

---

## 4. Configuration and authentication

### 4.1 Initial config flow

`TuyaProjectCloudConfigFlow.async_step_user` asks for exactly three fields:

| Field | Type | Default | Validation |
|---|---|---|---|
| `access_id` | text, autocomplete off | — | trimmed; non-empty; no whitespace |
| `access_secret` | password, autocomplete off | — | trimmed; non-empty; no whitespace |
| `region` | select | `eu` | one of `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

Validation calls `TuyaOpenApi.async_validate()`, which fetches a token **and** the device list. This proves both authentication and API authorization before an entry is created. **High**, `config_flow.py:118-157`, `api.py:611-614`.

Credential hygiene:

- Pasted values are trimmed (`normalize_credentials`).
- Empty or whitespace-containing values produce `credentials_format` and **never reach the cloud**.
- The secret field is a masked password selector.
- Tests: `test_pasted_credentials_are_trimmed_before_validation`, `test_malformed_credentials_never_reach_the_cloud`, `test_the_secret_field_is_masked`.

Unique ID is the `access_id`; duplicate entries are aborted. The entry title is localized, e.g. `Tuya Cloud – Europe (Central)`.

### 4.2 Reauthentication

`async_step_reauth` always delegates to `async_step_reauth_confirm`; it **never** validates the stale data HA may pass in. The user must enter new credentials. On success, HA reloads the entry and updates the unique ID, aborting if another entry already uses the new `access_id`.

**High**, `config_flow.py:159-225` + `tests/test_config_flow.py::test_reauth_success_updates_credentials`, `test_reauth_invalid_auth_keeps_old_data`.

### 4.3 Options

Options are managed by `OptionsFlowWithReload`: saving reloads the entry.

| Option | Default | Range / effect | Level |
|---|---|---|---|
| `scan_interval` | 30 s | 10–900 s; status polling cadence | High |
| `enable_shadow` | `true` | Read IoT Core shadow; needed for charger values | High |
| `enable_camera` | `true` | Create camera entities | High |
| `enable_webrtc` | `false` | Experimental native WebRTC signalling | High |
| `enable_charge_control` | `true` | Create charge setpoint/target/averaging entities | High |
| `use_entity_categories` | `false` | Move config/diagnostic entities into HA categories | High |
| `normalize_units` | `false` | Normalize known Tuya units/device classes | High |

Disabling a platform makes its entities unavailable; it does not delete them or change entity IDs. **High**, `strings.json` options description and `config_flow.py:236-282`.

### 4.4 Identity and device-registry rules

- Device identifiers use only this integration's own domain (`tuya_project_cloud`, device id). The integration must not attach to or overwrite device entries owned by the official Tuya or Xtend Tuya integrations. **High**, `entity.py`, `tests/test_entities.py::test_device_info_uses_only_own_identifier`.
- Registry fields follow the official integration: product name → `model`, product ID → `model_id`, category as a localized description. **High**, `entity.py:18-60`, `device_description.py`.
- Entity names use `_attr_has_entity_name = True` and do not repeat the device name in the entity name. **High**, `tests/test_entities.py::test_main_entities_do_not_duplicate_device_name`.

---

## 5. Tuya OpenAPI client

All of this section is implemented in `api.py` and covered by `tests/test_api.py` unless stated otherwise.

### 5.1 Request signing

Tuya's canonical signature is reproduced exactly:

```text
body_hash = SHA256(body)                       # empty body → SHA256("")
string_to_sign = METHOD + "\n" + body_hash + "\n\n" + path
material = access_id + token? + timestamp + nonce + string_to_sign
sign = HMAC_SHA256(access_secret, material).hexdigest().upper()
```

- `timestamp` is milliseconds since epoch as a string.
- `nonce` is a random UUID4 hex string.
- Headers: `client_id`, `sign`, `sign_method: HMAC-SHA256`, `t`, `nonce`, optional `access_token`, optional `Content-Type: application/json`.
- JSON bodies are serialized compactly with `ensure_ascii=False`.

**High**, `api.py:162-223` + `test_sign_matches_canonical_form`, `test_sign_with_token_includes_token`.

> **Compatibility note:** the empty-body hash is the SHA-256 of an empty byte string (`e3b0c442…b855`). Any refactor of body serialization must preserve this exact value.

### 5.2 Token lifecycle

| Step | Behaviour | Level |
|---|---|---|
| Initial token | `GET /v1.0/token?grant_type=1`, unauthenticated | High |
| Stored fields | `access_token`, `refresh_token`, `uid`, `expires_at` | High |
| Expiry guard | token considered valid only while `now < expires_at - 60 s` | High |
| Minimum lifetime | `expires_at = now + max(expire_time, 90)` | High |
| Refresh | `GET /v1.0/token/{refresh_token}` (URL-encoded), rotates both tokens | High |
| Single-flight | refresh and initial fetch are protected by `_token_lock` | High |
| 401/403 | clear token, refresh once if possible, retry once, else auth error | High |
| errno 1010/1011 | same path as HTTP 401/403 | High |
| errno 1004/1005 or `"sign invalid"` | authentication error, no retry | High |

Tests: `test_get_token_and_cache`, `test_short_token_lifetime_is_clamped`, `test_concurrent_requests_share_one_token_refresh`, `test_refresh_token_stores_rotated_token`, `test_expired_token_response_uses_refresh_once`.

The `uid` from the token response is required for the IPC MQTT hub and for the user stream-allocation fallback. It is never logged.

### 5.3 Endpoint catalogue

All endpoints use the region base URL from `const.REGIONS`. "Auth" means a project access token unless stated otherwise.

| ID | Method | Path | Auth | Purpose |
|---|---|---|---|---|
| T0 | GET | `/v1.0/token?grant_type=1` | no | project token |
| T1 | GET | `/v1.0/token/{refresh_token}` | no | rotate token |
| D1 | GET | `/v1.0/iot-01/associated-users/devices?size=100[&last_row_key=…]` | yes | primary discovery |
| D2 | GET | `/v1.0/devices?page_no={n}&page_size=100` | yes | direct-project fallback |
| S1 | GET | `/v1.0/devices/{device_id}/status` | yes | DPS status |
| S2 | GET | `/v1.0/devices/{device_id}/functions` | yes | writable functions |
| S3 | GET | `/v1.0/devices/{device_id}/specifications` | yes | full DPS spec |
| C1 | POST | `/v1.0/devices/{device_id}/commands` | yes | DPS command |
| H1 | GET | `/v2.0/cloud/thing/{device_id}/shadow/properties` | yes | thing shadow |
| H2 | POST | `/v2.0/cloud/thing/{device_id}/shadow/properties/issue` | yes | shadow write |
| V1 | POST | `/v1.0/devices/{device_id}/stream/actions/allocate` | yes | stream allocation |
| V2 | POST | `/v1.0/users/{uid}/devices/{device_id}/stream/actions/allocate` | yes | fallback allocation |
| W1 | GET | `/v1.0/devices/{device_id}/webrtc-configs` | yes | WebRTC config |
| M1 | POST | `/v1.0/iot-03/open-hub/access-config` | yes | IPC MQTT hub |

### 5.4 Endpoint contracts

#### 5.4.1 Discovery — D1 (primary)

- Request: `size=100`; optional `last_row_key` cursor, URL-encoded.
- Response shape accepted: `result.devices[]` **or** `result.list[]`.
- Pagination: up to 20 pages; stops when `has_more` is not truthy, when no cursor is returned, or when the cursor repeats. If the cap is reached while more pages are still signalled, a fixed warning is logged; cursors and IDs are never logged (0.4.40, `test_associated_pagination_cap_is_logged`).
- Errors from this endpoint are remembered but do not abort discovery if the fallback can produce devices.

**High**, `api.py:377-410`, `test_device_pagination`, `test_device_pagination_accepts_list_and_devices`.

#### 5.4.2 Discovery — D2 (fallback)

- Used when D1 returned **no devices** (not merely when it raised).
- Request: `page_no` from 1 to 20, `page_size=100`.
- Response shape accepted: `result.list[]` **or** `result.devices[]`.
- Stops on `has_more` false; if `total` is an integer and `page * 100 < total`, continues. The same 20-page cap applies and logs a fixed warning when reached (0.4.40, `test_project_pagination_cap_is_logged`).
- Results are deduplicated by `id` (last occurrence wins).
- If both paths fail, the project error is raised first, then the associated error.

**High**, `api.py:412-451`, `test_project_device_fallback_on_empty_associated_list`, `test_project_device_fallback_deduplicates_ids`.

#### 5.4.3 Status — S1

- Response: `result[]` of `{code, value}` → dict `code → value`.
- Malformed entries without `code` are ignored.
- A missing `result` is an empty list. A `null` or non-list `result` raises `TuyaApiError` ("… response is malformed"), so only that device becomes stale (0.4.40, `test_malformed_payload_is_an_api_error`).
- Unsupported endpoint → `TuyaUnsupportedError` (errno 2003/2009), treated as "use shadow only".

**High**, `api.py:453-462`, `test_status_mapping`, `test_unsupported_endpoint_error`.

#### 5.4.4 Functions and specifications — S2/S3

- `functions`: `result.functions[]` → `TuyaFunction(code, type, values)`.
- `specifications`: merges `result.functions[]` and `result.status[]`; status entries are marked `is_status_spec=True`.
- `values` may arrive as a dict **or** as a JSON-encoded string; both are normalized.
- Only `.values.range` lists are treated as enum options.
- A `null` list is empty; a non-list `functions` or `status` value raises `TuyaApiError` ("malformed", 0.4.40).

**High**, `api.py:464-495`, `test_functions_mapping`, `test_functions_normalize_string_values`, `tests/test_select.py::test_enum_options_accept_lists_and_json_text`.

#### 5.4.5 Commands — C1

- Request body: `{"commands": [{"code": code, "value": value}]}`.
- HTTP success is necessary but not sufficient: callers must refresh and confirm state where safety matters.
- errno 1106 → `TuyaAuthorizationError`, surfaced as a repair and a localized validation error.
- 2003/2009 → `TuyaUnsupportedError`.

**High**, `api.py:497-502`, `test_send_command`, `test_authorization_error`.

#### 5.4.6 Thing shadow — H1/H2

- H1 response: `result.properties[]` of `{code, value, dp_id, time}` → `TuyaShadowProperty`.
- A `null` `properties` list is empty; a non-list value raises `TuyaApiError` ("malformed", 0.4.40).
- H2 body: `{"properties": "<compact JSON string of {code: value}>"}`. Tuya expects the inner value as a **string**, not an object.
- A successful H2 call only means the cloud accepted the request; the device may still reject or delay it. This is why the charge path reads the shadow back.

**High**, `api.py:504-537` + `tests/test_charger_control.py::test_write_is_confirmed_by_readback_and_touches_only_the_setpoint`.

#### 5.4.7 Stream allocation — V1/V2

- Request body: `{"type": "hls"}` or `{"type": "rtsp"}`.
- Response: `result.url`, a short-lived signed URL.
- V1 is always tried first.
- V2 is tried **only** if V1 fails with `TuyaUnsupportedError` or an API error whose `code == 404`, **and** a UID is available.
- Generic API errors do not trigger the fallback; this prevents retrying authorization failures against a second endpoint.

**High**, `api.py:539-576`, `test_stream_allocation`, `test_stream_allocation_user_fallback_once`, `test_stream_fallback_requires_uid`, `test_stream_fallback_not_used_for_generic_api_error`.

#### 5.4.8 WebRTC config — W1

- `GET /v1.0/devices/{device_id}/webrtc-configs` → `result` dict.
- The client validates that `auth` and `moto_id` are non-empty strings before use.
- Cached for `WEBRTC_CONFIG_TTL = 300 s` in `TuyaWebRTCManager`.
- The ICE server list is exposed to the frontend; the auth token is not.

**High**, `api.py:602-609`, `webrtc.py:247-328`, `tests/test_webrtc.py::test_prepare_fetches_config_once`, `test_client_configuration_contains_cloud_ice_servers`.

#### 5.4.9 IPC MQTT hub — M1

- Request body:
  - `uid`
  - `link_id = "tuya-iot-app-sdk-python." + uuid1()`
  - `link_type = "mqtt"`
  - `topics = "ipc"`
  - `msg_encrypted_version = "2.0"`
- Response: `result` dict containing broker credentials and expiry.
- The link-id prefix is deliberate: Tuya routes IPC downlink messages only to hubs opened with that SDK prefix.
- The config is cached with a bounded TTL derived from the server expiry.

**High**, `api.py:583-600`, `webrtc.py:67-84`, `tests/test_api.py::test_mqtt_config_uses_project_token_and_topic`, `tests/test_webrtc.py::test_mqtt_config_ttl_uses_server_expiry_with_bounds`.

### 5.5 Error model and code table

Exception hierarchy:

```text
TuyaApiError
├── TuyaAuthenticationError       (credentials, signature, token)
├── TuyaAuthorizationError        (project/API/command not authorized; carries errno)
├── TuyaUnsupportedError          (legacy endpoint not available; carries errno)
└── TuyaConnectionError           (network, timeout, 429/5xx; optional retry_after)
```

| Code | Meaning | Handling | Level |
|---|---|---|---|
| HTTP 401/403 | rejected request | clear token, one refresh + retry, else auth error | High |
| HTTP 429 | rate limited | honour `Retry-After` (clamped 0–60 s), retry once | High |
| HTTP 5xx | server error | retry once, then `TuyaConnectionError` | High |
| HTTP 4xx (other) | client error | `TuyaApiError(code=status)` | High |
| 1004/1005 | signature error | `TuyaAuthenticationError` | High |
| 1010 | token invalid | refresh once, then auth error | High |
| 1011 | access token expired | refresh once, then auth error | High |
| 1106 | permission denied | `TuyaAuthorizationError` → repair | High |
| 2003 | function not supported | `TuyaUnsupportedError` (expected on IoT Core-only devices) | High |
| 2009 | device not supported | `TuyaUnsupportedError` | High |
| 28841105 | API not authorized | `TuyaAuthorizationError` → repair | High |
| `"sign invalid"` | signature text | `TuyaAuthenticationError` | High |

### 5.6 Retry, rate limits and timeouts

- Every request has a **20 s total timeout**. **High**, `api.py:231`.
- Network/timeout/OS errors become `TuyaConnectionError`; invalid JSON becomes `TuyaApiError`.
- **429** retries exactly once; the delay is the larger of the parsed `Retry-After` and the server value, clamped to 0–60 s. **High**, `api.py:256-271`, `_retry_after`.
- **5xx** retries exactly once with no delay. **High**, `api.py:272-283`.
- **401/403 and 1010/1011** retry exactly once after a token refresh.
- There is **no general exponential backoff** in the API client. Backoff exists only in `ChargeController` for repeated charge-write failures (60 s doubling, capped at 300 s).
- The repository contains **no published Tuya quota numbers**. The integration assumes the documented OpenAPI behaviour and reacts to 429. Any statement about a specific requests-per-minute limit would be **Low** confidence and is intentionally omitted.

### 5.7 Discovery semantics and failure isolation

- Associated-user discovery is primary; the direct-project endpoint is an **additive fallback**, not a replacement.
- An empty associated list is treated as "fall back", not as "no devices".
- A partial device failure never discards the device: it is kept with `last_update_success = False` and becomes unavailable at entity level.
- An empty device list is a valid result. A successful poll with zero devices creates the `region_mismatch` issue (`repairs.async_update_issues`, `device_count == 0`); a poll with devices removes it. See §7.3 and §18.

**High** for the first three points; **High** for the last (code shows only the four issue types created in `repairs.py`).

---

## 6. Data model

### 6.1 Core dataclasses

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

`TuyaDevice` is mutable and reused across polls. Static metadata is cached in `_known`; status and shadow are replaced on refresh. **High**, `api.py:99-136`, `coordinator.py:103`, `coordinator.py:152-182`.

### 6.2 Coordinator data

`TuyaProjectCloudCoordinator.data` is `dict[device_id, TuyaDevice]`. Platforms read from it through `CoordinatorEntity`. Shadow freshness is tracked separately in `_last_shadow_refresh[device_id] = time.monotonic()` and exposed as `shadow_age(device_id)`.

### 6.3 Shadow sensor model

`ShadowSensorDescription` adds:

| Field | Meaning |
|---|---|
| `code` | shadow property code |
| `json_path` | path into a JSON-valued property |
| `scale` | multiplier applied to numeric values |
| `value_map` | optional raw → normalized mapping |

`shadow_value()` extracts and normalizes values; `shadow_firmware()` reads the firmware field for `DeviceInfo`. **High**, `shadow.py:34-42`, `shadow.py:160-260`, `tests/test_entities.py::test_shadow_sensors`.

### 6.4 Storage and persistence

The integration stores **no database and no files**. State lives in memory and in HA's config/entity/device registries. Charge target and averaging state use `RestoreNumber` / `RestoreEntity`, so HA's restore-state helper persists them. **High**, `number.py:225-260`, `switch.py:110-137`.

---

## 7. Coordinator, freshness and repairs

### 7.1 Polling cadence

| Data | Cadence | Condition | Level |
|---|---|---|---|
| Device list + status | `scan_interval` (default 30 s) | always | High |
| Functions | once per device | until non-empty | High |
| Specifications | once per device | until non-empty | High |
| Shadow | max once per 60 s | `enable_shadow`, online | High |
| Charge tick | every 15 s | averaging enabled per device | High |

`SHADOW_REFRESH_INTERVAL = 60` and the charge freshness window `CHARGE_SHADOW_STALE_AFTER = 120.0` are independent on purpose: the controller tolerates one missed shadow refresh before refusing to act. **High**, `const.py:38-40`, `coordinator.py:334-342`.

### 7.2 Availability

Entities are generally available only when the coordinator succeeded **and** the device is online and `last_update_success` is true. Shadow-backed entities additionally require a successful, recent shadow read. Charge entities require `age <= 120 s` and valid levels. **High**, `entity.py`, `number.py:174-186`, `tests/test_entities.py::test_stale_device_is_unavailable`, `test_shadow_sensors_unavailable_without_fresh_shadow`.

### 7.3 Repairs

Four issue types exist (`const.py:120-124`, `repairs.py`):

| Issue | Trigger | Cleared when |
|---|---|---|
| `api_not_authorized` | status/function call returns errno 28841105 | next poll without that error |
| `iot_core_not_authorized` | shadow call returns errno 28841105 | next poll without that error |
| `command_not_authorized` | command returns errno 1106 | successful command |
| `region_mismatch` | successful poll returns zero devices | next poll that returns at least one device |

Issues are created/deleted only when the tuple `(api_denied, iot_denied, device_count)` changes, avoiding registry churn. **High**, `coordinator.py:280-289`, `tests/test_coordinator.py::test_issues_are_written_only_on_state_change`.

`async_create_fix_flow` is intentionally informational and returns no flow. **High**, `repairs.py:17-23`, `tests/test_repairs.py::test_fix_flow_is_informational`.

### 7.4 Device-registry cleanup

`async_cleanup_device_registry` detaches registry devices that:

1. belong to this config entry,
2. carry this integration's own identifier,
3. are no longer present in a **successful, non-empty** coordinator result.

The implementation calls `async_update_device(..., remove_config_entry_id=entry.entry_id)`, so shared devices retain other config-entry associations and devices owned by the official Tuya or Xtend Tuya integrations are never touched. At setup, `async_migrate_legacy_device_identifiers()` removes only matching legacy `(tuya, device_id)` identifiers from existing devices and preserves all foreign config-entry associations. **High**, `__init__.py:99-125`, `tests/test_init.py::test_registry_cleanup_is_conservative`.

---

## 8. Entity model

### 8.1 Platform matrix

| Platform | Parallel updates | Entity sources | Notable rules |
|---|---:|---|---|
| `switch` | 1 | DPS switch codes; charge averaging | excludes light codes; `sd_format` disabled by default; categories opt-in |
| `binary_sensor` | 0 | Boolean DPS status codes | additive, read-only |
| `sensor` | — | DPS sensor codes, device-type sensor, interpreted sensors, shadow sensors | diagnostic by default for DPS codes |
| `number` | — | DPS integer numbers with valid ranges; charge setpoint/target | spec-driven min/max/step |
| `select` | 1 | two-option enum specs | only advertised options are writable |
| `light` | 1 | `LIGHT_CODES` | brightness/colour temperature where specified |
| `fan` | 1 | unique fan specs | no duplicate control codes |
| `climate` | 1 | verified enum specs | modes/presets/fan modes only from real enums |
| `cover` | 1 | cover control codes | position support |
| `camera` | 0 | camera categories or stream/status codes | RTSP/HLS selection, proxy, WebRTC opt-in |

`PARALLEL_UPDATES` is declared on every platform and checked by `tests/test_entities.py::test_all_platforms_declare_parallel_updates`.

### 8.2 Base entity and device info

`TuyaProjectCloudEntity` provides:

- coordinator binding and availability,
- `unique_id` construction from device ID + code,
- `DeviceInfo` with only the integration's own identifier,
- DPS read/write helpers that route writes through `coordinator.async_send_command`.

`TuyaShadowEntity` provides shadow value extraction and freshness-aware availability.

**High**, `entity.py`.

### 8.3 DPS mapping

`dps.py` maps verified codes to translation keys. Representative mappings:

| Code group | Examples | Entity |
|---|---|---|
| Sensors | `battery`, `humidity`, `pm25`, `co2`, `temperature`, `cur_power`, `add_ele`, `voltage`, `current`, `signal` | sensor |
| Switches | `switch`, `switch_1`, `onoff`, `enable`, `child_lock`, `basic_*`, `motion_*`, `ptz_*` | switch |
| Numbers | `countdown_1`, `basic_device_volume`, `volume`, `wireless_lowpower` | number |
| Lights | `switch_led`, `led_switch`, `light`, `switch_light` | light |
| Controls | `control`, `control_2`, `switch` | fan/climate/cover depending on spec |

Integer ranges are taken only from a validated specification where `min < max` and `step > 0`. **High**, `dps.py:49-66`, `tests/test_entities.py::test_range_normalization_is_spec_only`.

### 8.4 Interpretation and units

`interpret.py` applies scaling only to codes whose integer semantics were verified against the official Tuya integration. Interpretation is captured at entity setup so later spec changes cannot make metadata and values drift apart.

- Unknown or calibration codes stay raw.
- Invalid scales keep raw metadata.
- Extended interpretations are opt-in and unit-safe.

**High**, `interpret.py`, `tests/test_interpretation.py`.

`normalize_units` optionally canonicalizes Tuya unit aliases (`c` → `°C`, `kw` → `kW`, `ug/m3` → `µg/m³`, …). It is off by default because it changes displayed values. **High**, `utils.py:55-87`, `tests/test_utils.py::test_normalize_unit_maps_common_tuya_aliases`.

### 8.5 Shadow sensors

`CHARGER_SHADOW_SENSORS` contains 32 descriptions. They appear only when the device actually reports the underlying property or JSON field. Groups:

| Group | Keys |
|---|---|
| State | `work_state`, `work_state_debug`, `charge_mode`, `plug_and_charge`, `nfc_authorization`, `earth_free_option`, `earthing_action`, `product_variant` |
| Electrical | `voltage_l1..3`, `current_l1..3`, `power`, `phase_power_l1..3`, `cp_voltage`, `temperature` |
| Energy | `energy_session`, `energy_total`, `last_session_energy`, `last_session_duration`, `session_duration` |
| Configuration/diagnostics | `charge_current`, `max_current_cfg`, `firmware`, `rcd_type`, `heartbeat`, `last_session_start`, `last_alarm`, `last_alarm_time` |

Scaling examples: `x_metrics` L1/L2/L3 voltage ×0.1, current ×0.1, power ×0.1, session energy ×0.1; `x_charger_info.e` ×0.1. Enum values are mapped to translated states (`WORK_STATE_LABELS`, `DEBUG_STATES`, `ON_OFF_MAP`). **High**, `shadow.py:44-260`, `tests/test_entities.py::test_extended_shadow_sensors_are_additive`.

### 8.6 Additive discovery

`DynamicEntityAdder` keeps a set of unique IDs and registers a coordinator listener. New devices or newly arriving shadow data can add entities **without touching existing unique IDs**. **High**, `discovery.py`, `tests/test_entities.py::test_platforms_add_devices_discovered_later`, `test_shadow_sensors_appear_when_shadow_arrives`.

---

## 9. Charge-current control

### 9.1 Allowed levels and installation limit

The `dé EV Charger` reports:

- `x_adjust_current` — read-only list of allowed levels, e.g. `[6, 8, 10, 13, 16]`;
- `x_max_current_cfg` — installation limit;
- `x_charge_current` — the writable setpoint.

`allowed_levels()` parses the list, sorts it, and caps it by the installation limit. `pick_level()` rounds a request **down** to an allowed level and never exceeds the request. A value below the lowest level is rejected before any write.

**High**, `charger_control.py`, `tests/test_charger_control.py::test_levels_are_parsed_sorted_and_capped_by_the_installation_limit`, `test_requests_round_down_and_never_exceed_the_request`.

### 9.2 Write path invariants

`coordinator.async_set_charge_current` enforces, in order:

1. device exists, is online, shadow read succeeded, shadow age ≤ 120 s, charge control supported;
2. requested value maps to an allowed level (otherwise `ServiceValidationError`);
3. a per-coordinator lock serialises writes;
4. freshness is re-checked **inside** the lock;
5. if the current setpoint already equals the target, nothing is written;
6. only `x_charge_current` is issued;
7. the write is confirmed by polling the shadow up to 8 times, 3 s apart;
8. confirmation requires the value **and** a changed shadow `time`, so a stale echo cannot count as success;
9. otherwise `charge_current_unconfirmed` is raised.

**High**, `coordinator.py:323-414`, `tests/test_charger_control.py` (all cases).

### 9.3 Averaging controller (dither)

Purpose: the charger only accepts coarse levels. Rounding down loses available power. `ChargeDither` alternates between the two neighbouring levels so that the time-weighted mean current follows the fine target. It is an error-diffusion (sigma-delta) scheme in amperes.

| Parameter | Value | Meaning |
|---|---:|---|
| `DITHER_TICK` | 15 s | controller step |
| `DITHER_MIN_DWELL` | 90 s | minimum time between upward changes |
| `DITHER_HYSTERESIS` | 0.15 A | dead band near a level |
| stale threshold | 120 s | hold when shadow is stale |
| backoff | 60 s × 2^(n−1), max 300 s | after failed writes |

Rules:

- no credit accumulates while not charging (`x_work_state == 300` means charging);
- stepping **down** is allowed immediately when the target was lowered below the current level;
- credit is bounded to `span × min_dwell × 1.5`;
- dwell applies to upward changes; `_guarded()` holds otherwise;
- the only write is `coordinator.async_set_charge_current`;
- failures back off and keep the last confirmed level;
- a busy charge lock skips the tick.

**High**, `charge_controller.py`, `tests/test_charge_controller.py`.

### 9.4 Charge entities

| Entity | Unique-ID suffix | Behaviour |
|---|---|---|
| Charge current (setpoint) | `_shadow_charge_current_control` | writes a level, confirmed by readback; attributes expose `allowed_levels` |
| Charge target | `_shadow_charge_current_target` | fine target; with averaging off rounds down and writes once; with averaging on only stores the target |
| Charge averaging | `_shadow_charge_averaging` | enables/disables dithering; restores state but never writes at startup |

All three are additive and only created when the device supports charge control and the option is enabled. **High**, `number.py:138-307`, `switch.py:110-160`, `tests/test_charge_controller.py::test_averaging_switch_is_additive_and_defaults_to_off`.

---

## 10. Camera subsystem

### 10.1 Transport selection

`_prefers_hls(device)` returns true only for **reported** low-power state:

- if `wireless_lowpower` is present, its explicit value decides (`False` wins);
- otherwise both `wireless_awake` and `wireless_powermode` must be present.

Capability-only presence is **not** enough. This is a deliberate correction after mains pan/tilt cameras were wrongly routed to a black 1080p HLS main stream. **High**, `camera.py:355-369`, `tests/test_camera.py::test_low_power_function_codes_do_not_select_hls_proxy`, `test_single_power_code_keeps_rtsp_for_still_images`.

Path decision:

| Device | Preferred | Alternate | Still image |
|---|---|---|---|
| Mains camera | RTSP | HLS | fresh direct allocation |
| Battery camera | HLS via proxy | RTSP | fresh direct allocation |
| Any camera with both allocations failing | local proxy URL if registered | — | `None` |

**High**, `camera.py:393-420`.

### 10.2 Direct RTSP and renewal

- The observed RTSP allocation expires after roughly five minutes; the integration renews proactively after **240 s**. **High**, `camera.py:74-77`.
- A failed source is renewed at most once per **10 s**. **High**, `camera.py:70-72`.
- HA's `Stream.stop()` is bounded to **2 s** so a wedged worker cannot hold HA's stream lock. **High**, `camera.py:79-83`, `tests/test_camera.py::test_blocked_stream_stop_cannot_stall_a_new_stream`.
- `preload_stream` is enabled per camera to avoid HA's blocking stop path. **High**, `camera.py:180-195`, `test_camera_enables_stream_preload_when_added`.

### 10.3 HLS proxy

Local route: `/api/tuya_project_cloud/stream/{token}/…`.

Properties:

| Property | Value | Level |
|---|---|---|
| Allocation TTL | 30 s | High |
| Resource URL TTL | 600 s | High |
| Cached body TTL | 60 s | High |
| Failure cooldown | 10 s | High |
| Fetch timeout | 15 s | High |
| Max redirects | 3 | High |
| Max playlist | 2 MiB | High |
| Max key | 4 KiB | High |
| Max segment | 32 MiB | High |
| Sliding window | 4 segments | High |
| Stale playlist timeout | 2 s | High |

Security and correctness rules:

- Only `http`/`https` URLs to public hosts are fetched. `localhost`, `.local`, `.internal`, `.lan`, `.home.arpa`, numeric/hex IPv4 short forms, private/loopback/link-local/reserved IPs and IPv4-mapped IPv6 are refused. **High**, `stream_proxy.py:94-121`, `tests/test_proxy_security.py`.
- Redirects are followed manually, each hop re-checked. **High**.
- Bodies are read with hard size limits. **High**.
- Upstream URLs and keys are never logged. **High**, `tests/test_stream_proxy.py::test_proxy_never_logs_upstream_urls_or_keys`.
- Responses carry `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`. **High**, `tests/test_proxy_security.py::test_all_proxy_responses_carry_security_headers`.
- Tokens are opaque and stable per device across reloads, so an in-flight worker keeps a valid URL. **High**, `stream_proxy.py:282-300`, `tests/test_stream_proxy.py::test_register_reuses_token_after_reload`.

### 10.4 MPEG-TS processing (`hls_ts.py`)

The proxy does more than forward bytes:

- **AES-CBC decryption/encryption** for encrypted segments, including partial-block tails.
- **Audio stripping** by rewriting the PMT and nulling audio packets, with CRC handling for Tuya's sometimes-broken sections.
- **Timestamp rebasing** so consecutive Tuya allocations present a continuous DTS timeline to FFmpeg.
- **PCR and 33-bit wraparound** handling.
- **Video-config fingerprinting** to avoid pinning a lone main-stream fragment.

**High**, `hls_ts.py`, `tests/test_hls_ts.py` (21 tests), `tests/test_stream_proxy.py` (many rebase/format cases).

### 10.5 WebRTC

- Disabled by default (`DEFAULT_ENABLE_WEBRTC = False`).
- `async_prepare` fetches the camera config, validates `auth`/`moto_id`, and connects the IPC MQTT hub.
- If preparation fails, the camera disables the native hooks and HA's normal provider/HLS fallback remains available. **High**, `camera.py:232-242`, `tests/test_camera.py::test_webrtc_prepare_failure_delegates_to_ha_provider`.
- Offers are stripped of candidates and extmap, then candidates are re-added as complete SDP lines. A closing candidate and a resolution message are sent because Tuya ignores offers without them. **High**, `webrtc.py:659-756`.
- Answers and candidates arrive as encrypted IPC messages and are delivered in order. **High**, `tests/test_webrtc.py`.
- If no answer arrives within 5 s, the session is closed. **High**, `webrtc.py:758-768`.

> **Status:** experimental. The README and options text say so explicitly. Do not present it as a supported default transport.

### 10.6 Known camera failure modes and mitigations

| Failure | Mitigation | Evidence |
|---|---|---|
| Signed HLS session freezes after ~40 s | renew allocation before TTL (30 s) and on frozen playlist | `stream_proxy.py` constants; changelog 0.4.15–0.4.18 |
| HA worker retries an expired URL forever | explicit `update_source()` + bounded stop | `camera.py`; changelog 0.4.1 |
| Black 1080p HLS main stream on mains pan/tilt | prefer RTSP; filter main-stream fragments | `camera.py`; changelog 0.4.30 |
| DTS jumps at allocation boundaries | per-generation rebase with playlist order | `stream_proxy.py`; changelog 0.4.17–0.4.24 |
| Audio packets break the player | strip audio from encrypted segments | `hls_ts.py`; changelog 0.4.9–0.4.10 |
| Reload invalidates a running worker's URL | stable device token survives reload | `stream_proxy.py`; changelog 0.4.14 |

---

## 11. Home Assistant integration surfaces

### 11.1 Setup and unload

- Setup forwards all ten platforms.
- Unload unloads platforms, unregisters the coordinator's proxy routes and closes the WebRTC manager.
- Entry removal deletes all repair issues belonging to the entry.

**High**, `__init__.py:128-195`, `tests/test_init.py`.

### 11.2 Service: `tuya_project_cloud.get_device_status`

| Field | Required | Default | Meaning |
|---|---|---|---|
| `device_id` | yes | — | Tuya device ID |
| `include_shadow` | no | `false` | include redacted shadow properties |

The service is **read-only** and returns cached data. It never contacts the device. Unknown devices raise `device_not_found`. Values are passed through `redact_value`. **High**, `__init__.py:55-96`, `services.yaml`, `tests/test_init.py::test_status_service_is_read_only_and_redacted`.

### 11.3 Diagnostics

`diagnostics.py` provides config-entry and device diagnostics with:

- no entity IDs, names or pictures in the entity summary;
- pseudonymised device IDs (`sha256(...)[:12]`);
- redacted options and values;
- no specification metadata that could leak identifiers.

**High**, `diagnostics.py`, `tests/test_diagnostics.py`.

### 11.4 Repairs

See §7.3. Repairs are informational; there is no automated fix flow. **High**.

### 11.5 Translations

- `strings.json` and `translations/en.json` must be identical (tested).
- All entity keys, charger states, error messages and form fields must be translated (tested).
- DE and EN are complete; other languages are not shipped.
- Unknown DPS codes are labelled with their code rather than an invented name.

**High**, `tests/test_translations.py` (15 tests).

### 11.6 Quality Scale position

There is **no `quality_scale.yaml`** in the integration (verified: `Test-Path` false). Therefore the integration does not claim any Quality Scale tier.

Assessment against the public HA Quality Scale (external framework; **Medium** confidence because tiers evolve):

| Requirement area | Status | Note |
|---|---|---|
| Config flow | met | user + reauth + options |
| Unique config entry | met | `access_id` |
| Reauthentication | met | explicit reauth flow |
| Diagnostics | met | redacted entry/device diagnostics |
| Repairs | met | four issue types |
| Entity/device registry | met | stable IDs, own integration identifiers only |
| Translations | partial | DE/EN only |
| Tests | strong | 441 tests, but no coverage percentage gate |
| Quality scale file | missing | no declared tier |
| Discovery | not applicable | cloud project credentials required |

**Conclusion:** would likely satisfy **Bronze**, and much of **Silver**, but the claim is not made and should not be made without adding `quality_scale.yaml` and reviewing each rule.

---

## 12. Error-handling matrix

| Situation | Detection | User-visible result | Recovery | Level |
|---|---|---|---|---|
| Wrong credentials | token request fails | `invalid_auth` in form; `ConfigEntryAuthFailed` at setup | reauth | High |
| Unreachable cloud | `ClientError`/timeout | `cannot_connect` in form; `ConfigEntryNotReady` | HA retry | High |
| Expired token | 401/403 or 1010/1011 | none (transparent) | one refresh + retry | High |
| Rate limited | HTTP 429 | none (transparent) | wait `Retry-After`, one retry | High |
| Server error | HTTP 5xx | none (transparent) | one retry | High |
| API not authorized | errno 28841105 | repair `api_not_authorized` | enable API in Tuya console | High |
| IoT Core not authorized | errno 28841105 on shadow | repair `iot_core_not_authorized` | enable IoT Core | High |
| Command denied | errno 1106 | repair + `command_not_authorized` | grant permission | High |
| Device offline | `online=false` | entities unavailable | next poll | High |
| Partial status failure | exception per device | device unavailable, others fine | next poll | High |
| Legacy endpoint unsupported | errno 2003/2009 | none; shadow path used | — | High |
| Charge shadow stale | age > 120 s | `charge_control_unavailable` | wait for refresh | High |
| Charge target invalid | below lowest level | `charge_current_invalid` with placeholders | choose valid value | High |
| Charge write unconfirmed | 8×3 s readback fails | `charge_current_unconfirmed` | value may still apply; check sensor | High |
| Proxy upstream refused | SSRF check | 404/empty | — | High |
| WebRTC prepare fails | config/MQTT error | native hooks disabled; HLS remains | — | High |

---

## 13. Security and privacy

### 13.1 Secret handling

| Secret | Storage | Exposure |
|---|---|---|
| `access_id` | config entry | used in signature and headers; not logged |
| `access_secret` | config entry | HMAC key only; masked in UI; never logged |
| access/refresh token | memory | headers only; never logged |
| `uid` | memory | MQTT config/stream fallback; never logged |
| stream URL / key | memory | proxy only; never logged or exposed as entity attribute |
| device ID | coordinator data | pseudonymised in logs/diagnostics; exposed only in the service input/output contract |

**High**, `utils.py:90-127`, `stream_proxy.py` logging, `diagnostics.py`.

### 13.2 Logging discipline

- Log messages use `error_label(err)` (`TypeName(code=…)`) instead of raw Tuya messages.
- Device IDs are replaced by `sha256(id)[:12]`.
- URLs are redacted by key fragment and by regex.
- A regression test asserts that renewal logs contain no URL or device ID.

**High**, `utils.py`, `tests/test_coordinator.py::test_log_messages_do_not_contain_raw_device_id`, `tests/test_camera.py::test_renewal_logs_no_url_or_device_id`.

### 13.3 Proxy hardening

The proxy treats Tuya playlists as **untrusted remote input**:

- scheme allow-list (`http`/`https`);
- public-host allow-list, including numeric/hex IPv4 and IPv4-mapped IPv6 handling;
- manual redirect following with per-hop re-check;
- body size limits;
- no credential forwarding to arbitrary hosts (the proxy fetches the signed URL as-is, but never adds its own credentials);
- security headers on every response;
- opaque local tokens instead of upstream URLs in HA state.

**High**, `stream_proxy.py`, `tests/test_proxy_security.py` (39 tests).

### 13.4 Residual security risks

| Risk | Severity | Mitigation | Level |
|---|---|---|---|
| DNS name resolves to a private address after the check | Medium | documented limitation: resolved DNS names are not re-checked | Medium |
| Local proxy endpoint has no additional auth beyond HA's own | Low–Medium | HA authentication and opaque unguessable tokens | Medium |
| Secrets live in HA's config entry (encrypted by HA) | Low | standard HA practice; masked UI | High |
| WebRTC config/auth values handled in memory | Low | not logged; validated; opt-in | High |
| Cloud dependency: Tuya can change endpoints/behaviour | Medium | defensive parsing, fallbacks, tests | Medium |

The DNS rebinding gap is explicitly documented in the code comment and `SECURITY.md`; it should be treated as a known limitation, not a surprise.

---

## 14. Performance and limits

### 14.1 API load model

Per poll, with `N` devices:

- 1 discovery request (plus paging),
- `N` status requests,
- up to `N` shadow requests, but each device at most once per 60 s,
- functions/specifications only until cached.

At the default 30 s interval, a 9-device project performs roughly 9 status calls per 30 s, plus discovery, plus at most 9 shadow calls per 60 s. This is a **Low/Medium** estimate; the exact Tuya quota is not documented in the repository.

### 14.2 Caches and TTLs

| Cache | TTL | Effect |
|---|---|---|
| Token | until `expires_at - 60 s` | avoids a token call per request |
| Functions/specs | until non-empty | one-time metadata cost |
| Shadow | 60 s | bounds charger polling |
| Stream allocation | 30 s | renews before Tuya's ~40 s freeze |
| Proxy resource URL | 600 s | allows segment replay |
| Proxy body | 60 s | bounds memory |
| WebRTC config | 300 s | avoids repeated config calls |
| MQTT config | server expiry, bounded | avoids reconnect churn |

### 14.3 Measured behaviour (from changelog, not reproducible here)

- **0.4.28 soak:** 12 minutes, 35/36 video samples at 640×360 with `readyState=4`, media time advancing 680.74 s over 681 s wall time, 0 resets, 0 stalls. **Medium** (measured live, documented in changelog).
- **0.4.26 diagnosis:** apparent 30 s stream stops were caused by a background browser tab being throttled, triggering HA's `OUTPUT_IDLE_TIMEOUT = 30`; not an integration defect. **Medium**.
- **HLS throughput fix:** the proxy previously admitted only about one fresh segment per refresh, roughly a quarter of the required rate; the fix admits every fresh segment. **Medium** (changelog 0.4.28).

> These numbers are historical evidence, not a benchmark guarantee. Re-measure on the target installation before making performance claims.

---

## 15. Test strategy and coverage

### 15.1 Inventory

441 tests across 21 test modules plus `conftest.py` at the baseline. The suite is run with `pytest-homeassistant-custom-component`. Counts are the pytest collection (`pytest --collect-only -q`), which includes parametrised cases.

| File | Tests | Focus |
|---|---:|---|
| `test_api.py` | 47 | signing, token, retry, discovery, streams, pagination caps, malformed payloads |
| `test_camera.py` | 55 | transport selection, renewal, WebRTC delegation, still images |
| `test_stream_proxy.py` | 50 | playlist rewriting, rebase, caching, security |
| `test_coordinator.py` | 26 | polling, freshness, repairs, localization |
| `test_entities.py` | 47 | platforms, DPS mapping, shadow sensors, categories |
| `test_charge_controller.py` | 23 | dither math, dwell, saturation, backoff |
| `test_charger_control.py` | 23 | levels, limits, confirmed writes |
| `test_hls_ts.py` | 21 | TS timestamps, AES, audio stripping |
| `test_webrtc.py` | 9 | MQTT, offers, answers, candidates |
| `test_webrtc_sdp.py` | 6 | SDP normalisation |
| `test_proxy_security.py` | 39 | SSRF, redirects, size limits, headers |
| `test_config_flow.py` | 17 | user/reauth/options |
| `test_init.py` | 11 | setup, unload, service, cleanup |
| `test_repairs.py` | 3 | issue lifecycle |
| `test_diagnostics.py` | 5 | redaction |
| `test_translations.py` | 15 | key completeness |
| `test_interpretation.py` | 25 | scaling/units |
| `test_select.py` | 4 | enum options |
| `test_utils.py` | 6 | redaction, labels, units |
| `test_device_description.py` | 5 | categories, device info |
| `test_room_sensor.py` | 4 | room sensor scaling |
| `conftest.py` | — | fixtures |

Sum of the table: 441, matching the run result (`441 passed`).

### 15.2 Risk-to-test mapping

| Risk | Tests |
|---|---|
| Signature/token regression | `test_sign_*`, `test_get_token_*`, `test_concurrent_requests_share_one_token_refresh` |
| Retry storm / quota | `test_429_retries_once_before_connection_error`, `test_http_5xx_retries_once_then_connection_error` |
| Discovery misses devices | `test_project_device_fallback_*` |
| Accidental charger over-current | `test_charger_control.py` (23), `test_charge_controller.py` (23) |
| Stale shadow write | `test_stale_shadow_is_refused`, `test_controller_holds_when_offline_or_stale` |
| Stream URL leak | `test_proxy_never_logs_upstream_urls_or_keys`, `test_renewal_logs_no_url_or_device_id` |
| SSRF | `test_proxy_security.py` |
| Entity identity drift | `test_device_info_*`, `test_light_code_selection_is_stable` |
| Localization gaps | `test_translations.py` |
| HLS timestamp corruption | `test_stream_proxy.py` rebase cases, `test_hls_ts.py` |

### 15.3 Mocking approach

Tests use `pytest-homeassistant-custom-component` and mock at the aiohttp/API boundary. This keeps entity and coordinator logic real while avoiding live Tuya calls. There is no recorded-fixture suite of raw Tuya responses; response shapes are constructed per test. **High** (visible in test code).

### 15.4 Test gaps

| Gap | Impact | Level |
|---|---|---|
| No live contract tests against Tuya | API shape changes are caught only in production | Medium |
| No coverage threshold in CI | Regressions in untested branches possible | Medium |
| `region_mismatch` issue is not exercised end-to-end | Dead-ish code path | High |
| WebRTC path tested with mocks only | Experimental reliability unknown | Medium |
| No performance/soak test in CI | Stream regressions need manual soaks | Medium |
| No HA Quality Scale rule tests | Tier claims unverified | Medium |

---

## 16. Lessons learned

These are extracted from `CHANGELOG.md` and corroborated by code/tests where possible.

1. **A cloud "success" is not a device state change.** Commands and shadow writes must be confirmed by reading state back. The charge path requires both the value and a changed shadow timestamp. **High.**
2. **Retry without bounds is a denial-of-service against yourself.** Token refresh, 429 and 5xx are all single-flight or single-retry. **High.**
3. **Discovery needs more than one source of truth.** Associated-user and direct-project endpoints see different device sets; the fallback is additive and deduplicated. **High.**
4. **HLS from a cloud provider is not a stable stream.** Signed URLs expire, playlists freeze, segments repeat, and DTS jumps at allocation boundaries. The proxy must own identity, renewal and timeline continuity. **High.**
5. **Measure the player, not the playlist.** Several early fixes looked correct in the playlist but failed in the browser; the decisive evidence was decoded frames, brightness and advancing media time. **Medium.**
6. **Do not infer device capability from a single DPS code.** `wireless_powermode` can be a capability on a mains camera. Require reported state, and prefer explicit `False`. **High.**
7. **Background tabs lie.** A CDP harness without `Page.bringToFront` caused throttling that looked like a stream bug. **Medium.**
8. **Stable identifiers are a product feature.** Reloads, renames and platform changes must not alter entity/device identity. Every release risk section repeats this. **High.**
9. **Redaction must be structural, not ad-hoc.** Key-fragment matching plus URL regex catches variants (`AccessToken`, `hls_url_signed`, `M3U8`). **High.**
10. **A local proxy is an attack surface.** Treat remote playlists as untrusted input: scheme/host allow-lists, checked redirects, size limits, security headers. **High.**

---

## 17. Quality assessment

Scale: **A** excellent, **B** good with known gaps, **C** adequate, **D** weak, **E** unacceptable.

| Dimension | Grade | Rationale |
|---|---|---|
| Functional scope | **A−** | Ten platforms, charger control, two camera transports, diagnostics/repairs/services. |
| API correctness and resilience | **B+** | Careful signing, pagination, token rotation, bounded retries; still dependent on undocumented Tuya behaviour. |
| Security | **B** | Strong redaction and proxy hardening; residual DNS-rebinding and local-endpoint considerations. |
| Test depth | **A−** | 441 tests, strong regression coverage for real bugs; no live contract or coverage gate. |
| HA integration quality | **B+** | Config/reauth/options, diagnostics, repairs, translations, registry hygiene; no Quality Scale file. |
| Documentation | **B** | This reference is comprehensive; older docs are stale and partly contradictory. |
| Maintainability | **B+** | Clear module boundaries, typed dataclasses, comments explain *why*; some very large modules (`stream_proxy.py`, `webrtc.py`). |
| Operability | **B** | Good diagnostics and repairs; stream debugging still requires live probing. |
| **Overall** | **B** | Production-capable for the verified fleet, not yet a formally certified HA integration. |

---

## 18. Gap analysis

| # | Gap | Evidence | Impact | Priority | Recommended action |
|---|---|---|---|---|---|
| G1 | No `quality_scale.yaml` | file absent | Cannot claim a tier; marketplace review friction | High | Add and validate against current HA rules |
| G2 | `docs/architektur.md` is dated 2026-11-27 and lists 308 tests / older platform set | doc header, §8 | Misleads new developers | High | Mark historical or update; point to this reference |
| G3 | ~~`region_mismatch` repair is never created~~ (stale statement) | `repairs.py:61-72` creates it when `device_count == 0`; `coordinator.py:280-289` | None; the documentation was wrong | Closed | Corrected in 0.4.40; no code change needed |
| G4 | DNS rebinding not re-checked after resolution | `stream_proxy.is_allowed_upstream` comment | Theoretical SSRF to internal hosts | Medium | Resolve and validate IPs before connect, or pin the resolved address |
| G5 | Local proxy has no per-client rate limit | `stream_proxy.py` | A local abuser could amplify upstream requests | Low–Medium | Add a simple token-bucket per token/IP |
| G6 | WebRTC experimental and mock-tested only | option default false; `tests/test_webrtc.py` | Unpredictable on other camera models | Medium | Keep opt-in; collect field reports; add live test notes |
| G7 | Only DE/EN translations | `translations/` | Non-DE/EN users see English fallback | Low | Accept community translations |
| G8 | No live Tuya contract tests | test design | Silent API drift | Medium | Add a scheduled, credential-gated smoke test outside CI |
| G9 | No coverage threshold | CI workflows | Untested branches can slip | Medium | Add `pytest --cov` with a realistic floor |
| G10 | `docs/machbarkeit.md` and `docs/api-testplan.md` describe 2026-11-27 experiments | doc headers | Historical, not current reference | Low | Keep as history, label clearly |
| G11 | `stream_proxy.py` and `webrtc.py` are large | line counts | Harder review and onboarding | Low | Extract playlist/TS and MQTT/session modules when touched |
| G12 | No config-entry migration path | `VERSION = 1`, no `async_migrate_entry` | Future schema changes need care | Low | Add migration when the first schema change lands |
| G13 | Device detachment relies on successful non-empty poll | `async_cleanup_device_registry` | Safe, but a permanently empty project never detaches stale entries | Low | Document; consider an explicit user action |

### 18.1 Documented contradictions resolved here

| Older statement | Current reality | Source |
|---|---|---|
| `docs/architektur.md`: "308 tests" | 431 tests at 0.4.39 | test run, changelog |
| `docs/architektur.md`: platform list without fan/binary sensor | 10 platforms including fan and binary sensor | `const.PLATFORMS` |
| `docs/architektur.md`: camera main path HLS | Mains cameras use RTSP; HLS proxy for battery/fallback | `camera.py`, changelog 0.4.30 |
| README/options: "HLS" only | RTSP + HLS + optional WebRTC | `camera.py`, `webrtc.py` |

---

## 19. Prioritized audit report

### P0 — must fix before the next feature release

None. No data-loss, secret-leak or destructive-write defect was found in 0.4.39.

### P1 — fix in the next maintenance window

1. **G1 Quality Scale file.** Add `quality_scale.yaml`, run `hassfest`, and either claim Bronze or document why not.
2. **G3 region mismatch repair.** Closed: the issue is already created for a successful zero-device poll (see §18).
3. **G2 stale architecture doc.** Add a prominent "historical" banner and a link to this reference, or update the test count and platform list.

### P2 — plan and schedule

4. **G4 DNS rebinding.** Resolve hostnames and validate every resolved address before connecting; keep the existing string checks as a first line.
5. **G8 live contract smoke test.** A manual/scheduled job with real credentials that exercises token, discovery, status, shadow and allocation.
6. **G9 coverage gate.** Start with a floor equal to today's coverage, then ratchet.
7. **G6 WebRTC field validation.** Collect camera models and outcomes; keep the option off by default until a second model works.

### P3 — opportunistic

8. **G5 proxy rate limiting.**
9. **G7 additional translations.**
10. **G11 module split** when `stream_proxy.py` or `webrtc.py` is next modified.
11. **G12 migration scaffolding** with the next config schema change.

### Audit conclusion

The integration is **well above the typical custom-integration baseline**. Its strongest properties are the safety-first charger path, the depth of stream regression tests, and the consistency of redaction. Its weakest properties are formal HA quality certification, the stale older documentation, and the unavoidable dependence on reverse-engineered Tuya cloud behaviour. **Recommendation: approve for continued production use; address P1 before advertising a Quality Scale tier.**

---

## 20. Evidence appendix

### 20.1 Primary code references

| Topic | File |
|---|---|
| Signing, token, endpoints, retries | `api.py` |
| Endpoint constants, regions, error codes | `const.py` |
| Polling, freshness, repairs, charge confirmation | `coordinator.py` |
| Config/reauth/options | `config_flow.py` |
| Setup/unload/service/registry cleanup | `__init__.py` |
| Entity base and device info | `entity.py` |
| Dynamic entity addition | `discovery.py` |
| DPS descriptions | `dps.py` |
| Integer interpretation | `interpret.py` |
| Shadow sensors | `shadow.py` |
| Category labels | `device_description.py` |
| Redaction/helpers | `utils.py` |
| Charge safety | `charger_control.py` |
| Charge averaging | `charge_controller.py` |
| Camera transport | `camera.py` |
| HLS proxy | `stream_proxy.py` |
| MPEG-TS helpers | `hls_ts.py` |
| WebRTC | `webrtc.py`, `webrtc_sdp.py` |
| Diagnostics/repairs | `diagnostics.py`, `repairs.py` |

### 20.2 Test references

`tests/test_api.py`, `test_camera.py`, `test_charge_controller.py`, `test_charger_control.py`, `test_config_flow.py`, `test_coordinator.py`, `test_device_description.py`, `test_diagnostics.py`, `test_entities.py`, `test_hls_ts.py`, `test_init.py`, `test_interpretation.py`, `test_proxy_security.py`, `test_repairs.py`, `test_room_sensor.py`, `test_select.py`, `test_stream_proxy.py`, `test_translations.py`, `test_utils.py`, `test_webrtc_sdp.py`, `test_webrtc.py`.

### 20.3 Documentation and history

- `CHANGELOG.md` / `CHANGELOG.de.md` — per-release cause/fix/risk/result, measured live probes.
- `README.md` / `README.de.md` — user-facing scope, setup, limits.
- `SECURITY.md` / `SECURITY.de.md` — reporting and security model.
- `docs/architektur.md` — historical architecture (2026-11-27).
- `docs/machbarkeit.md` — feasibility study (2026-11-27).
- `docs/api-testplan.md` — live API test plan (2026-11-27).
- `docs/xtend-feature-matrix.md` — comparison with Xtend Tuya.

### 20.4 Verification commands used

```text
python -m pytest -q                      # 441 passed
ruff check .
ruff format --check .
git diff --check
git log -1 --format='%H %ci %s'         # baseline commit
```

CI workflows: `tests.yml` (pytest + Ruff), `validate.yml` (Hassfest + HACS), `codeql.yml`, `release-zip.yml`.

---

## 21. Open questions and uncertainties

| Question | Why it matters | Current status | Level |
|---|---|---|---|
| Does Tuya publish a hard rate limit for these endpoints? | Polling defaults and retry design | Not in repo; only reactive 429 handling | Low |
| Do all camera models support native WebRTC the same way? | Experimental path reliability | Verified on the maintainer's models only | Low |
| Will Tuya keep the legacy `/v1.0/devices` and associated-user shapes? | Discovery fallback | Defensive parsing exists; no contract test | Medium |
| Is the 240 s RTSP renewal safe for every region? | Stream continuity | Derived from observed ~5 min expiry | Medium |
| Are there device categories that need dedicated platforms? | Entity coverage | Category list is broad; platforms are generic | Medium |
| Should `region_mismatch` be raised automatically? | User guidance | Implemented: created on a successful zero-device poll | Closed |

---

*End of reference. German counterpart: [`referenz.de.md`](referenz.de.md).*
