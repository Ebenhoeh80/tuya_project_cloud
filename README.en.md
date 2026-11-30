# Tuya Project Cloud for Home Assistant

[Deutsch](README.md)

A Home Assistant custom integration that controls devices **exclusively through the Tuya OpenAPI** using your own cloud project (Access ID + Access Secret). **No app login, app password, QR code or user token at runtime.** The app account is linked once in the Tuya console so that its devices become visible in the OpenAPI.

## Status

**Version 0.4.29 (2026-11-30):** The rework modelled on the original Tuya integration is implemented: CJK-free device, product and model names, dynamic discovery of entities appearing later on all platforms, readable names for `countdown_2` through `countdown_8`, a new `icons.json`, clearly separated error messages, conservative device-registry cleanup and hardened diagnostics. A new read-only service `tuya_project_cloud.get_device_status`, opt-in settings for entity categories and unit normalization, and additional presence-driven charger shadow sensors with DE/EN state texts are included as well. Existing entity IDs, unique IDs, device identifiers and automations remain unchanged; the wallbox stays read-only. Result: 308 tests passing, `ruff check` and `ruff format --check` clean. The HLS proxy remains the unchanged main path; publication follows only a passed final gate.

**0.4.30 (2026-11-30, published):** Stream selection was corrected from real native Home Assistant frontend evidence. `device.functions` is no longer treated as proof of low-power operation; mains-powered pan/tilt cameras now use RTSP directly instead of the black 1920x1080 HLS main stream. Battery cameras keep the HLS proxy. A temporarily tested proxy rule waiting for a sub-stream majority was removed again: the live log showed `best=7, next=0` and the same 1080p configuration only after timeout, so Tuya does not expose a changing sub-stream in this HLS allocation at all. Frontend measurement: pan/tilt 640x360, `readyState=4`, advancing time 12.15 → 20.24 s, image brightness 118.65/118.67 and timestamp region 125.71/125.36 with 12.07 % changed pixels. The battery camera remains at 1920x1080, brightness 0.4 and an empty timestamp region; an experiment with direct RTSP produced no video at all. It is therefore **not fixed**; `stream_proxy.py` is unchanged against 0.4.29. A 7-minute foreground soak of the pan/tilt camera stayed at 640x360 and `readyState=4` from 8.00 to 421.74 s with no resets or stalls (brightness 107.93–113.61, timestamp region 121.62–126.92); a read-only RTSP snapshot was 1280x720 with brightness 117.18. No PTZ movement was executed. As another quick win, the RTSP source is now renewed proactively every 240 s, ahead of the observed roughly 300 s URL expiry; the timer applies only to direct-RTSP cameras and is cancelled when the entity is removed. A 12-minute foreground soak across two renewal and several expiry intervals produced 35/36 video samples at 640x360 and `readyState=4`, with time advancing 13.78 → 694.52 s (680.74 s progress over 681 s wall time), 0 resets, 0 stalls and brightness 121.44–124.11. The last `404` worker error came from the old source at 12:15:53; proactive renewal was logged at 12:19:53, and a 6-minute debug soak until 12:21:45 showed no further `404`. 311 tests, `ruff check`, `ruff format --check`, `git diff --check` and the secret scan are clean. Tuya's cloud allocation knows only `rtsp`/`hls` and no HD/SD choice; the pan/tilt's 640x360 is the delivered RTSP variant, while the 1280x720 snapshot comes from a separate allocation. HD would only be reachable through the deliberately disabled WebRTC path. The door viewer remains black at 1920x1080, brightness 0.4 and an empty timestamp region although a lower resolution is expected there; it is not fixed. A real PTZ movement remains `(unverified)`. The final gate first rejected a stable release and then gave **APPROVE (conditional)** for a pan/tilt-only patch; with explicit user approval and a repeated final gate, the patch was published as `v0.4.30`. A HACS upgrade remains subject to separate approval.

Feasibility proven live on 2026-11-27: token, device list, status, functions and an idempotent command (`POST /v1.0/devices/{id}/commands`) all work with the project token alone. Also implemented live: the `dé EV Charger` returns 23 DPS values via the IoT Core thing shadow, mapped to 16 sensors; the door viewer delivers a short-lived HLS live stream via `stream/actions/allocate`. See the [feasibility report](docs/machbarkeit.en.md), sections 10 and 11.

Previously 0.4.28: 291 tests passing, Ruff clean, minimum Home Assistant version 2025.8.0. The HLS proxy now adopts every fresh segment of an allocation, detects a frozen upstream window after 2 s and spaces forced renewals at least 2 s apart; segment names are deduplicated across the previous allocation, while older names may return so Tuya's name reuse cannot starve the live window. A nine-minute foreground soak with active PAN playback passed without 404s, time resets or console errors. The Xtend WebRTC streaming path was reviewed: it requires a user-bound token and cannot be adopted directly with our fixed `accessid`/`secret` login; two low-risk quickwins (offer header without empty fields, MQTT validity from `expire_time`) are implemented, and the HLS proxy remains the main path. The dé EV charger's charging current stays read-only because cloud success without a confirmation DPS does not prove a changed current at the device (see [feasibility report](docs/machbarkeit.en.md)). New in 0.4.26 are the device-type sensor using official Tuya category codes, camera detection extended with Xtend categories and IPC DPS codes (see the [feature matrix](docs/xtend-feature-matrix.en.md)) and the experimental native WebRTC signalling path, which is off by default (`enable_webrtc` option); continuous pan-camera approval remains tied to the final gate: a 10.5-minute foreground soak with active playback passed on 2026-11-29 (125 ticks, no 404, no time resets); the earlier dropouts at about 111 s were a CDP background artifact together with HA's `OUTPUT_IDLE_TIMEOUT = 30`, not a `stream_proxy` fault (see changelog 0.4.26). State 0.4.24 had 248 passing tests; 0.4.25 was a CodeQL maintenance release with no runtime changes. Since 0.4.23 the HLS proxy waits for a clear video-format majority in the first window and removes main-stream fragments whose PMT video entry differs, so FFmpeg and HA keep demuxing the same video-stream object. Since 0.4.24 it no longer accepts a 2:1 majority made of two main-stream and one sub-stream fragment, and the 10-second fallback always selects the newest readable format. Since 0.4.22 it excludes differing main-stream fragments in general. Since 0.4.6 the HLS proxy normalises upstream MIME types and bounds the stop of a failed stream worker so the door viewer's more-info dialog no longer stays at its loading spinner. Since 0.4.4 visible entity names are unique and descriptive (distinct names for DPS aliases including `basic_device_volume`, labelled codes, an explicit SD-card erase warning), fully localized in DE/EN. Since 0.4.5 the destructive `sd_format` switch is disabled by default on new installations. Since 0.4.7 both cameras use the local HLS reverse proxy for video, with a sliding four-segment window, an advancing `EXT-X-MEDIA-SEQUENCE`, stable local segment URIs and 30 s reallocation for frozen playlists: a freshly allocated RTSP URL expires after about five minutes and go2rtc cannot replace its copy via `Stream.update_source()`. Without a proxy route the direct RTSP/HLS fallback chain remains in place. Since 0.4.3 the proxy rebases PCR/PTS/DTS timestamps of decrypted segments on every fresh allocation, so HA no longer sees the ~30 s jump that FFmpeg does not correct for HLS discontinuities. Since 0.4.9 the proxy identifies the PMT via the PAT program table despite Tuya's invalid CRC, removes malformed ADTS audio entries with a fresh CRC and replaces audio packets with null packets so HA's `aac_adtstoasc` filter cannot abort muxing. Since 0.4.10 this applies to every served encrypted segment, even when timestamp rebasing skips an older segment. Since 0.4.11 it also works when the packet count is not divisible by four: complete AES blocks are decrypted and the incomplete tail stays byte-for-byte unchanged. Still images continue to use the directly allocated source via `ffmpeg`. Since 0.4.15 the opaque proxy token stays stable per device across config-entry reloads, so a worker still playing cannot request its playlist with a `404`; the integration also enables HA's `preload_stream` preference to avoid the blocking `Stream.stop()` path when the player goes idle. Since 0.4.19 the rebase reference is clamped against the maximum of all DTS measured in the playlist window. Since 0.4.20 the offset of a new allocation is derived only from the first real video PES DTS; PCR-only fragments are briefly refetched and never cached. Since 0.4.21 the delta is calculated per segment instead of per allocation because Tuya can deliver different raw DTS bases within one generation. Timestamps stay monotonic even when HA skips segments and the playlist reference trails the actual maximum. Signed URLs, AES keys and device identifiers never appear in state, attributes, integration logs, recorder or diagnostics. UI evidence from 2026-11-28: in a fresh browser tab with an active HA WebSocket, the door viewer's more-info dialog shows running video (`readyState=4`, 1920×1080, advancing playback time, no player errors). Earlier loading spinners in automated probes came from reusing a tab in the Back-Forward Cache. On the direct RTSP path the pan/tilt camera delivered video for only about five minutes in an 8-minute soak; 0.4.7 moves it to the proxy as well, and the repeated long-run check after installation is documented in the release notes.

Since 0.3.1 the registry entries also carry the shared `tuya` identifier, so they appear under "Linked devices" together with the entries from `tuya` and Xtend Tuya. This linking behavior requires Home Assistant 2026.8 or newer; on older versions the shared identifier can merge registry entries from different Tuya integrations. Live verification of 0.3.1: after a HACS upgrade and confirmed restart, 17/17 checks passed – 8 devices, 85 entities, unchanged entity/unique ID hashes, every device linked, the sample device linked to both `tuya` and `xtend_tuya`, 0 `unavailable`, 0 `unknown`, 0 repairs, 0 automations, no new stream errors; independent approval by Claude Sonnet 5.5 with no remaining blockers.

The installation is live-verified for 0.3.0: HACS upgrade, confirmed restart and 13/13 checks green – 8 devices, 85/85 unchanged entity IDs and unique IDs compared with 0.2.8, config entry `loaded`, both cameras with `STREAM`, 0 `unavailable`, 0 `unknown`, 0 repairs, no new stream errors. Two 10-minute soaks across the full resource lifetime ran without errors; active frontend playback remains `(unverified)`. 0.2.6 fixes the `dé EV Charger` being shown as unavailable despite fresh IoT Core shadow values: Tuya rejects the legacy `status`/`functions` endpoints for this device (errno `2003`/`2009`), so shadow sensors now derive their availability from the actual shadow data. Existing entity IDs, automations and configurations remain unchanged.

## Prerequisites

- Home Assistant 2025.8.0 or newer (required by `OptionsFlowWithReload`).

1. Create a Tuya IoT project in the [Tuya Developer Console](https://platform.tuya.com/).
2. Note the Access ID and Access Secret.
3. Use **Link App Account** in the console and confirm with the Smart Life / Tuya app QR code. The app account's devices then appear in the project.
4. Authorize the Device API under **Service API → Add Authorization**. Without it, Tuya responds with `28841105`.
5. For charger data, enable IoT Core and authorize the cloud project; otherwise the thing shadow API denies access.

> No app login is needed at runtime. Linking an app account once in the Tuya console is still required for devices to appear in the OpenAPI. Devices without that link are invisible to every cloud project.

## Installation

1. HACS → Integrations → add custom repository.
2. Repository `Ebenhoeh80/tuya_project_cloud`, category `Integration`.
3. Install "Tuya Project Cloud" and restart Home Assistant.
4. Settings → Devices & Services → Add Integration → "Tuya Project Cloud".
5. Enter Access ID, Access Secret and region.

Alternatively copy `custom_components/tuya_project_cloud` to `/config/custom_components/`.

## Configuration

| Field | Meaning |
|---|---|
| Access ID | Client ID of the Tuya project |
| Access Secret | Client secret of the Tuya project |
| Region | `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

The options cover the polling interval (10–900 s, default 30 s), reading IoT Core shadow data and the camera platform. Charger values refresh once per minute; an empty response is retried immediately. The experimental `enable_webrtc` option is off by default. The new `use_entity_categories` (configuration/diagnostic sections) and `normalize_units` (known Tuya units and device classes) options are also off by default. Both are opt-in so that existing dashboards and history are not silently changed. Saving options reloads the entry.

## Supported entities

Entities are generated dynamically from each device's DPS functions and status codes:

| Platform | Detection |
|---|---|
| Switch | Functions with `switch`, `onoff`, `power`, `enable`, …; Boolean and existing Enum/Integer/String codes are retained, light codes are excluded |
| Sensor | Read-only status codes such as `battery`, `temperature`, `humidity`, …; four verified integer measurement codes with `scale` from the specifications and fixed units/classes |
| Number | Integer functions with `min`/`max`/`step` |
| Light | `switch_led`/`led_switch`, optional `bright_value` |
| Climate | Category `kt`/`ykq`/`hvac` or `temp_set` |
| Cover | Category `cl`/`curtain`/`jc` or `control`/`position` |
| Sensor (shadow) | Devices with IoT Core `x_*` properties: work state, voltages, currents, power, energy, charge current, firmware; new sensors appear as soon as data arrives |
| Sensor (device type) | Since 0.4.26 one diagnostic sensor per device with the official Tuya category code and a DE/EN readable label; it stays available even when the device is offline |
| Camera | Category `sp` or functions containing `stream`: RTSP for mains-powered cameras, local HLS reverse proxy as main path for battery-powered cameras |

Since the 2026-11-30 work state, additional read-only sensors are created only when the underlying shadow property is really present: phase power L1–L3, charger temperature, current session duration, control-pilot voltage, start/duration/energy of the last session, last fault with DE/EN state text, and charging mode. The `tuya_project_cloud.get_device_status` service returns cached, redacted status and optionally shadow values; it sends no command and accepts `device_id` and `include_shadow`.

Unknown codes are neither guessed nor controlled. For the four verified integer measurement codes `cur_power`, `cur_voltage`, `cur_current` and `add_ele`, the integration takes `scale` from the device specifications and uses fixed, live-confirmed units plus matching device/state classes – like the original `tuya` integration, but without a fixed scaling factor. The interpretation is captured at setup; specification changes take effect only after a reload. All other DPS values remain explicitly raw. For the charger only observed shadow values with plausible scaling are mapped; ambiguous durations and raw counters are omitted. No write commands are sent to the wallbox.

## Technical limits

- Cloud polling only (`cloud_polling`), no LAN, no `local_key`, no Pulsar push (currently).
- The `iot-03` endpoint family is deliberately unused; it is not authorized for the tested project (`28841105`).
- Devices must be visible in the project via "Link App Account".
- Tuya rate limits apply per project (e.g. commands ~4/s).
- Diagnostics redact tokens, secrets, `local_key`, UID, location data, stream URLs and `m3u8`; device IDs are pseudonymized. The read-only status service uses the same redaction and never returns a raw device ID in its response.
- Live view runs as a `camera` platform with a freshly allocated RTSP source on every stream start – the same path HA Core and Xtend Tuya use. Battery-powered cameras (detected via `wireless_lowpower=true` or the pair `wireless_awake` + `wireless_powermode`) use HLS because a live probe showed their RTSP stream staying asleep. Since 0.4.1 the local HLS reverse proxy with a stable `index.m3u8` is the main path for battery-powered cameras; mains-powered cameras keep RTSP as their main path, and the proxy is only a fallback if both direct allocations fail. Since 0.4.2 it limits the playlist to four segments, advances `EXT-X-MEDIA-SEQUENCE` as old segments leave the window and reallocates after 30 s when Tuya stops delivering new segments. Since 0.4.3 the proxy rebases PCR/PTS/DTS values of newly allocated segments onto the previous timeline because FFmpeg does not apply the HLS discontinuity offset. When HA's stream worker reports an unusable source, `Stream.update_source()` installs a fresh allocation (10 s minimum interval). No stream URL is written to state, attributes, integration logs, recorder or diagnostics; still images use the same fresh source. The 144-bit proxy path token is opaque and contains no Tuya secrets, but it grants access to the live stream and should not be shared publicly. Since 0.4.26 the camera can optionally advertise native Home Assistant WebRTC hooks and use an experimental Tuya IPC signalling path with the same access ID/secret login (`enable_webrtc` option, off by default); the HLS proxy remains the effective main path. When the option is off or signalling is not prepared, the WebRTC hooks delegate to HA/go2rtc instead of rejecting the offer. The device model shows `product_name` from the device list (fallback `product_id`), the model ID shows `product_id`.
- DPS scaling follows `value / 10**scale` with `scale` from the device's specifications; units and classes of the four verified codes are fixed. Without a reliable specification the raw value stays visible.
- Scaling of `x_*` values comes from community references, not from the manufacturer; `(unverified)`.

## Development

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements_test.txt
.venv\Scripts\pytest tests/
```

Architecture and assumptions (each de/en): [docs/architektur.md](docs/architektur.md) / [docs/architektur.en.md](docs/architektur.en.md), [docs/machbarkeit.md](docs/machbarkeit.md) / [docs/machbarkeit.en.md](docs/machbarkeit.en.md), [docs/api-testplan.md](docs/api-testplan.md) / [docs/api-testplan.en.md](docs/api-testplan.en.md), [docs/xtend-feature-matrix.md](docs/xtend-feature-matrix.md) / [docs/xtend-feature-matrix.en.md](docs/xtend-feature-matrix.en.md).

## License

MIT
