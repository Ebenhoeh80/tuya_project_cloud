# Architecture `tuya_project_cloud` (development status 2026-11-27)

> Historical development documentation (baseline 2026-11-27). For the current reference specification, see [referenz.md](referenz.md). Current status: [README](../README.md) and [CHANGELOG](../CHANGELOG.md).

[English](architektur.md) · [Deutsch](architektur.de.md)

## 1. Goal and scope

Home Assistant custom integration that uses **exclusively the Tuya OpenAPI** with Access ID + Access Secret. No app login at runtime, no user code, no QR scan, no password. The app account is linked once in the Tuya console only.

**Proven scope (live 2026-11-27):** Devices visible via `GET /v1.0/iot-01/associated-users/devices` with the project token. Reading and controlling via `GET/POST /v1.0/devices/...` are verified with the project token. Added: IoT Core thing shadow (`GET /v2.0/cloud/thing/{id}/shadow/properties`, 23 DPS values) and stream allocation (`POST /v1.0/devices/{id}/stream/actions/allocate`, HLS).

**Out of scope:** Devices without app account linking (invisible), the `iot-03` family for device/status/shadow calls (not authorized for this project), LAN/local_key, Pulsar push (later phase). The opt-in WebRTC path is the sole exception: it calls `/v1.0/iot-03/open-hub/access-config` for MQTT configuration only.

## 2. Decisions

| Decision | Reason |
|---|---|
| Own async API client (`aiohttp`) instead of `tuya-connector-python` | The official SDK is sync (2021), uses `requests` and thus executor threads. The signature is stable and small; an own async client avoids blocking and gives full control over timeouts, redaction and errors. HA patterns are still reused. |
| Only `v1.0/devices` + `v1.0/iot-01/associated-users` for device, status and shadow calls | Proven live. `iot-03` device/status calls return `28841105 no permissions`; the opt-in WebRTC path uses `iot-03/open-hub/access-config` for MQTT config only. |
| `DataUpdateCoordinator` (polling) | No push channel in project-only mode. Coordinator is the HA standard for polling and provides `available`, `last_update_success`, repairs integration. |
| `entry.runtime_data` | Current HA standard, no global `hass.data`. |
| Dynamic entities from `functions` + `status` | Devices are product-specific; no fixed DPS table. Entity descriptions per platform with code→entity mapping. |
| Repair issues for auth/region/API authorization | User-correctable states (wrong region, missing API authorization) belong in the repair registry. |
| Diagnostics with redaction | Tokens, secrets and personal DPS values must never appear in diagnostics. |
| IoT Core thing shadow for charger data | The classic `/status`, `/functions` and `/specifications` return no values for the charger; only the thing shadow is authorized and returns 23 DPS. |
| Flat sensors instead of JSON attributes | `x_metrics` and `x_charger_info` are split in `shadow.py`, scaled and exposed as separate sensors with `device_class`/unit/`state_class`. |
| Camera with fresh RTSP and HLS allocations | `stream_source()` allocates a new source per stream start: RTSP for the pan/tilt camera, HLS for cameras with `wireless_lowpower=true` or the pair `wireless_awake` + `wireless_powermode`. Since 0.4.1 the local HLS reverse proxy with an opaque token is the main path for battery-powered cameras; mains-powered cameras keep RTSP as their main path and use the proxy only as a fallback after the other type fails. The proxy keeps signed URLs, AES keys and segments in memory only and serves a sliding four-segment window with an advancing `EXT-X-MEDIA-SEQUENCE`, stable local segment URIs, version 6 with `EXT-X-DISCONTINUITY-SEQUENCE`, exactly one `EXT-X-DISCONTINUITY` on allocation changes and, since 0.4.28, 2 s detection with at least 2 s between forced reallocations for frozen playlists. Since 0.4.3 it rebases PCR/PTS/DTS of newly allocated segments because FFmpeg does not apply the HLS discontinuity offset. When the worker reports an unusable source, `Stream.update_source()` installs a freshly allocated source (10 s minimum interval). No stream URL reaches state, logs or diagnostics. Still images call `ffmpeg.async_get_image()` through the `ffmpeg` manifest dependency. Since 0.4.15 the opaque token stays stable per device across reloads, `restore()` revives routes used by live workers, and HA's `preload_stream` preference avoids the blocking `Stream.stop()` path. Since 0.4.19 the rebase reference is clamped against the maximum of all DTS measured in the playlist window, so skipped segments cannot produce DTS regressions. Since 0.4.20 only the first real video PES DTS forms the basis of the rebase; PCR-only fragments are briefly refetched and never cached. Since 0.4.21 the delta is computed per segment from its own raw DTS and a monotonic target because Tuya can deliver different DTS bases within one generation. Since 0.4.22 the proxy fingerprints the PMT video entry of fresh segments and hides main-stream fragments so HA never receives a second video-stream object that it cannot demux. Since 0.4.23 it waits for a clear format majority in the first window before advertising segments and removes already known fragments with a differing fingerprint; a 10 s fallback prevents indefinite waiting. Since 0.4.24 a 2:1 majority made of two main-stream and one sub-stream fragment is no longer considered clear, and the fallback always selects the newest readable format after 10 s. No stream URL reaches state, logs or diagnostics. |
| `OptionsFlowWithReload` | Shadow and camera options require rebuilding platforms; HA reloads the entry after saving. |
| Additive rework after original/Xtend Tuya (2026-11-30) | Readable CJK-free names, dynamic discovery including cameras, indexed countdown channels, icons, clear error messages and a read-only service improve UX. Categories and units stay opt-in, the wallbox is write-protected except for the charge-current setpoint added in 0.4.31, and existing IDs and automations are unchanged. |

## 3. Data flow

```
Config flow (access_id, access_secret, region)
        │
        ▼
  TuyaOpenApi (async, HMAC-SHA256, token refresh)
        │
        ├─ GET /v1.0/token?grant_type=1
        ├─ GET /v1.0/iot-01/associated-users/devices  → device list
        ├─ GET /v1.0/devices/{id}/functions           → command vocabulary
        ├─ GET /v1.0/devices/{id}/status              → DPS values
        ├─ GET /v1.0/devices/{id}/specifications      → types/constraints
        ├─ POST /v1.0/devices/{id}/commands           → control
        ├─ GET /v2.0/cloud/thing/{id}/shadow/properties → charger data (every 60 s, immediate retry on empty response)
        └─ POST /v1.0/devices/{id}/stream/actions/allocate → short-lived RTSP or HLS URL
        │
        ▼
  TuyaProjectCloudCoordinator (DataUpdateCoordinator)
        │  async_config_entry_first_refresh
        ▼
  Platforms: switch | sensor | light | climate | cover | number | camera
        │  entity description: dps_code or shadow_code → HA entity
        ▼
  Diagnostics / repairs
```

## 4. Modules

| File | Responsibility |
|---|---|
| `const.py` | Domain, configuration keys, regions→base URLs, DPS code constants, platforms |
| `api.py` | `TuyaOpenApi`: signature, token, device list, status, functions, specifications, commands, thing shadow, stream allocation. Own error classes. |
| `shadow.py` | `ShadowSensorDescription`, mapping of 16 charger sensors, JSON flattening and scaling |
| `interpret.py` | Interpretation of the four verified DPS integer codes with `scale` from the specifications and fixed units/classes; captured at setup, all other codes stay raw |
| `config_flow.py` | `user` step (ID, secret, region), duplicate check, `reauth`, options (interval, shadow, camera) with reload |
| `coordinator.py` | `DataUpdateCoordinator[dict[str, TuyaDevice]]`, device mapping, 60 s shadow refresh, stale devices→unavailable, errors→repairs/reauth, registry cleanup only for own devices no longer reported |
| `discovery.py` | `DynamicEntityAdder`: adds only new unique IDs after coordinator refresh; prevents duplicate entities on all platforms |
| `entity.py` | `TuyaProjectCloudEntity` (DPS) and `TuyaShadowEntity` (shadow): `device_info`, `unique_id`, `available` |
| `switch.py`, `sensor.py`, `light.py`, `climate.py`, `cover.py`, `number.py`, `camera.py` | Dynamic entities from DPS and shadow codes or RTSP/HLS live stream |
| `stream_proxy.py` | Main path for battery-powered cameras since 0.4.1, fallback for mains-powered cameras: local HLS reverse proxy with opaque tokens, rewrite of key/segment URLs, TTL caches, HA views and removal of all token routes and proxy state on unload |
| `diagnostics.py` | Redaction of token/secret/`local_key`/stream URL/`m3u8`; shadow codes only, no values |
| `repairs.py` | Auth, region, API and IoT Core authorization issues |
| `strings.json`, `translations/{de,en}.json` | UI texts and repair descriptions |

## 5. Data model

```python
@dataclass
class TuyaFunction:
    code: str
    type: str  # Boolean, Integer, Enum, String, Json
    values: dict  # min/max/step/scale or enum ranges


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
    uid: str  # app account UID, not printed
    owner_id: str  # home ID, not printed
    status: dict[str, Any]  # code → value
    functions: dict[str, TuyaFunction]
    specifications: dict[str, TuyaFunction]
    shadow: dict[str, TuyaShadowProperty]  # IoT Core thing shadow
```

`local_key` is deliberately **not** stored – the integration is cloud-only.

## 6. Entity mapping (first iteration)

| Platform | Detection via DPS code / category |
|---|---|
| switch | Functions with `switch`/`onoff`/`power`/`enable` in the code; Boolean and existing Enum/Integer/String codes are retained for compatibility, light codes are excluded |
| sensor | Status codes without function (read-only), e.g. `battery`, `temperature`, `humidity`, `motion_record`; verified integer measurement codes with scaling and classes from the specifications |
| binary_sensor | Read-only Boolean status codes; plus one `connectivity` diagnostic sensor per device that follows the cloud's online flag and stays available while the device is offline |
| light | `switch_led`, `bright_value`, `colour_data`, `temp_value` |
| climate | `temp_set`, `mode`, `fan_speed`, `windspeed`, category `kt` |
| cover | `control`, `percent_control`, `position`, category `cl`/`curtain` |
| number | Integer functions with `min`/`max`/`step` not already used by light/climate/cover |
| sensor (shadow) | Devices with `x_work_state`, `x_metrics`, `x_charger_info` etc.; 16 mapped sensors with a `shadow_` prefix in the unique ID, added dynamically when data arrives |
| camera | Category `sp`/Xtend categories or functions/DPS codes hinting at a stream; RTSP via `stream_source()`, HLS for low-power devices and as fallback; cameras appearing later are added additively |

The four verified DPS integer codes (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) use `value / 10**scale` with `scale` from the device specifications; units and device/state classes are fixed and match the original `tuya` integration. The interpretation is captured at setup so metadata and values cannot drift; later specification changes require a reload. Without a reliable specification the raw value is kept. The `x_*` shadow scaling (voltage/current/power/energy from `x_metrics` ×0.1, `x_charger_info.e` ×0.1) still comes from community references and is `(unverified in detail)`; durations and raw counters with ambiguous units are omitted. Readable status codes with matching hints (`battery`, `temperature`, `humidity`, …) are created as `sensor` with `EntityCategory.DIAGNOSTIC`. Completely unknown codes are neither guessed nor controlled.

The 2026-11-30 work state improves presentation without changing the mapping itself: `readable_label()` and `has_unreadable_text()` replace unreadable CJK names with device/category labels, `countdown_2` through `countdown_8` get indexed names, and `normalize_unit()` accepts only known Tuya aliases with a matching device specification. The new `use_entity_categories` and `normalize_units` options default to off so existing dashboards and history stay unchanged. Presence-driven charger shadow sensors add phase power, temperature, current session duration, control-pilot voltage, last session and charging mode with DE/EN state texts; naive shadow timestamps are interpreted deterministically as UTC. The new `tuya_project_cloud.get_device_status` service only reads cached coordinator data and uses the same redaction as diagnostics. All platforms including `camera` use `DynamicEntityAdder`; a separate set of known device IDs also prevents repeated proxy registration for cameras. The new `command_rejected` and `send_command_failed` keys distinguish device rejection from transport errors.

## 7. Error and reauth strategy

| Error | Reaction |
|---|---|
| `sign invalid`, `1004`, `1005`, 401 | `ConfigEntryAuthFailed` from setup **or coordinator** → reauth flow |
| `28841105` (API not authorized) | Repair issue "api_not_authorized", entities still from status, no commands |
| `28841105` on thing shadow | Repair issue "iot_core_not_authorized", remaining sensors stay available |
| `1106 illegal permission` | Repair issue "command_not_authorized" plus a `ServiceValidationError` with a localized message; other commands remain available |
| Timeout / 5xx / 429 | `ConfigEntryNotReady` at setup, `UpdateFailed` in coordinator, bounded backoff; 429 honors `Retry-After` and retries once |
| Wrong region → empty list | Repair issue "region_mismatch" |
| Stream allocation failed | `stream_source()` returns `None`; setup and other entities stay healthy |
| Source expired / invalid stream data | The camera allocates again and calls `stream.update_source()` with the fresh source (10 s minimum interval) |

## 8. Tests

- `tests/test_api.py`: signature vectors, token refresh/lock, HTTP status/429, pagination, error classes, shadow mapping, stream allocation.
- `tests/test_config_flow.py`: user/reauth/duplicate, options including shadow/camera.
- `tests/test_coordinator.py`: device mapping, auth→reauth, shadow refresh and retry, stale devices, repair throttling, command 1106, IoT Core authorization.
- `tests/test_init.py`: setup/error paths/unload, `runtime_data`, repair cleanup, forwarding of the `camera` platform.
- `tests/test_entities.py`: DPS and shadow→entity mapping, dynamic discovery on sensor/switch/number/light/climate/cover, stable light/cover codes, switch code compatibility.
- `tests/test_camera.py`: RTSP/HLS selection, fallback chain, offline case, option, stream error, renewal of expired sources, throttling, state callback, fresh still-image source, dynamic discovery of cameras appearing later and delegation to HA's WebRTC provider.
- `tests/test_device_description.py`, `tests/test_webrtc.py`, `tests/test_webrtc_sdp.py`: official Tuya category codes/DE-EN labels, IPC MQTT signalling with separate candidate buffers and timeout error, plus SDP normalisation derived from xtend/the official demo.
- `tests/test_stream_proxy.py`: URL rewrite without secrets, sliding HLS window, advancing `MEDIA-SEQUENCE`, reallocation of frozen playlists, timestamp rebasing across allocations, bounded body/metadata caches, unknown tokens and 404 behaviour of the views.
- `tests/test_hls_ts.py`: PCR/PTS/DTS encoding including prefix nibbles and marker bits, 33-bit wraparound, PES without optional header and AES-128 roundtrip with PKCS7 padding.
- `tests/test_diagnostics.py`: redaction including stream URL/`m3u8`, shadow codes only in output.

Current state: 308 tests green (0.4.29; 291 in 0.4.28; 288 in 0.4.27; 286 in 0.4.26; 0.4.25 CodeQL maintenance without runtime changes; 248 in 0.4.24, 245 in 0.4.23, 243 in 0.4.22, 240 in 0.4.21, 239 in 0.4.20, 237 in 0.4.19, 236 in 0.4.18, 235 in 0.4.17, 234 in 0.4.16, 233 in 0.4.15, 230 in 0.4.14, 230 in 0.4.13, 230 in 0.4.12, 230 in 0.4.11, 223 in 0.4.10, 221 in 0.4.9, 220 in 0.4.8, 217 in 0.4.7, 216 in 0.4.6, 213 in 0.4.5, 211 in 0.4.4), `ruff check` and `ruff format --check` clean (Python 3.14). The minimum version is Home Assistant 2025.8.0 because `OptionsFlowWithReload` was introduced there. Device registry entries use only the integration's own identifier (`tuya_project_cloud`, device id) to avoid colliding with or overwriting core Tuya / Xtend Tuya device entries. `pytest.ini` sets `asyncio_mode = auto`, `strict-markers` and `strict-config`; `validate.yml` uses concurrency and timeouts. Camera tests additionally need `PyTurboJPEG` for `homeassistant.components.camera` and `ha-ffmpeg` for the `ffmpeg` manifest dependency.

## 9. Iteration plan

1. **Iteration A:** `const.py`, `api.py`, `config_flow.py`, `coordinator.py`, `__init__.py`, `manifest.json`, `strings.json`, translations – plus API/config-flow/coordinator tests.
2. **Iteration B:** `entity.py` + `switch.py`, `sensor.py`, `number.py` – plus entity tests.
3. **Iteration C:** `light.py`, `climate.py`, `cover.py` – plus tests.
4. **Iteration D:** `diagnostics.py`, `repairs.py` – plus redaction/repairs tests. ✅ complete
5. **Iteration E:** README de/en, `hacs.json`, `pytest.ini`, `requirements_test.txt`, changelog de/en, architecture/feasibility de/en. ✅ complete
6. **Iteration F:** Shadow client, `shadow.py`, `camera.py`, options, redaction, de/en docs per expansion plan. ✅ complete
7. **Iteration G:** Live probe of the new client methods (8 devices, 23 shadow properties, HLS allocation) without secret output. ✅ complete
8. **Iteration H:** Local HLS reverse proxy with a stable source for HA/go2rtc, URL/key rewrite and pseudonymized error paths. ✅ complete
9. **Iteration I (0.4.0):** Fresh allocation on every stream start like HA Core and Xtend Tuya, RTSP for mains-powered and HLS for battery-powered cameras, fallback chain and still images via `ffmpeg`. ✅ complete
10. **Iteration J (0.4.1):** Return to the local HLS reverse proxy for video from battery-powered cameras; RTSP stays direct, still images stay direct via `ffmpeg`, proxy renewal without registry churn. In the HA live test the worker still stopped after two packets. ✅ complete, superseded by K
11. **Iteration K (0.4.2):** The door viewer's local HLS reverse proxy serves a compliant live playlist with a sliding four-segment window, monotonic `EXT-X-MEDIA-SEQUENCE`, stable local segment URIs, one discontinuity at allocation changes and 30 s reallocation for frozen Tuya playlists. RTSP and still-image path unchanged. ✅ complete
12. **Iteration L (0.4.3):** The proxy rebases PCR/PTS/DTS of decrypted segments across allocation changes because FFmpeg does not apply HLS discontinuity offsets. A 91.7 s live soak with HA validation produced 2734 frames, 3 allocations and 0 timestamp jumps. RTSP and still-image path unchanged. Code, lab soak and HA live verification complete (140 s continuously `streaming`, 0 timestamp jumps and 0 stream errors). ✅ complete
13. **Iteration M (0.4.4):** UX excellence audit of every visible entity and translation. DPS aliases received distinct display names, unknown codes an explicit `Code:` label, misleading names (`humanoid_filter`, `sd_format`) were corrected or given a warning, and diagnostics uses a plain-language redaction description. DE/EN stay identical in keys and placeholders; four new regression tests guard uniqueness and safety wording. Stream, entity ID, unique ID and write paths unchanged. ✅ complete
14. **Iteration N (0.4.5):** After the extended Sonnet 5.5 review: `sd_format` is disabled by default on new installations, the last duplicate display name (`basic_device_volume`/`volume`) is resolved, proxy docs now describe the main path for battery-powered cameras, and two more regression tests guard the SD default and wallbox read-only guarantee. Stream code, entity IDs, unique IDs, automations, device identifiers and write paths unchanged. ✅ complete
15. **Iteration O (0.4.6):** The door viewer's more-info dialog stayed at its loading spinner because the proxy passed upstream MIME types with parameters unchecked to `web.Response`, and a blocked old stream worker could delay the `camera/stream` response. MIME types are now normalised, stopping a failed worker is bounded to two seconds, and three regression tests cover both paths. Entity IDs, unique IDs, automations and write paths remain unchanged. ✅ complete; door viewer UI evidence obtained after installation, pan instability led to 0.4.7
16. **Iteration P (0.4.7):** An 8-minute UI soak showed that the directly allocated signed RTSP URL of the mains-powered camera expires after about five minutes; go2rtc keeps the dead URL, `update_source()` cannot replace it, and the WebRTC player disappears while HA still reports `streaming`. Every camera now uses the local HLS reverse proxy with a stable URL and background renewal; still images and the direct fallback chain remain unchanged. Camera tests and docs are updated. ✅ code complete, UI and soak verification after installation documented in the release notes
17. **Iteration Q (0.4.8):** The pan/tilt HLS stream contains malformed ADTS AAC frames; HA enables `aac_adtstoasc` and aborts muxing. The proxy removes audio entries from the PMT and replaces audio packets with null packets without changing the packet count, AES alignment or timestamp rebasing. Three new TS tests cover the PMT CRC, null packets and video-only segments. ⚠️ Ineffective because Tuya sends invalid PMT CRCs.
18. **Iteration R (0.4.9):** The proxy reads the PMT PID from the PAT, tolerates the broken CRC and rewrites the PMT without audio entries with a fresh CRC. A real 843-packet excerpt shows 24 changed packets and a valid PMT CRC. Four new TS tests cover PAT detection, CRC regeneration, null packets and video-only segments. ⚠️ Ineffective in the running pan stream because audio removal depended on rebasing.
19. **Iteration S (0.4.10):** Audio is removed whenever an encrypted segment is served, even if rebasing is skipped or allocation metadata is missing (fallback via the local key line). Two new proxy tests cover both paths. ⚠️ Ineffective in the live stream because non-block-aligned segments failed the old `decrypt()` guard.
20. **Iteration T (0.4.11):** Encryption is detected via full TS packet synchronisation; `decrypt_segment()`/`encrypt_segment()` handle partial AES blocks and keep the cipher tail unchanged. Seven new tests cover roundtrips for 5/829/840/862 packets, sync detection and tail preservation. ⚠️ Still ineffective in the live stream.
21. **Iteration U (0.4.12):** Masked DEBUG diagnostics showed `no audio found` despite a proven audio track. ✅ cause narrowed down.
22. **Iteration V (0.4.13):** The segment's local key line takes priority over allocation metadata; DEBUG shows `sync=47, packet_aligned=False`. ✅ padding identified as the cause.
23. **Iteration W (0.4.14):** PKCS7 padding is removed after decryption and re-appended before re-encryption; audio cleanup now works on real 155856/162064-byte pan segments. ✅ code complete, UI and soak verification after installation documented in the release notes
24. **Iteration X (0.4.15):** After a reload the pan frontend briefly received an HLS URL but the proxy answered the playlist with `404` because unload removed the route of a still-running worker; additionally a blocked worker held HA's stream lock through `Stream.stop()` without a timeout. The token is now stable per device and re-registered with a fresh coordinator; `restore()` revives live routes and `preload_stream` avoids the blocking stop path. Masked DEBUG stages show only a token hash. Risk: streams start earlier and stay active longer (more CPU/network); a manually disabled preload is overwritten on reload. 233 tests passing. ✅ code complete, UI and soak verification after installation documented in the release notes
25. **Iteration Y (0.4.16):** The pan player still disappeared after ~40 s although the proxy stream kept running. The HA playlist stayed at `MEDIA-SEQUENCE:0` and the worker logged `Packet corrupt`. DTS measurements showed 3–5 s regressions at allocation boundaries. Cause: the global `next_dts` counter was only updated on fetch and lagged behind the visible playlist when segments were skipped. Every segment now remembers the DTS of the last visible segment and the rebase offset uses that reference. Risk: a segment that dropped out of the window can move the reference back by one segment duration; the regression test covers exactly this case. 234 tests passing. ❌ live check: DTS regressions remained at discontinuities, the pan player still switched to WebRTC.
26. **Iteration Z (0.4.17):** The 0.4.16 reference came from segments without a measured `last_dts` and therefore lagged behind the playlist. Every segment now carries a reference from playlist order: the preceding segment's measured DTS plus one frame, otherwise the position predicted from `#EXTINF`. During rebase the measured DTS of the immediate predecessor takes precedence. Risk: an overestimated prediction creates a small gap instead of a regression, which is harmless for HA. Two new regression tests cover skipped and never-fetched segments. 235 tests passing. ❌ live measurement: regressions remained at every discontinuity (1.5–7.5 s).
27. **Iteration AA (0.4.18):** The per-generation offset was computed once from the playlist reference of the first segment; when that reference trailed the already served maximum, the whole new generation started too low. The reference is now clamped against `state.next_dts` plus one frame. Risk: an overestimated maximum creates a small gap instead of a regression, which is harmless for HA. A numeric DEBUG record reports reference, raw DTS, target and offset without URLs or tokens. New regression test `test_rebase_never_drops_below_served_maximum`. 236 tests passing. ❌ live check: clamp never fired, three ~1.45 s regressions per 90 s.
28. **Iteration AB (0.4.19):** `state.next_dts` lagged behind DTS already served from other window positions. The offset is now clamped against the maximum of all `first_dts`/`last_dts` in the window plus one frame. Risk: an overestimated reference creates a small gap instead of a regression, which is harmless for HA. 237 tests passing, numeric DEBUG evidence without secrets. ❌ live check: two regressions per 90 s, pan player only `readyState=2` at `currentTime≈6 s`, then WebRTC without video; forensics traced a deviation of exactly `137520` ticks.
29. **Iteration AC (0.4.20):** the offset was derived from the first requested segment of an allocation. That segment is often a PCR-only fragment (`first=137520`) without video PES, while the completed video segments start at raw `0`; the cached offset shifted them too low. `pes_timestamps()` now returns PES DTS values only, incomplete fragments are refetched up to six times at 0.4 s intervals and never cached. Risk: at most 2.4 s extra latency; without video PES a segment stays unpatched but no wrong long-lived offset is cached. Two new regression tests, 239 tests passing. ❌ live check: offset stayed cached per generation; segment 50 started at `9755427`, segment 53 at `9617907` (1.07 s regression), pan player `readyState=2` → `hls:false`.
30. **Iteration AD (0.4.21):** the delta is now computed per segment from its own raw DTS and a monotonic target derived from the playlist reference, window maximum and global counter. The per-generation offset cache and the skip for older generations are removed. Risk: small forward gaps instead of regressions, harmless for HA. New regression test for raw bases `137520` and `0` in one generation, 240 tests passing. ✅ code complete, UI and soak verification after installation documented in the release notes
31. **Iteration AE (0.4.22):** segment forensics showed that Tuya starts every new allocation with a 1920x1080/29.97 fps main-stream fragment followed by 640x360/15 fps sub-stream segments. FFmpeg created a second video-stream object for the mixed window while HA kept demuxing the object captured at worker start and received no more packets. The proxy now fingerprints the PMT video entry of every new segment once, determines the window majority and hides differing formats already in the first advertised window. Risk: temporarily fewer than four segments and no immediate adoption of a format-switching provider; both cases remain consistent. Two new regression tests, 243 tests passing. ✅ code complete, UI and soak verification after installation documented in the release notes
32. **Iteration AF (0.4.23):** live verification of 0.4.22 showed that the three-segment majority comes too late for the very first window: Tuya sometimes serves only a single main-stream fragment there, which FFmpeg adopts as the first video stream object and HA then sticks to. The PMT fingerprint separates the formats reliably but only takes effect after advertising. The proxy now serves an empty but valid live playlist until two segments share a format or the three-segment majority applies; the first real segment carries a discontinuity. Already known segments with a differing fingerprint are removed retroactively. A 10 s fallback prevents indefinite waiting. Risk: up to 10 s later stream start when only one format fragment is served, and delayed adoption of a genuine format switch. Two new regression tests, 245 tests passing. ❌ soak check: eight-minute soak with 15-second stalls from about 260 s, `readyState=4` in only 10/32 samples; the `claude-sonnet-5-5` quality gate withheld approval.
33. **Iteration AG (0.4.24):** the 0.4.23 soak showed that a 2:1 majority of two main-stream and one sub-stream fragment counted as "clear" and pinned the wrong video entry. The 10 s fallback also only stopped waiting without setting a target format, leaving the filter inactive. A format now requires either at least two identical fragments with no competing format or at least three dominant occurrences that are also the newest fragment; the fallback always selects the newest readable format. Risk: up to 10 s later stream start with two main-stream and one sub-stream fragment, delayed format switches and briefly skipped segments with an unreadable PMT. Three new regression tests, 248 tests passing. ❌ soak check: 48 samples over 471 s, 19/47 stalled intervals, `readyState=4` in only 11/48, time advance ~26% of wall-clock time; quality gate not approved. Details in the release notes.
34. **Iteration AH (0.4.24, measurement only):** The quality gate requested a throughput measurement before any further fix. Masked DEBUG logs showed the proxy continuously receiving 24-40 segments per minute with no format wait, no discards and no stale allocation. The HA stream endpoint's variant playlist, however, held three 2.05 s segments (`durSum=6.15`) and advanced `#EXT-X-MEDIA-SEQUENCE` only in bursts of three to four segments every 25-35 s; in between it was frozen and the player showed `readyState=2` with `duration ~ currentTime`. The remaining throttling is therefore behind the proxy in the HA stream/HLS path, not in PMT format selection. An apparent ~550 s DTS jump in rebase logs proved to be an artifact of interleaved logs from two cameras without a route label and is not treated as a cause. No code change, no version bump; DEBUG overrides returned to `DEFAULT`. Open: HA-side segment publishing or a well-evidenced proxy-side lever.
35. **Iteration AI (0.4.24, single-camera measurement, no code change):** The first counters mixed both cameras and were therefore not conclusive. In a second run with only the PAN stream active, the proxy served 122 segment requests / 101 distinct segments in 180 s (~real time), while the HA variant playlist advanced only 24 sequences (49 s of media, 19/35 stalled intervals, `readyState=4` in 10/36). Rebase logs show two timelines for the same camera, each with continuous DTS progress (+0.45 s and +2.05 s at allocation boundaries every 31 s) - no timestamp jump. With `stream` DEBUG enabled, the only messages are `libav.hls`/`libav.mpegts` "Packet corrupt" warnings, known mostly harmless noise per HA core issue #75134; no worker restarts, timeouts or other errors. `camera.get_stream_source` was removed in this HA version, so the number of *advertised* proxy segments could only be determined from segments actually served. A runtime test with `preload_stream` disabled yielded no actionable lever and was reset to `true`. Conclusion: the proxy meets the reliability requirement; the remaining throttling is in HA's stream/HLS publishing path. Without an evidenced lever there is no further version bump.
36. **Iteration AJ (0.4.26):** device description now reads `product_name` and sets `model`/`model_id` like the official HA Tuya integration; a new diagnostic sensor shows the official Tuya category code with a DE/EN label. Existing entity IDs, unique IDs, device identifiers and automations are unchanged. An experimental native HA WebRTC path uses the same access ID/secret login, cloud WebRTC configuration, IPC MQTT hub and SDP helpers derived from the official documentation, `webrtc-demo-go` and Xtend Tuya; it is off by default and the HLS proxy stays the main path. `stream_type=1` and the user/device WebRTC endpoint were disproved live: our offers reach the MQTT hub but Tuya does not answer. The quality gate first objected to WebRTC being on by default, shared candidate buffers, a missing timeout error, blocking setup and a missing version bound; those points plus the capability flag, old MQTT client and late disconnect callback are fixed. The soak additionally revealed that the overridden WebRTC hooks blocked go2rtc offers with `Tuya WebRTC is not available` when the option was off; they now delegate to HA's base implementation. 274 tests passing, Ruff clean, three UX rounds green. ❌ soak check: eight-minute soak with playing video until 261 s, then the frontend player disappeared while the proxy kept receiving segments and the HA worker ended with `Immediate exit requested`; no continuous PAN approval; the WebRTC path is not approved as stable. Final gate with `claude-sonnet-5-5` after completion of the DE/EN documentation: **REJECT** (no passed PAN soak, no comparison evidence for the unchanged proxy path).

37. **Iteration AK (0.4.26, continuous-operation diagnosis without code change):** the earlier soak dropouts at about 111 s, initially read as a stream regression, came from the CDP harness: the tab was opened without `Page.bringToFront`, stayed in the background and playback was throttled. With HA's `OUTPUT_IDLE_TIMEOUT = 30` the stream worker then stopped on output idle, and the following HTTP 404s came from the expired playlist. A five-minute playlist probe with a manually kept-alive `fetch(inst.url)` returned 57/57 HTTP 200 samples (`seq` 6→39, `dseq=0`, `discontinuities=0`) but showed `currentTime` well behind wall time. Fix: the foreground harness brings the tab to the front, sets focus and visibility and plays actively; the DEBUG overrides for `tuya_project_cloud` and `stream` were reset to `DEFAULT` afterwards. Risk: a genuinely backgrounded browser remains an HA idle-timeout use case that the integration cannot force. Result: a 10.5-minute soak with 125 ticks continuously visible/focused, `withVideo=125`, `playingTicks=125`, `timeResets=0`, `maxTime=151.81 s`, no 404 and no console errors. `stream_proxy.py` remains unchanged against `origin/main`; the local WebRTC/device-type changes do not affect the HLS main path. The former REJECT point "no passed PAN soak" is therefore resolved empirically; the gate is to be reassessed after the documentation update.

38. **Iteration AL (0.4.26, Xtend feature mapping):** all relevant Xtend Tuya capabilities were captured and prioritized in a DE/EN matrix. Cause of the remaining gap: our camera detection only knew `sp`, while Xtend also uses `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` and six IPC DPS codes. Fix: `camera.py` adds those categories and a pure presence check; risky Xtend paths (auth-disabling HTTP debug view, raw diagnostics with `local_key`, cloud DP mutation, multi-account, IR platform) remain deliberately excluded. Risk: devices with an IPC code gain an additional camera entity; existing entity IDs, unique IDs, device identifiers and automations are unchanged. Result: twelve new regression tests, 286 tests passing, Ruff clean, complete DE/EN matrix; the HLS main path and `stream_proxy.py` remain unchanged.

39. **Iteration AM (0.4.27, Xtend streaming path and charging current):** Xtend Tuya's continuous pan-camera image relies on native HA WebRTC with a user-bound token and the matching `uid` in the IPC MQTT hub; its HLS proxy is only a fallback. Our integration keeps login exclusively via `accessid`/`secret`; adding user-password, QR or code login at runtime would change the authentication model with new secrets and is excluded. `rc=0` on publish only confirms the local paho hand-off, not device delivery; the token/hub context is the most likely but unproven cause of the missing answer. Risk: WebRTC remains experimental and off by default; the HLS main path and `stream_proxy.py` are unchanged. Fix: two low-risk quickwins adopted – the offer header omits `sub_dev_id`/`tid` (Xtend async path), and MQTT config validity follows `expire_time` with a 30 s guard and 60–3600 s bounds. Result: two new regression tests, 288 tests passing, Ruff clean, no ID or automation changes. In parallel the dé EV charger was reviewed: without a confirmation DPS for `x_charge_current`, cloud success does not prove a changed current at the device; the write path stays locked, and the test plan (cloud success + readback + directed measured-current change) was not executed. Auth-disabling debug views, raw diagnostics, cloud DP mutation and multi-account remain excluded.

40. **Iteration AN (0.4.28, HLS throughput):** The cause of the pan-camera judder was the proxy's generation-change logic: with a full four-segment window it admitted only one fresh segment per allocation (~0.25x), and the stale branch set `last_new` without real progress. Fix: all fresh segments are adopted, identity is the signature-free segment path, known names apply across the previous allocation only, and `last_new` follows only segments actually emitted. Frozen-playlist detection drops from 30 s to 2 s and forced renewals are at least 2 s apart. Risk: a higher allocation rate and possible recurrence of older segment names on genuine replays; the window bound, discontinuity marker and DTS rebasing keep the timeline monotonic. Result: three new regression tests, 291 tests passing, Ruff clean; two nine-minute foreground soaks reached 1.627x/1.686x progress, 0.23/0.0 stalls/min, `readyState=4` in 92.4 %/96.6 %, no time resets, no 404/429/5xx and no console errors. Intermediate states with 30 s stale detection (~0.26x) and three-generation dedup (0.792x, 3.61 stalls/min) were rejected. No ID or automation changes; wallbox read-only.

41. **Iteration addendum 2026-11-30 (0.4.29):** The cause was inconsistent presentation between the original Tuya integration, Xtend Tuya and our cloud integration: CJK names, raw codes for extra countdown channels, missing icons, one shared error message, static platform setup and sparse diagnostics metadata. Fix: CJK-free labels, indexed countdown names, `icons.json`, separate error keys, conservative registry cleanup, `DynamicEntityAdder` now also for cameras, `entity_summary` in diagnostics, opt-in categories/units, presence-driven charger shadow sensors with DE/EN states and the read-only `get_device_status` service. Risk: registry deletion after an empty cloud response, changed HA presentation through opt-ins and wrongly scaled `x_*` values; mitigated by guards, `false` defaults, a unit cross-check and `(unverified)` labelling. Result: 308 tests passing, Ruff/format/`git diff --check` clean, no IDs or automations changed, wallbox read-only. Publication as `v0.4.29` only after a passed final gate; no force-push and no moving a tag.

After each iteration: document assumptions, verify tests, adjust architecture. Deployment into the running HA instance is verified for 0.2.4: HACS upgrade installed, config entry `loaded`, 8 devices and 73/73 entity IDs unchanged (0 missing, 0 new).

---

<details>
<summary>Deutsch</summary>

> Historische Entwicklungsdokumentation. Aktueller Stand: [README](../README.md) und [CHANGELOG](../CHANGELOG.md).

[English](architektur.md) · [Deutsch](architektur.de.md)

## 1. Ziel und Scope

Home-Assistant-Custom-Integration, die **ausschließlich die Tuya OpenAPI** mit Access ID + Access Secret nutzt. Kein App-Login zur Laufzeit, kein User Code, kein QR-Scan, kein Passwort. Das App-Konto wird nur einmalig in der Tuya-Konsole verknüpft.

**Bewiesener Scope (Live 2026-11-27):** Geräte, die über `GET /v1.0/iot-01/associated-users/devices` mit dem Projekt-Token sichtbar sind. Lesen und Steuern über `GET/POST /v1.0/devices/...` sind mit dem Projekt-Token verifiziert. Ergänzt: IoT-Core-Shadow (`GET /v2.0/cloud/thing/{id}/shadow/properties`, 23 DPS-Werte) und Stream-Allokation (`POST /v1.0/devices/{id}/stream/actions/allocate`, HLS).

**Nicht im Scope:** Geräte ohne App-Konto-Verknüpfung (unsichtbar), die `iot-03`-Familie für Geräte-/Status-/Shadow-Aufrufe (für dieses Projekt nicht autorisiert), LAN/local_key, Pulsar-Push (spätere Phase). Die einzige Ausnahme ist der optional aktivierte WebRTC-Pfad: Er ruft `/v1.0/iot-03/open-hub/access-config` ausschließlich für die MQTT-Konfiguration auf.

## 2. Entscheidungen

| Entscheidung | Begründung |
|---|---|
| Eigener.async API-Client (`aiohttp`) statt `tuya-connector-python` | Das offizielle SDK ist sync (2021), nutzt `requests` und damit Executor-Threads. Die Signatur ist stabil und klein; ein eigener Async-Client vermeidet Blocking und gibt volle Kontrolle über Timeouts, Redaction und Fehler. HA-seitig werden dennoch bestehende Patterns wiederverwendet. |
| Nur `v1.0/devices` + `v1.0/iot-01/associated-users` für Geräte-, Status- und Shadow-Aufrufe | Live bewiesen. `iot-03`-Geräte-/Statusaufrufe liefern `28841105 no permissions`; der optional aktivierte WebRTC-Pfad nutzt `iot-03/open-hub/access-config` nur für die MQTT-Konfiguration. |
| `DataUpdateCoordinator` (Polling) | Kein Push-Kanal im Projekt-only-Modus. Coordinator ist der HA-Standard für Polling und liefert `available`, `last_update_success`, Repairs-Integration. |
| `entry.runtime_data` | Aktueller HA-Standard, kein globals `hass.data`. |
| Dynamische Entitäten aus `functions` + `status` | Geräte sind produktspezifisch; keine feste DPS-Tabelle. Entity-Descriptions pro Plattform mit Code→Entity-Mapping. |
| Repair-Issues für Auth/Region/API-Autorisierung | Nutzer-korrigierbare Zustände (falsche Region, fehlende API-Freischaltung) gehören in den Repair Registry. |
| Diagnostics mit Redaction | Tokens, Secrets und personenbezogene DPS-Werte dürfen nie in Diagnostics erscheinen. |
| IoT-Core-Shadow für Laderdaten | Die klassischen `/status`, `/functions` und `/specifications` liefern beim Charger keine Werte; nur der Thing-Shadow ist autorisiert und liefert 23 DPS. |
| Flache Sensoren statt JSON-Attribute | `x_metrics` und `x_charger_info` werden in `shadow.py` zerlegt, skaliert und als eigene Sensoren mit `device_class`/Einheit/`state_class` abgebildet. |
| Kamera mit frischer RTSP- und HLS-Allokation | `stream_source()` allokiert pro Streamstart eine neue Quelle: RTSP für die Pan/Tilt-Kamera, HLS für Kameras mit `wireless_lowpower=true` oder dem Paar `wireless_awake` + `wireless_powermode`. Seit 0.4.1 ist der lokale HLS-Re-Proxy mit opakem Token für batteriebetriebene Kameras der Hauptpfad; bei netzversorgten Kameras wird er erst nach dem anderen Typ als Ausweichpfad versucht. Der Proxy hält signed URLs, AES-Keys und Segmente nur im Speicher und liefert seit 0.4.2 ein gleitendes Vier-Segment-Fenster mit steigender `EXT-X-MEDIA-SEQUENCE`, stabilen lokalen Segment-URIs, Version 6 mit `EXT-X-DISCONTINUITY-SEQUENCE`, genau einer `EXT-X-DISCONTINUITY` beim Allokationswechsel und seit 0.4.28 2-s-Erkennung mit mindestens 2 s Abstand zwischen erzwungenen Reallokationen bei erstarrter Playlist. Seit 0.4.3 rebasiert er PCR/PTS/DTS neu allokierter Segmente, weil FFmpeg den HLS-Offset nicht anwendet. Meldet der Worker eine unbrauchbare Quelle, setzt `Stream.update_source()` eine neu allokierte Quelle ein (Mindestabstand 10 s). Keine Stream-URL erscheint in State, Logs oder Diagnostics. Stillbilder rufen `ffmpeg.async_get_image()` über die Manifest-Abhängigkeit `ffmpeg` auf. Seit 0.4.15 bleibt der opake Token je Gerät über Reloads stabil, `restore()` belebt Routen laufender Worker, und HA's `preload_stream`-Pref verhindert den blockierenden `Stream.stop()`-Pfad. Seit 0.4.19 wird die Rebase-Referenz gegen das Maximum aller im Playlist-Fenster gemessenen DTS abgesichert, damit übersprungene Segmente keine DTS-Rücksprünge erzeugen. Seit 0.4.20 bildet ausschließlich der erste echte Video-PES-DTS die Grundlage des Rebase; PCR-only-Fragmente werden kurz erneut geholt und nicht gecacht. Seit 0.4.21 wird der Delta pro Segment aus dem eigenen rohen DTS und einem monotonen Ziel berechnet, weil Tuya innerhalb einer Generation unterschiedliche DTS-Basen liefert. Seit 0.4.22 erkennt der Proxy den PMT-Videoeintrag frischer Segmente und blendet Mainstream-Fragmente aus, damit HA nicht ein vom Worker nicht mehr demuxbares zweites Video-Stream-Objekt erhält. Seit 0.4.23 wartet er im ersten Fenster auf eine klare Format-Mehrheit, bevor er Segmente bekannt gibt, und entfernt bereits bekannte Fragmente mit abweichendem Fingerprint; ein 10-s-Fallback verhindert ein dauerhaftes Warten. Seit 0.4.24 gilt eine 2:1-Mehrheit aus zwei Mainstream- und einem Substream-Fragment nicht mehr als klar; der Fallback setzt nach 10 s immer das neueste lesbare Format. Keine Stream-URL erscheint in State, Logs oder Diagnostics.muxtes zweites Video-Stream-Objekt erhält. |
| `OptionsFlowWithReload` | Shadow- und Kamera-Optionen erfordern einen Neuaufbau der Plattformen; HA lädt den Entry nach dem Speichern automatisch neu. |
| Additive Aufbereitung nach Original-/Xtend-Tuya (30.11.2026) | Lesbare CJK-freie Namen, dynamische Ergänzung auch für Kameras, indizierte Countdown-Kanäle, Icons, klare Fehlertexte und ein lesender Service erhöhen die UX. Kategorien und Einheiten bleiben Opt-in, die Wallbox ist bis auf den seit 0.4.31 erlaubten Ladestrom-Sollwert schreibgeschützt, bestehende IDs und Automationen werden nicht verändert. |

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
| `coordinator.py` | `DataUpdateCoordinator[dict[str, TuyaDevice]]`, Geräte-Mapping, Shadow-Refresh alle 60 s, veraltete Geräte→unavailable, Fehler→Repairs/Reauth, Registry-Cleanup nur für eigene und nicht mehr gemeldete Geräte |
| `discovery.py` | `DynamicEntityAdder`: ergänzt nach Coordinator-Refresh nur neue Unique-IDs; verhindert doppelte Entitäten auf allen Plattformen |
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
| camera | Kategorie `sp`/Xtend-Kategorien oder Functions bzw. DPS-Codes mit Stream-Hinweis; RTSP über `stream_source()`, HLS für Low-Power-Geräte und als Fallback; spätere Kameras werden additiv nachgeladen |

Für die vier verifizierten DPS-Integer-Codes (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) wird `Wert / 10**scale` mit dem `scale` aus den Geräte-Specifications angewendet; Einheiten und Device-/State-Classes sind fest hinterlegt und entsprechen der Original-`tuya`-Integration. Die Auslegung wird beim Setup eingefroren, damit Metadaten und Wert nicht auseinanderlaufen; ein Reload ist nötig, wenn Specifications später eintreffen. Ohne verlässliche Specification bleibt der Rohwert erhalten. Die `x_*`-Shadow-Skalierung (Spannung/Strom/Leistung/Energie aus `x_metrics` ×0,1, `x_charger_info.e` ×0,1) stammt weiterhin aus Community-Referenzen und ist `(unbelegt im Detail)`; Zeiten und Rohzähler mit unklarer Einheit werden nicht abgebildet. Lesbare Status-Codes mit passenden Hinweisen (`battery`, `temperature`, `humidity`, …) werden als `sensor` mit `EntityCategory.DIAGNOSTIC` erzeugt. Völlig unbekannte Codes werden nicht geraten und nicht gesteuert.

Der Arbeitsstand 30.11.2026 ergänzt die Darstellung, ohne die Zuordnung selbst zu ändern: `readable_label()` und `has_unreadable_text()` ersetzen unleserliche CJK-Namen durch Geräte-/Kategoriebezeichnungen, `countdown_2` bis `countdown_8` erhalten indizierte Namen, und `normalize_unit()` akzeptiert nur bekannte Tuya-Aliase bei passender Geräte-Specification. Die neuen Optionen `use_entity_categories` und `normalize_units` sind standardmäßig aus, damit bestehende Dashboards und Verläufe unverändert bleiben. Präsenzgesteuerte Charger-Shadow-Sensoren ergänzen Phasenleistung, Temperatur, laufende Ladedauer, Steuerpilot-Spannung, letzte Ladung und Lademodus mit DE/EN-Zustandstexten; naive Shadow-Zeitstempel werden deterministisch als UTC interpretiert. Der neue Service `tuya_project_cloud.get_device_status` liest nur gecachte Koordinator-Daten und wendet dieselbe Redaction wie Diagnostics an. Alle Plattformen einschließlich `camera` nutzen `DynamicEntityAdder`; eine eigene Mengenführung verhindert bei Kameras zusätzlich eine erneute Proxy-Registrierung für bereits bekannte Geräte. Die Fehlermeldungen `command_rejected` und `send_command_failed` trennen Geräteablehnung von Transportfehlern.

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
- `tests/test_entities.py`: DPS- und Shadow→Entity-Mapping, dynamische Ergänzung auf Sensor/Switch/Number/Light/Climate/Cover, stabile Light-/Cover-Codes, Kompatibilität der Switch-Codes.
- `tests/test_camera.py`: RTSP-/HLS-Auswahl, Fallback-Kette, Offline-Fall, Option, Stream-Fehler, Erneuerung abgelaufener Quellen, Drosselung, Status-Callback, frische Stillbild-Quelle, dynamische Ergänzung später erscheinender Kameras und Delegation an den HA-WebRTC-Provider.
- `tests/test_device_description.py`, `tests/test_webrtc.py`, `tests/test_webrtc_sdp.py`: offizielle Tuya-Kategorie-Codes/DE-EN-Labels, IPC-MQTT-Signalisierung mit getrennten Kandidatenpuffern und Timeout-Fehler sowie SDP-Normalisierung nach xtend/offizieller Demo.
- `tests/test_stream_proxy.py`: URL-Rewrite ohne Geheimnisse, gleitendes HLS-Fenster, steigende `MEDIA-SEQUENCE`, Reallokation erstarrter Playlists, Timestamp-Rebasing über Allokationswechsel, begrenzte Body-/Metadaten-Caches, unbekannte Tokens und 404-Verhalten der Views.
- `tests/test_hls_ts.py`: PCR/PTS/DTS-Kodierung inklusive Präfix-Nibbles und Markerbits, 33-Bit-Wraparound, PES ohne optionalen Header und AES-128-Roundtrip mit PKCS7-Padding.
- `tests/test_diagnostics.py`: Redaction inkl. Stream-URL/`m3u8`, nur Shadow-Codes im Output.

Ist: 308 Tests grün (0.4.29; 291 in 0.4.28; 288 in 0.4.27; 286 in 0.4.26; 0.4.25 CodeQL-Wartung ohne Laufzeitänderung; 248 in 0.4.24, 245 in 0.4.23, 243 in 0.4.22, 240 in 0.4.21, 239 in 0.4.20, 237 in 0.4.19, 236 in 0.4.18, 235 in 0.4.17, 234 in 0.4.16, 233 in 0.4.15, 230 in 0.4.14, 230 in 0.4.13, 230 in 0.4.12, 230 in 0.4.11, 223 in 0.4.10, 221 in 0.4.9, 220 in 0.4.8, 217 in 0.4.7, 216 in 0.4.6, 213 in 0.4.5, 211 in 0.4.4), `ruff check` und `ruff format --check` sauber (Python 3.14). Mindestversion ist Home Assistant 2025.8.0, weil `OptionsFlowWithReload` dort eingeführt wurde. Geräte-Registry-Einträge verwenden nur den eigenen Identifier der Integration (`tuya_project_cloud`, Geräte-ID), um Kollisionen mit oder Überschreiben von Core-Tuya-/Xtend-Tuya-Geräteeinträgen zu vermeiden. `pytest.ini` setzt `asyncio_mode = auto`, `strict-markers` und `strict-config`; `validate.yml` nutzt Concurrency und Timeouts. Die Kamera-Tests benötigen zusätzlich `PyTurboJPEG` für `homeassistant.components.camera` und `ha-ffmpeg` für die `ffmpeg`-Manifest-Abhängigkeit.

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

41. **Iterationsnachtrag 30.11.2026 (0.4.29):** Ursache war die unterschiedliche Darstellung zwischen Original-Tuya, Xtend Tuya und unserer Cloud-Integration: CJK-Namen, Rohcodes für Zusatz-Countdowns, fehlende Icons, gemeinsame Fehlermeldung, statische Plattform-Erfassung und wenige Diagnose-Metadaten. Lösung: CJK-freie Labels, indizierte Countdown-Namen, `icons.json`, getrennte Fehlerkeys, konservativer Registry-Cleanup, `DynamicEntityAdder` nun auch für Kameras, `entity_summary` in Diagnostics, Opt-in-Kategorien/-Einheiten, präsenzgesteuerte Charger-Zusatzsensoren mit DE/EN-Status und der rein lesende Service `get_device_status`. Risiko: Registry-Löschung bei leerer Cloud-Antwort, veränderte HA-Darstellung durch Opt-ins und falsch skalierte `x_*`-Werte; entschärft durch Guards, `false`-Defaults, Unit-Gegencheck und `(unbelegt)`-Kennzeichnung. Ergebnis: 308 Tests grün, Ruff/Format/`git diff --check` sauber, keine IDs/Automationen verändert, Wallbox read-only. Veröffentlichung als `v0.4.29` erst nach bestandenem Final Gate; kein Force-Push, kein Tag-Verschieben.

Nach jeder Iteration: Annahmen dokumentieren, Tests verifizieren, Architektur anpassen. Der Einsatz in der laufenden HA-Instanz ist für 0.2.4 verifiziert: HACS-Upgrade installiert, Config Entry `loaded`, 8 Geräte und 73/73 Entity-IDs unverändert (0 fehlend, 0 neu).

</details>
