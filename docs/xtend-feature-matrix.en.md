# Xtend Tuya feature mapping

Status: 2026-12-01. This table maps all relevant Xtend Tuya capabilities to our integration. "Implemented" means functionally available, "partial" means deliberately limited or only for verified cases, "deferred" means a documented decision not to adopt it. No secrets, stream URLs or raw device IDs are listed.

| No. | Xtend Tuya feature | Status here | Implementation / decision |
| --- | --- | --- | --- |
| 1 | Cloud WebRTC config with TTL cache and second API | implemented | `api.py::async_get_webrtc_config`, `webrtc.py::_CameraConfig`. The 300 s value remains the fallback; since 0.4.27 MQTT config validity uses `expire_time` with a 30 s guard and 60–3600 s bounds. A second endpoint stays open only for permission errors. |
| 2 | IPC MQTT signalling with AES-GCM | implemented | `webrtc.py::_async_ensure_mqtt`, `_on_connect`, `_on_message`; including separate candidate buffers and encrypted envelopes. Since 0.4.27 the offer header omits the empty `sub_dev_id`/`tid` fields (Xtend async path). |
| 3 | Offer transformation (candidates, `extmap`) | implemented | `webrtc_sdp.py::strip_candidates`, `strip_extmap`, `section_modes`. `a=end-of-candidates` is preserved, as in Xtend's async path. |
| 4 | Answer transformation (fingerprint, codec, direction) | implemented | `webrtc_sdp.py::fix_answer` with `align_codecs`, `uppercase_fingerprints`, `mirror_modes`, including payload-ID rewrite. |
| 5 | Answer/candidate buffers, empty closing candidate | implemented | `webrtc.py::_async_deliver_answer`, `_async_send_closing_candidate`; an answer timeout emits `WebRTCError` and thus falls back to HLS. |
| 6 | Two WebRTC quality levels / resolution | partial | Highest quality and `cmdValue=0` are implemented. A second `_live_low` entity is deferred while Tuya does not answer our offers; existing `<id>_live` IDs stay unchanged. |
| 7 | ICE server output for SimpleWHEP/go2rtc | partial | `webrtc.py` provides `RTCIceServer` to HA. A plain `-T/-S` string is service decoration only and is not needed. |
| 8 | WebRTC debug services and HTTP view | deferred | A phase-only `webrtc_debug` without SDP/token would be possible. Xtend's HTTP view temporarily disables authentication; we do not copy that for security reasons. |
| 9 | MQTT watchdog / reconnect | implemented | `_on_disconnect` clears the connected flag; the next offer stops the old client and rebuilds it (`_async_ensure_mqtt`). |
| 10 | Camera detection by category and DPS | implemented | `camera.py::CAMERA_CATEGORIES` extended with `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh`; DPS heuristic via `CAMERA_STATUS_CODES`. Pure addition, no ID change. |
| 11 | HLS streaming path via cloud allocation | implemented/better | `stream_proxy.py` keeps a stable local playlist, renews the upstream allocation and is unchanged against `origin/main`. |
| 12 | Source renewal and preload | implemented/better | `camera.py::_async_renew_stream_source`, `_async_enable_stream_preload`. `preload_stream` prevents the blocking stop, not HA-core idle. |
| 13 | Snapshot from a fresh source | implemented | `camera.py::async_camera_image` allocates directly without detaching the running worker. |
| 14 | Category/product description on the device | implemented | `device_description.py` sets `model` from `product_name`, `model_id` from `product_id`; "Device type" sensor with DE/EN label. |
| 15 | Cloud DP auto-correction (scale, UOM, aliases) | deferred | High risk and effort; we only add verified interpretations in `interpret.py` and invent no units. |
| 16 | Merge of several device sources | deferred | Our cloud structure is intentionally simple; a merge would destabilize identity and availability. |
| 17 | Multiple accounts / shared devices | deferred | High risk for existing config entries; identifiers `(tuya_project_cloud, id)` and `(tuya, id)` stay stable. |
| 18 | Generic DPs / "all DPCodes" | partial | Known codes and hints are implemented. An `enable_all_dpcodes` switch with disabled extra entities is possible but not part of this stability release. |
| 19 | Typed DPS interpretation | implemented | `interpret.py` for the four codes verified live; further codes only with a checked specification. |
| 20 | Energy history import into the recorder | deferred | Would be a separate service plus endpoint; no benefit for the live image. |
| 21 | IoT Core shadow (EV charger) | implemented/better | `shadow.py`, `entity.py::TuyaShadowEntity`; availability follows real shadow data. Since 2026-11-30, additional presence-driven sensors cover phase power, temperature, current session duration, control-pilot voltage, last session and charging mode with DE/EN states; the wallbox stays read-only except for `x_charge_current` (charge-current setpoint with readback) since 0.4.31. |
| 22 | Special parsers (irrigation, Inkbird) | deferred | Only useful with a concrete device; not mixed into existing entities. |
| 23 | Further platforms (lock, fan, vacuum, …) | deferred | Additive but large; existing entity IDs stay untouched. |
| 24 | IR remote control | deferred | Needs its own learn/send platform; high risk. |
| 25 | Virtual states / functions | deferred | Possible later as a new entity with its own unique ID. |
| 26 | Services (`call_api`, stream URL) | partial/deferred | `call_api` is not adopted (token/path leak). A stream URL would be harmless as a return value only, but stays out due to secrecy rules. |
| 27 | Config flow options | implemented | Scan interval, shadow, camera and WebRTC opt-in with DE/EN texts; `use_entity_categories` and `normalize_units` added on 2026-11-30. New options default to `false`. |
| 28 | DE/EN translations | implemented | Complete pair in `translations/de.json` and `translations/en.json`, synchronized with `strings.json`. |
| 29 | Diagnostics and redaction | implemented/better | Our diagnostics pseudonymize IDs and remove tokens, `local_key`, UID, location data and stream URLs; since 2026-11-30 with `entity_summary` and the new option flags. Xtend's raw output is not copied. |
| 30 | Repairs | implemented | `repairs.py` with four localized issues; an optional WebRTC issue is unnecessary because of the opt-in. |
| 31 | Fine-grained charge-current target | implemented | Since 0.4.34: number "Charge current target" in 0.1 A steps up to the installation maximum; writes still go only to an allowed level via `x_charge_current`. |
| 32 | Averaged charge control | partial | Since 0.4.34: error diffusion between neighbouring levels, off by default, with minimum dwell, dead band and fail-safe. Effect during an active charge is unverified; not a solar surplus controller. |

## Concrete addition in 0.4.26

Camera detection now follows Xtend Tuya: besides `sp`, the categories `sp_wnq`, `jtmspro`, `videolock` and `jtmsbh` are recognized. In addition, an IPC-typical DPS code (`record_mode`, `ipc_work_mode`, `photo_again`, `movement_detect_pic`, `video_request_realtime`, `basic_nightvision`) is enough even when the category is generic. Only present codes are checked; values are not interpreted. Existing entity IDs, unique IDs, device identifiers and automations remain unchanged; new cameras are purely additive.

## Follow-up in 0.4.27

Xtend's visible continuous pan-camera stream uses native HA WebRTC with a user-bound token and matching `uid` in the IPC MQTT hub; its HLS proxy is only a fallback. Adopting that path directly would require switching to user-password, QR or code login and is incompatible with our fixed `accessid`/`secret` login. `rc=0` on MQTT publish only confirms the local paho hand-off, not delivery to the device; the auth/hub context is the most likely but unproven cause of the missing answer. WebRTC therefore stays experimental and off by default; the HLS proxy remains the main path. Only the two low-risk quickwins from rows 1 and 2 were adopted. On the dé EV charger, `x_charge_current` initially had no confirmation DPS: cloud success does not prove a changed current at the device, so the write path stayed locked. Since 0.4.31 only `x_charge_current` with shadow readback is allowed (see `docs/machbarkeit.en.md`).

## Rework on 2026-11-30 (0.4.29)

- **Cause:** Xtend Tuya supplies structured charger shadow fields and DE/EN state texts that we did not use; at the same time, our device names were unreadable for CJK input, extra countdown channels were raw codes, new translation keys had no icons, and platform discovery was limited to setup time.
- **Fix:** Only read-only shadow paths and state texts were adopted (`x_metrics.L1/2/3`, `x_metrics.t/d`, `x_charger_info.cp`, `x_charge_history.t/d/c`, `x_charge_mode.m`, `x_work_state`, `x_alarm.v`), presence-driven and with new unique IDs. CJK-free labels, indexed countdown names, `icons.json`, separate error messages, `entity_summary` in diagnostics, the read-only `get_device_status` service and `DynamicEntityAdder` for cameras were added as well. Authentication, `uid`, `local_key`, LAN merging, `call_api` and the HTTP debug view remain excluded.
- **Risk:** `x_*` scaling is not manufacturer-confirmed `(unverified)`; wrong units would corrupt history and assist evaluation. Therefore presence-driven sensors only, a unit cross-check, deterministic UTC interpretation of naive timestamps and opt-in defaults for categories/normalization. The wallbox stays read-only except for the charge-current setpoint added later (0.4.31); `x_max_current_cfg` and `x_do_charge` are not added as controls.
- **Result:** 308 tests passing, Ruff and format clean. Existing entity IDs, unique IDs, device identifiers and automations are unchanged. Publication as `v0.4.29` only after a passed final gate; no force-push and no moving a tag.

## Result

All relevant Xtend capabilities are mapped and prioritized. The safe, video-, presentation- and charge-current-related part is implemented; risky features (auth-disabling debug views, raw diagnostics, multi-account, cloud DP mutation, user-bound WebRTC hooks) are deliberately excluded. The HLS proxy remains the effective main path for a stable live image.
