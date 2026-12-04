<p align="center">
  <img src="custom_components/tuya_project_cloud/brand/icon@2x.png" alt="Tuya Project Cloud" width="128">
</p>

<h1 align="center">Tuya Project Cloud for Home Assistant</h1>

<p align="center">
  <a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Sponsor%20on%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor on GitHub"></a>
  <a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Donate-PayPal-00457C.svg?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate via PayPal"></a>
  <a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00.svg?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
</p>

<p align="center">
  <a href="https://github.com/hacs/default"><img src="https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge" alt="HACS Custom"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/releases"><img src="https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud?style=for-the-badge" alt="GitHub Release"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/validate.yml?style=for-the-badge&label=Validate" alt="Validate"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/tests.yml?style=for-the-badge&label=Tests" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge" alt="License: MIT"></a>
</p>

<p align="center"><strong><a href="README.md">English</a> · <a href="README.de.md">Deutsch</a></strong></p>

<p align="center"><strong>Control Tuya devices through your own cloud project – using only an Access ID and Access Secret.</strong></p>

<p align="center">No app login · No runtime user token · No QR login in Home Assistant · <strong>Cloud polling only</strong></p>

---

This integration is deliberately lean: it queries the official Tuya OpenAPI, creates entities from the datapoints (DPS) the devices actually report, and adds IoT Core shadow values and cameras. It is **not a replacement** for the official Tuya integration, but a specialised alternative when authentication must happen through a cloud project only.

## ✨ Highlights

| | | |
| --- | --- | --- |
| ☁️ **Own cloud project** — Access ID and Access Secret, without an app account at runtime | 🚫 **Cloud-only authentication** — no QR login or user token in Home Assistant | 🧩 **Dynamic entities** — devices and datapoints create switches, sensors, numbers, lights, climate and covers |
| 🔋 **IoT Core shadow** — additional wallbox and device values through the thing-shadow API | 📹 **Camera support** — RTSP where suitable, with a local HLS proxy for battery cameras | 🌍 **Complete localisation** — English and German UI text, docs and release notes |


## Contents

- [Who is it for](#who-is-it-for)
- [Comparison with other Tuya integrations](#comparison-with-other-tuya-integrations)
- [Prerequisites](#prerequisites)
- [Tuya Developer Platform: set up the project and app account](#tuya-developer-platform-set-up-the-project-and-app-account)
- [Installation](#installation)
- [Configuration in Home Assistant](#configuration-in-home-assistant)
- [Entities and services](#entities-and-services)
- [Security and privacy](#security-and-privacy)
- [Troubleshooting](#troubleshooting)
- [Known limits](#known-limits)
- [Development and contributing](#development-and-contributing)
- [Project status and catalog inclusion](#project-status-and-catalog-inclusion)
- [License](#license)

## ✨ Who is it for

You want to …

- … use your Tuya devices with the credentials of your **own cloud project** without signing in with an app account at runtime.
- … see additional values the official integration does not show – for example IoT Core shadow data from a wallbox.
- … adjust a compatible wallbox's charging current through a single, tightly scoped datapoint (`x_charge_current`, confirmed by readback).
- … run a camera through a local HLS proxy that transparently renews expiring signed Tuya URLs.
- … get a complete German **and** English UI, maintained documentation and stable entity IDs – new entities are always additive.

If you mainly need broad device coverage with minimal setup, the [official Tuya integration](https://www.home-assistant.io/integrations/tuya/) is usually the better choice. If missing DPS values and energy dashboard entities matter most, have a look at [Xtend Tuya](https://github.com/azerty9971/xtend_tuya).

## 🔀 Comparison with other Tuya integrations

| Feature | Official Tuya integration | Xtend Tuya | Tuya Project Cloud |
| --- | --- | --- | --- |
| Sign-in in Home Assistant | User code from the app, QR code scanned in the app | Optionally without cloud credentials **alongside** the official integration; cloud credentials possible for full coverage | Access ID + Access Secret of your own cloud project only |
| App account needed at runtime | Yes (user code/QR) | No when cloud credentials are used; otherwise app account | **No.** The app account is linked once in the Tuya console |
| Data source | Tuya SDK, cloud push, supported device categories | Adds entities of the official integration and reads additional DPs; per its [project README](https://github.com/azerty9971/xtend_tuya) partly uses "hacks" | Tuya OpenAPI, cloud polling (10–900 s), plus IoT Core shadow |
| Device coverage | Broad but limited to SDK categories | Very broad, including "hidden" DPs | Dynamic from `status`/`functions` and available shadow properties; unknown codes are never invented |
| Additional sensors | Only fields reported by the SDK | Many, partly with auto-correction | Presence-driven shadow sensors (phase power, temperatures, last session), four verified measurement codes with `scale` |
| IoT Core thing shadow | Not part of the integration | Yes | Yes, with readback-confirmed charge-current control; all other configuration values stay read-only |
| Live view | No dedicated proxy for expiring URLs | Own WebRTC/HLS path, partly requiring user-bound tokens | RTSP for mains-powered cameras, local HLS proxy for battery cameras; WebRTC experimental (opt-in) |
| Local control / `local_key` | No | Not in the default path | **No.** Cloud only, no LAN and no `local_key` |
| German and English UI | Yes | Mostly English | Complete DE/EN including form help, icons, error texts and documentation |
| License | Apache-2.0 (Home Assistant Core) | GPL-3.0 | MIT |
| Can run alongside others | – | Can run alongside the official integration | Yes; shared `tuya` identifier links devices from HA 2026.8 on |

**Important:** The three integrations have different goals. This project targets users with their own Tuya cloud project who want interoperable, stable entities. If you mainly want "all datapoints", Xtend Tuya is the better fit; if you want the simplest standard setup, use the official integration. A detailed technical mapping of Xtend features is in the [Xtend feature matrix](docs/xtend-feature-matrix.md).

## 📋 Prerequisites

- Home Assistant **2026.8.0** or newer. From this version on, devices with a shared `tuya` identifier are reliably shown as linked; `OptionsFlowWithReload` has been available since 2025.8. On older installations version 0.4.35 remains usable.
- An account on the [Tuya Developer Platform](https://platform.tuya.com/) and a Smart Life or Tuya app account with at least one device.
- A cloud project with an authorization key (Access ID and Access Secret) and authorised API services.
- HACS or the Home Assistant Marketplace (both list the integration once it is in the catalog).

## 🛠️ Tuya Developer Platform: set up the project and app account

The following steps happen **once in the Tuya console**. In Home Assistant you later enter only the credentials and the region.

### 1. Create a cloud project

1. Sign in at [platform.tuya.com](https://platform.tuya.com/).
2. Open **Cloud → Development** in the left menu and choose **Create Cloud Project**.
3. Enter a project name, select **Smart Home** as the **Development Method** and pick the **Data Center** matching your app account.
4. In the configuration wizard, authorise the offered API services. For smart home projects these are usually *Smart Home Device Management* (or *Smart Home Basic Service*), *IoT Core* and *Device Status Notification*. Menu names differ by project type and console version.
5. Open the project. The **Overview** page shows the **Access ID** (also called *Client ID*) and the **Access Secret** (*Client Secret*) under **Authorization Key**. Store both safely; this guide never displays the secret.

**Finding the region:** In the app, check **Me → Settings → Account and Security → Region**. The project's data center must match it, otherwise devices stay invisible. Mapping: China → `cn`, Western America → `us`, Eastern America → `us_east`, Central Europe → `eu`, Western Europe → `eu_west`, India → `in`, Singapore → `sg`.

### 2. Link the app account to the project

1. Open the project's **Devices** tab.
2. Choose **Link Tuya App Account → Add App Account**. A QR code appears.
3. Scan the QR code with the **Smart Life or Tuya app** and confirm the login in the app (*Confirm login*).
4. In the console choose the device linking method: for a quick start select **Automatic Link** with **Read, Write, Manage** permissions. Confirm with **OK**.
5. Check **All Devices** to see whether your devices appear in the list. Only devices visible there can be reached through the OpenAPI.

One app account can be linked to at most two projects. For a third project you must unlink it from another one first. After adding new devices in the app, check the project's device list and refresh the link if needed.

> **Difference to the official integration:** Its setup asks for a **user code** (app: **Me → ⚙ → Account and Security → User Code**) and has the app scan a QR code shown by Home Assistant. This integration deliberately uses **no** user code and no app password. Linking the app account once in the Tuya console is still required, because otherwise devices are invisible to every cloud project.

### 3. Authorise API services

1. Open the project's **Service API** tab and choose **Go to Authorize**. Alternatively open **Cloud → Cloud Services**, find the service, subscribe (free trial where available) and assign it to the project.
2. Authorise the services you need:
   - **Smart Home Device Management** (or *Smart Home Basic Service*): device list, status and commands. Without it Tuya answers with `28841105`.
   - **IoT Core**: thing shadow data such as wallbox values. Without it the shadow API denies access.
   - **IoT Video Live Stream** (also called *IoT Live Video Stream* in the API reference): stream allocation for cameras.
3. Confirm with **OK**. API changes take effect in Home Assistant after reloading the integration entry.

Device, status and shadow APIs deliberately do not use `iot-03` (not authorised: `28841105`). The opt-in WebRTC path uses `/v1.0/iot-03/open-hub/access-config` only for MQTT configuration; it is off by default.

## ⬇️ Installation

### Marketplace / HACS

1. Open the **Marketplace** in Home Assistant (from 2026.11) or **HACS → Integrations**.
2. Search for **Tuya Project Cloud** and install it. Not listed yet? In HACS choose **Add custom repository**, URL `https://github.com/Ebenhoeh80/tuya_project_cloud`, category **Integration**.
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add Integration → Tuya Project Cloud**.

### Manual

Copy the `custom_components/tuya_project_cloud` folder to `/config/custom_components/` and restart Home Assistant. Then add the integration entry as described above.

## ⚙️ Configuration in Home Assistant

| Field | Meaning |
| --- | --- |
| Access ID | Access ID / client ID from **Overview → Authorization Key** of the Tuya project |
| Access Secret | The matching secret; entered masked in the form |
| Region | Project data center: `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

Pasted values are trimmed; empty values or values containing whitespace are rejected before the cloud call (`credentials_format`). If the secret was rotated, use Home Assistant's reauthentication flow: **Devices & services → Tuya Project Cloud → Reauthenticate**.

| Option | Default | Effect |
| --- | --- | --- |
| Polling interval | 30 s | Cloud polling interval, 10–900 s. Shadow values refresh about once per minute |
| Read IoT Core shadow | on | Creates the additional wallbox sensors |
| Camera platform | on | Creates the camera entities |
| WebRTC (experimental) | off | Advertises native WebRTC hooks; Tuya currently does not answer reliably, HLS remains the main path |
| Charge current control | on | Allows writing `x_charge_current` through the number entity |
| Use entity categories | off | Moves configuration/diagnostic entities into the corresponding sections |
| Normalise units | off | Applies known Tuya units and device classes |

Both opt-in options (`use_entity_categories`, `normalize_units`) default to off so existing dashboards and history are not silently changed. Saving options reloads the entry.

## 🧩 Entities and services

The integration creates entities dynamically from the devices' datapoints. The table lists the main detection rules, not every combination. New entities are added; existing entity IDs and unique IDs stay unchanged.

| Platform | Detection |
| --- | --- |
| Switch | Functions with `switch`, `onoff`, `power`, `enable`; Boolean and existing Enum/Integer/String codes are retained, light and fan codes excluded |
| Binary sensor | Read-only status specifications with Boolean type only; existing switches and sensors are excluded |
| Sensor | Read-only codes such as `battery`, `temperature`, `humidity`; four verified measurement codes (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) with `scale` from the specifications and fixed units |
| Number | Integer functions with `min`/`max`/`step`; plus the wallbox charge-current setpoint |
| Select | Enum functions with at least two options (record mode, power-on behavior); options always come from the device |
| Light | `switch_led` / `led_switch`, optional `bright_value`; valid integer ranges normalize brightness and write values |
| Fan | Category `fs`/`fsd`/`fskg`/`ks` or explicit `fan_switch`, `fan_speed`, `fan_mode`, `windspeed` DPS codes; ranges and modes come from specifications |
| Climate | Category `kt`/`ykq`/`hvac` or `temp_set`; HVAC/fan/preset modes are used only from real Enum specifications |
| Cover | Category `cl`/`curtain`/`jc` or `control`/`position` |
| Sensor (shadow) | Available IoT Core `x_*` properties: work state, voltages, currents, power, energy, charge current, firmware, phase values, temperatures, last session |
| Camera | Categories `sp`, `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` or IPC-typical status codes / functions containing `stream` |

**Wallbox:** Charging current is available as a number entity with the levels reported by the device (for example 6/8/10/13/16 A). Only `x_charge_current` is written, never above the installation maximum. The readback confirms the reported property change, not the physical effect during an active charge; that effect is unverified. `x_do_charge`, `x_max_current_cfg`, earthing, NFC and plug-and-charge settings are **never** written. There is also a target and an "averaged charge control" switch (off by default) that alternates between neighbouring levels when a target cannot be met exactly. The code path is active only while charging; "unverified" refers to the missing physical verification against the measured phase current, not to a missing code path. It is not a solar surplus controller.

**Camera:** Mains-powered cameras use RTSP directly with proactive renewal before URL expiry. Battery-powered cameras run through the local HLS reverse proxy with a stable playlist. Historically, the door viewer has shown both visible video after MIME normalisation and, later, loading-spinner problems again; the cause is not conclusively clarified. The proxy renews the Tuya source automatically and restarting the stream helps when a spinner appears. The Smart Life app has no ONVIF or RTSP switch.

**Service:** `tuya_project_cloud.get_device_status` returns cached, redacted status data and optionally shadow values. It sends no commands. Parameters are `device_id` and `include_shadow`; the response contains `name`, `online`, `status` and, with `include_shadow`, an additional `shadow` object.

## 🔒 Security and privacy

- At runtime only the project's Access ID and Access Secret are used – no app password, user code or user token.
- Credentials live in the Home Assistant config entry and are not additionally encrypted there. The secret is masked in the form.
- Diagnostics and the status service remove tokens, secrets, `local_key`, UID, location data, stream URLs and `m3u8`; device IDs are pseudonymised.
- Local proxy URLs contain an opaque 144-bit token. It acts like an access key to the live stream and should not be shared.
- The proxy only fetches public http(s) hosts, checks redirects, caps response sizes and sets security headers. Resolved DNS names are not re-checked.
- Wallbox control is a physical function: use automations with low write rates and verify them during a real charge.

Details: [SECURITY.md](SECURITY.md).

## 🩺 Troubleshooting

| Symptom | Likely cause | Solution |
| --- | --- | --- |
| No devices after setup | App account not linked or wrong region | Check **Devices → Link Tuya App Account** in the Tuya console; compare the region with the app |
| Error `28841105` | API service not authorised | Check **Service API → Go to Authorize** or **Cloud → Cloud Services** |
| `invalid_auth` | Wrong or rotated secret, or whitespace | Reauthenticate; copy values from the console and remove whitespace |
| `cannot_connect` | Wrong region or no network connectivity | Correct the region and check OpenAPI reachability |
| Log: `exceeds 20 pages` | Tuya reports more than about 2,000 devices; devices beyond that are not read | Narrow the project scope; the warning contains no IDs |
| Wallbox shows `2003` / `2009` | Device does not offer the legacy `/status` and `/functions` endpoints | Expected for IoT Core devices; shadow sensors still work |
| Camera shows only a spinner | Tuya source, MIME or playlist issue; historically inconsistent | Restart the stream; the proxy renews the source. No ONVIF/RTSP switch in the app |
| Stream ends with `404` | Signed Tuya URL expired | The proxy allocates a fresh source; restart the stream if needed |
| WebRTC error at HA startup | Experimental path without a device answer | Known and harmless; `enable_webrtc` is off by default. If enabled, turn it off again and use HLS |

## ⚠️ Known limits

- Cloud polling only; no LAN, no `local_key`, no Pulsar push and no MQTT-based device discovery.
- Device, status and shadow APIs do not use `iot-03` (not authorised: `28841105`); only the optional WebRTC path retrieves its MQTT configuration from there.
- Tuya rate limits apply per project; commands are around 4 per second.
- Scaling of `x_*` shadow values comes from community references and is not confirmed by the manufacturer. Ambiguous times and raw counters are omitted.
- WebRTC is experimental and off by default; the HLS proxy remains the effective main path.
- A full PTZ test record and the effect of averaged charge control during an active charge are not verified.

## 🧑‍💻 Development and contributing

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements_test.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check custom_components tests
.venv\Scripts\python -m ruff format --check custom_components tests
```

Background and decisions: [architecture](docs/architektur.md), [feasibility](docs/machbarkeit.md), [API test plan](docs/api-testplan.md), [Xtend feature matrix](docs/xtend-feature-matrix.md). German versions are linked from the [German README](README.de.md).

Please report bugs and feature requests through [GitHub issues](https://github.com/Ebenhoeh80/tuya_project_cloud/issues). Do not publish credentials, tokens, stream URLs or raw device IDs in logs or screenshots. Documentation changes are always made in German **and** English.

## 🗂️ Project status and catalog inclusion

The current version overview is in the [CHANGELOG.md](CHANGELOG.md). The technical requirements for inclusion in the HACS/Marketplace catalog are met:

- one repository, one integration under `custom_components/tuya_project_cloud/`;
- `hacs.json` and `manifest.json` with `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners` and `categories`;
- complete `translations/en.json` and `translations/de.json` plus `icons.json`;
- brand assets under `custom_components/tuya_project_cloud/brand/`, MIT license, repository description, topics and enabled issues;
- GitHub Actions for **Hassfest** and the **HACS Action** on every push and pull request;
- full GitHub releases with a ZIP asset (`tuya_project_cloud.zip`) and DE/EN release notes; tag and manifest version match.

Inclusion itself happens through a pull request to the `integration` list in `hacs/default` (alphabetical order) by the repository owner, with links to the green validation runs and the latest release. Until then the integration can be installed as a custom repository.

## 📄 License

MIT – see [LICENSE](LICENSE).

[badge-hacs]: https://img.shields.io/badge/HACS-Custom-orange.svg
[hacs-action]: https://hacs.xyz/docs/publish/integration/
[badge-release]: https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud
[releases]: https://github.com/Ebenhoeh80/tuya_project_cloud/releases
[badge-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml/badge.svg
[workflow-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml
[badge-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml/badge.svg
[workflow-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml

---

<details>
<summary>Deutsch</summary>

<p align="center">
  <img src="custom_components/tuya_project_cloud/brand/icon@2x.png" alt="Tuya Project Cloud" width="128">
</p>

<h1 align="center">Tuya Project Cloud für Home Assistant</h1>

<p align="center">
  <a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Sponsor%20auf%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor auf GitHub"></a>
  <a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Über%20PayPal%20spenden-00457C.svg?style=for-the-badge&logo=paypal&logoColor=white" alt="Über PayPal spenden"></a>
  <a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00.svg?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
</p>

<p align="center">
  <a href="https://github.com/hacs/default"><img src="https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge" alt="HACS Custom"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/releases"><img src="https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud?style=for-the-badge" alt="GitHub-Release"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/validate.yml?style=for-the-badge&label=Validierung" alt="Validierung"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/tests.yml?style=for-the-badge&label=Tests" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Lizenz-MIT-green.svg?style=for-the-badge" alt="Lizenz: MIT"></a>
</p>

<p align="center"><strong><a href="README.md">English</a> · <a href="README.de.md">Deutsch</a></strong></p>

<p align="center"><strong>Tuya-Geräte über das eigene Cloud-Projekt steuern – ausschließlich mit Access ID und Access Secret.</strong></p>

<p align="center">Kein App-Login · Kein Benutzer-Token zur Laufzeit · Kein QR-Login in Home Assistant · <strong>nur Cloud-Polling</strong></p>

---

Diese Integration ist bewusst schlank: Sie fragt die offizielle Tuya-OpenAPI ab, erzeugt Entitäten aus den tatsächlich gemeldeten Datenpunkten (DPS) und ergänzt IoT-Core-Shadow-Werte sowie Kameras. Sie ist **kein Ersatz** für die offizielle Tuya-Integration, sondern eine spezialisierte Alternative, wenn die Anmeldung nur über ein Cloud-Projekt erfolgen soll.

## ✨ Highlights

| | | |
| --- | --- | --- |
| ☁️ **Eigenes Cloud-Projekt** — Access ID und Access Secret, ohne App-Konto zur Laufzeit | 🚫 **Nur Cloud-Anmeldung** — kein QR-Login oder Benutzer-Token in Home Assistant | 🧩 **Dynamische Entitäten** — Geräte und Datenpunkte liefern Switches, Sensoren, Numbers, Lights, Climate und Covers |
| 🔋 **IoT-Core-Shadow** — zusätzliche Wallbox- und Gerätewerte über die Thing-Shadow-API | 📹 **Kamera-Unterstützung** — RTSP wo passend, plus lokaler HLS-Proxy für Batteriekameras | 🌍 **Vollständige Lokalisierung** — englische und deutsche Oberfläche, Doku und Release-Notes |


## Inhalt

- [Für wen geeignet](#für-wen-geeignet)
- [Vergleich mit anderen Tuya-Integrationen](#vergleich-mit-anderen-tuya-integrationen)
- [Voraussetzungen](#voraussetzungen)
- [Tuya Developer Platform: Projekt und App-Konto einrichten](#tuya-developer-platform-projekt-und-app-konto-einrichten)
- [Installation](#installation)
- [Konfiguration in Home Assistant](#konfiguration-in-home-assistant)
- [Entitäten und Dienste](#entitäten-und-dienste)
- [Sicherheit und Datenschutz](#sicherheit-und-datenschutz)
- [Fehlerbehebung](#fehlerbehebung)
- [Bekannte Grenzen](#bekannte-grenzen)
- [Entwicklung und Mitmachen](#entwicklung-und-mitmachen)
- [Projektstatus und Aufnahme in den Katalog](#projektstatus-und-aufnahme-in-den-katalog)
- [Lizenz](#lizenz)

## ✨ Für wen geeignet

Du möchtest …

- … deine Tuya-Geräte mit den Zugangsdaten deines **eigenen Cloud-Projekts** nutzen und dich nicht zur Laufzeit mit einem App-Konto anmelden.
- … zusätzliche Werte sehen, die die offizielle Integration nicht anzeigt – zum Beispiel IoT-Core-Shadow-Daten einer Wallbox.
- … den Ladestrom einer kompatiblen Wallbox über einen einzigen, klar begrenzten Datenpunkt regeln (`x_charge_current`, mit Readback bestätigt).
- … eine Kamera über einen lokalen HLS-Proxy betreiben, der ablaufende signierte Tuya-URLs transparent erneuert.
- … deutsche **und** englische Oberfläche, gepflegte Dokumentation und stabile Entity-IDs – neue Entitäten sind immer additiv.

Wenn du dagegen möglichst viele Geräteklassen mit möglichst wenig Einrichtung brauchst, ist die [offizielle Tuya-Integration](https://www.home-assistant.io/integrations/tuya/) meist die bessere Wahl. Wenn dir vor allem fehlende DPS-Werte und Energie-Dashboard-Entitäten wichtig sind, ist [Xtend Tuya](https://github.com/azerty9971/xtend_tuya) einen Blick wert.

## 🔀 Vergleich mit anderen Tuya-Integrationen

| Merkmal | Offizielle Tuya-Integration | Xtend Tuya | Tuya Project Cloud |
| --- | --- | --- | --- |
| Anmeldung in Home Assistant | User Code aus der App, QR-Code in der App scannen | Optional ohne Cloud-Zugangsdaten **neben** der offiziellen Integration; für volle Abdeckung Cloud-Zugangsdaten möglich | Nur Access ID + Access Secret des eigenen Cloud-Projekts |
| App-Konto zur Laufzeit nötig | Ja (User Code/QR) | Nein, wenn Cloud-Zugangsdaten verwendet werden; sonst App-Konto | **Nein.** Das App-Konto wird einmalig in der Tuya-Konsole verknüpft |
| Datenquelle | Tuya SDK, Cloud Push, unterstützte Gerätekategorien | Ergänzt Entitäten der offiziellen Integration und liest zusätzliche DPs; laut [Projekt-README](https://github.com/azerty9971/xtend_tuya) teilweise mit „Hacks“ | Tuya-OpenAPI, Cloud-Polling (10–900 s), zusätzlich IoT-Core-Shadow |
| Geräteabdeckung | Breit, aber auf SDK-Kategorien begrenzt | Sehr breit, auch „versteckte“ DPs | Dynamisch aus `status`/`functions` und vorhandenen Shadow-Properties; unbekannte Codes werden nicht erfunden |
| Zusätzliche Sensoren | Nur vom SDK gemeldete Felder | Viele, teils mit Autokorrektur | Präsenzgesteuerte Shadow-Sensoren (z. B. Phasenleistung, Temperaturen, letzte Ladung), vier verifizierte Messcodes mit `scale` |
| IoT-Core-Thing-Shadow | Nicht Bestandteil der Integration | Ja | Ja, mit Readback-bestätigter Ladestromsteuerung; alle anderen Konfigurationswerte bleiben lesend |
| Livebild | Kein eigener Proxy für ablaufende URLs | Eigener WebRTC-/HLS-Pfad, setzt teilweise benutzergebundene Tokens voraus | RTSP bei netzversorgten, lokaler HLS-Proxy bei batteriebetriebenen Kameras; WebRTC experimentell (Opt-in) |
| Lokale Steuerung / `local_key` | Nein | Nein im Standardpfad | **Nein.** Cloud only, kein LAN und kein `local_key` |
| Deutsche und englische UI | Ja | Überwiegend englisch | Vollständig DE/EN inklusive Formularhilfen, Icons, Fehlertexten und Doku |
| Lizenz | Apache-2.0 (Home Assistant Core) | GPL-3.0 | MIT |
| Gleichzeitiger Betrieb | – | Kann neben der offiziellen Integration laufen | Ja; gemeinsamer `tuya`-Identifier verknüpft Geräte ab HA 2026.8 |

**Wichtig:** Die drei Integrationen haben unterschiedliche Ziele. Dieses Projekt richtet sich an Nutzer mit eigenem Tuya-Cloud-Projekt und interoperablen, stabilen Entitäten. Wer nur „möglichst alle Datenpunkte“ will, ist bei Xtend Tuya besser aufgehoben; wer eine möglichst einfache Standardeinrichtung will, bei der offiziellen Integration. Eine detaillierte, technische Abbildung der Xtend-Funktionen findest du in [Xtend-Feature-Matrix](docs/xtend-feature-matrix.de.md).

## 📋 Voraussetzungen

- Home Assistant **2026.8.0** oder neuer. Ab dieser Version werden Geräte mit gemeinsamem `tuya`-Identifier zuverlässig als verknüpft dargestellt; `OptionsFlowWithReload` ist bereits seit 2025.8 verfügbar. Auf älteren Installationen bleibt Version 0.4.35 nutzbar.
- Ein Konto auf der [Tuya Developer Platform](https://platform.tuya.com/) und ein Smart-Life- oder Tuya-App-Konto mit mindestens einem Gerät.
- Ein Cloud-Projekt mit Authorization Key (Access ID und Access Secret) und freigeschalteten API-Diensten.
- HACS oder der Home-Assistant-Marketplace (beide zeigen die Integration an, sobald sie im Katalog gelistet ist).

## 🛠️ Tuya Developer Platform: Projekt und App-Konto einrichten

Die folgenden Schritte geschehen **einmalig in der Tuya-Konsole**. In Home Assistant gibst du später nur die Zugangsdaten und die Region ein.

### 1. Cloud-Projekt anlegen

1. Anmelden auf [platform.tuya.com](https://platform.tuya.com/).
2. Im linken Menü **Cloud → Development** öffnen und **Create Cloud Project** wählen.
3. Einen Projektnamen vergeben, als **Development Method** zwingend **Smart Home** wählen und den zur App passenden **Data Center** auswählen.
4. Im Konfigurationsassistenten die angebotenen API-Dienste autorisieren. Für Smart-Home-Projekte sind das üblicherweise *Smart Home Device Management* (bzw. *Smart Home Basic Service*), *IoT Core* und *Device Status Notification*. Die Menünamen weichen je nach Projekttyp und Konsolenversion ab.
5. Das Projekt öffnen. Auf der Seite **Overview** stehen unter **Authorization Key** die **Access ID** (auch *Client ID*) und das **Access Secret** (auch *Client Secret*). Beide sicher aufbewahren; das Secret wird in dieser Anleitung nie angezeigt.

**Region bestimmen:** In der App unter **Me → Settings → Account and Security → Region** nachsehen. Der Data Center des Projekts muss zu dieser Region passen, sonst bleiben die Geräte unsichtbar. Die Zuordnung lautet: China → `cn`, Western America → `us`, Eastern America → `us_east`, Central Europe → `eu`, Western Europe → `eu_west`, India → `in`, Singapur → `sg`.

### 2. App-Konto mit dem Projekt verknüpfen

1. Im Projekt den Reiter **Devices** öffnen.
2. **Link Tuya App Account → Add App Account** wählen. Es erscheint ein QR-Code.
3. Den QR-Code mit der **Smart-Life- oder Tuya-App** scannen und in der App die Anmeldung bestätigen (*Confirm login*).
4. In der Konsole die Geräteverknüpfung wählen: für den schnellen Start **Automatic Link** und die Berechtigungen **Read, Write, Manage**. Mit **OK** abschließen.
5. Unter **All Devices** prüfen, ob die Geräte in der Liste stehen. Erst dort sichtbare Geräte sind für die OpenAPI erreichbar.

Ein App-Konto kann mit höchstens zwei Projekten verknüpft werden. Wer ein drittes Projekt braucht, muss die Verknüpfung zuvor in der Konsole lösen. Nachdem in der App neue Geräte hinzugefügt wurden, die Geräteliste im Projekt prüfen und bei Bedarf die Verknüpfung erneuern.

> **Unterschied zur offiziellen Integration:** Deren Setup fragt einen **User Code** ab (App: **Me → ⚙ → Account and Security → User Code**) und lässt Home Assistant einen QR-Code von der App scannen. Diese Integration nutzt bewusst **keinen** User Code und kein App-Passwort. Die einmalige Verknüpfung des App-Kontos in der Tuya-Konsole ist trotzdem nötig, weil Geräte sonst in keinem Cloud-Projekt erscheinen.

### 3. API-Dienste freischalten

1. Im Projekt den Reiter **Service API** öffnen und **Go to Authorize** wählen. Alternativ: **Cloud → Cloud Services**, Dienst suchen, ein Abo bzw. die kostenlose Testversion aktivieren und anschließend dem Projekt zuordnen.
2. Folgende Dienste freischalten, je nachdem, welche Funktionen genutzt werden sollen:
   - **Smart Home Device Management** (oder *Smart Home Basic Service*): Geräteliste, Status und Befehle. Ohne Freischaltung antwortet Tuya mit `28841105`.
   - **IoT Core**: Thing-Shadow-Daten, zum Beispiel die Wallbox-Werte. Ohne Freischaltung verweigert die Shadow-API den Zugriff.
   - **IoT Video Live Stream** (in der API-Referenz auch *IoT Live Video Stream*): Stream-Allokation für Kameras.
3. Die Zuordnung mit **OK** bestätigen. Änderungen an API-Diensten wirken in Home Assistant nach einem Reload des Integrations-Eintrags.

Für Geräte-, Status- und Shadow-APIs wird `iot-03` bewusst nicht verwendet (nicht autorisiert: `28841105`). Der optional aktivierte WebRTC-Pfad nutzt `/v1.0/iot-03/open-hub/access-config` ausschließlich für die MQTT-Konfiguration; er ist standardmäßig aus.

## ⬇️ Installation

### Marketplace / HACS

1. In Home Assistant den **Marketplace** (ab 2026.11) bzw. **HACS → Integrationen** öffnen.
2. Nach **Tuya Project Cloud** suchen und installieren. Noch nicht im Katalog? Unter HACS **Benutzerdefiniertes Repository hinzufügen**, URL `https://github.com/Ebenhoeh80/tuya_project_cloud`, Kategorie **Integration**.
3. Home Assistant neu starten.
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Tuya Project Cloud** wählen.

### Manuell

Den Ordner `custom_components/tuya_project_cloud` nach `/config/custom_components/` kopieren und Home Assistant neu starten. Danach wie oben den Integrations-Eintrag anlegen.

## ⚙️ Konfiguration in Home Assistant

| Feld | Bedeutung |
| --- | --- |
| Access ID | Access ID / Client ID aus **Overview → Authorization Key** des Tuya-Projekts |
| Access Secret | Das zugehörige Secret; wird im Formular verdeckt eingegeben |
| Region | Data Center des Projekts: `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

Eingefügte Werte werden getrimmt; leere Werte oder Werte mit Leerzeichen werden vor dem Cloud-Aufruf abgewiesen (`credentials_format`). Bei einem rotierten Secret nutzt die Integration die HA-Reauthentifizierung: **Geräte & Dienste → Tuya Project Cloud → Neu authentifizieren**.

| Option | Standard | Wirkung |
| --- | --- | --- |
| Abfrageintervall | 30 s | Cloud-Polling-Intervall, erlaubt 10–900 s. Shadow-Werte werden etwa einmal pro Minute aktualisiert |
| IoT-Core-Shadow lesen | an | Erzeugt die zusätzlichen Wallbox-Sensoren |
| Kamera-Plattform | an | Erzeugt die Kamera-Entitäten |
| WebRTC (experimentell) | aus | Bietet native WebRTC-Hooks an; Tuya antwortet derzeit nicht zuverlässig, HLS bleibt Hauptpfad |
| Ladestromsteuerung | an | Erlaubt das Schreiben von `x_charge_current` über die Number-Entität |
| Entitätskategorien nutzen | aus | Ordnet Konfigurations-/Diagnose-Entitäten in die entsprechenden Bereiche ein |
| Einheiten normalisieren | aus | Wendet bekannte Tuya-Einheiten und Device-Classes an |

Beide Opt-in-Optionen (`use_entity_categories`, `normalize_units`) sind standardmäßig aus, damit bestehende Dashboards und Verläufe nicht still verändert werden. Das Speichern der Optionen lädt den Eintrag neu.

## 🧩 Entitäten und Dienste

Die Integration erzeugt Entitäten dynamisch aus den Datenpunkten der Geräte. Die Tabelle nennt die wichtigsten Erkennungsregeln, nicht jede Kombination. Neue Entitäten kommen hinzu, vorhandene Entity-IDs und Unique-IDs bleiben unverändert.

| Plattform | Erkennung |
| --- | --- |
| Switch | Functions mit `switch`, `onoff`, `power`, `enable`; Boolean- und bestehende Enum-/Integer-/String-Codes bleiben erhalten, Light-Codes sind ausgeschlossen |
| Sensor | Lesbare Statuscodes wie `battery`, `temperature`, `humidity`; vier verifizierte Messcodes (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) mit `scale` aus den Specifications und festen Einheiten |
| Number | Integer-Functions mit `min`/`max`/`step`; zusätzlich der Ladestrom-Sollwert der Wallbox |
| Select | Enum-Functions mit mindestens zwei Optionen (z. B. Aufnahmemodus, Verhalten nach Stromausfall); Optionen kommen immer vom Gerät |
| Light | `switch_led` / `led_switch`, optional `bright_value` |
| Climate | Kategorie `kt`/`ykq`/`hvac` oder `temp_set` |
| Cover | Kategorie `cl`/`curtain`/`jc` oder `control`/`position` |
| Sensor (Shadow) | Vorhandene IoT-Core-`x_*`-Properties: Arbeitszustand, Spannungen, Ströme, Leistung, Energie, Ladestrom, Firmware, Phasenwerte, Temperaturen, letzte Ladung |
| Kamera | Kategorien `sp`, `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` oder IPC-typische Statuscodes / Functions mit `stream` |

**Wallbox:** Der Ladestrom ist als Number-Entität mit den vom Gerät gemeldeten Stufen (beispielsweise 6/8/10/13/16 A) einstellbar. Es wird ausschließlich `x_charge_current` geschrieben, nie über das Installationsmaximum hinaus. Der Readback bestätigt die gemeldete Property-Änderung, nicht die physische Wirkung bei aktiver Ladung; diese ist nicht verifiziert. `x_do_charge`, `x_max_current_cfg`, Erdungs-, NFC- und Plug-and-Charge-Einstellungen werden **nie** geschrieben. Zusätzlich gibt es das Ziel und den Schalter „Gemittelte Ladestrom-Regelung“ (standardmäßig aus), der zwischen Nachbarstufen wechselt, wenn ein Zielwert nicht exakt erreichbar ist. Die Regelung greift implementierungsseitig nur bei aktivem Laden; „nicht verifiziert“ bedeutet hier die fehlende physikalische Prüfung am gemessenen Phasenstrom, nicht ein fehlender Codepfad. Sie ersetzt keine PV-Überschusssteuerung.

**Kamera:** Netzbetriebene Kameras nutzen direkt RTSP mit proaktiver Erneuerung vor Ablauf der URL. Batteriebetriebene Kameras laufen über den lokalen HLS-Re-Proxy mit stabiler Playlist. Beim Türspion sind historisch sowohl sichtbares Video nach der MIME-Normalisierung als auch später erneut Lade-Spinner-Probleme dokumentiert; die Ursache ist nicht abschließend geklärt. Der Proxy erneuert die Tuya-Quelle automatisch; ein Stream-Neustart hilft bei einem Spinner. Es gibt in der Smart-Life-App keinen ONVIF- oder RTSP-Schalter.

**Dienst:** `tuya_project_cloud.get_device_status` gibt zwischengespeicherte, redaktierte Statusdaten und optional Shadow-Werte zurück. Er sendet keine Befehle. Die Parameter sind `device_id` und `include_shadow`; die Antwort enthält `name`, `online`, `status` und bei `include_shadow` zusätzlich `shadow`.

## 🔒 Sicherheit und Datenschutz

- Zur Laufzeit werden nur Access ID und Access Secret des Projekts verwendet – kein App-Passwort, kein User Code und kein Benutzer-Token.
- Zugangsdaten liegen im Home-Assistant-Konfigurationseintrag und werden dort nicht zusätzlich verschlüsselt. Das Secret wird im Formular verdeckt eingegeben.
- Diagnostics und der Status-Dienst entfernen Tokens, Secrets, `local_key`, UID, Standortdaten, Stream-URLs und `m3u8`; Geräte-IDs werden pseudonymisiert.
- Die lokalen Proxy-URLs enthalten einen opaken 144-Bit-Token. Er wirkt wie ein Zugangsschlüssel zum Livestream und sollte nicht geteilt werden.
- Der Proxy ruft nur öffentliche http(s)-Hosts ab, prüft Weiterleitungen, begrenzt Antwortgrößen und setzt Sicherheits-Header. Aufgelöste DNS-Namen werden nicht erneut geprüft.
- Die Wallbox-Steuerung ist eine physische Funktion: Automationen mit niedriger Schreibrate verwenden und bei echter Ladung prüfen.

Details: [SECURITY.md](SECURITY.md).

## 🩺 Fehlerbehebung

| Symptom | Wahrscheinliche Ursache | Lösung |
| --- | --- | --- |
| Keine Geräte nach der Einrichtung | App-Konto nicht verknüpft oder falsche Region | In der Tuya-Konsole **Devices → Link Tuya App Account** prüfen; Region mit der App vergleichen |
| Fehler `28841105` | API-Dienst nicht freigeschaltet | **Service API → Go to Authorize** bzw. **Cloud → Cloud Services** prüfen |
| `invalid_auth` | Secret falsch, rotiert oder mit Leerzeichen | Neu authentifizieren; Werte aus der Konsole kopieren und Leerzeichen entfernen |
| `cannot_connect` | Falsche Region oder keine Netzwerkverbindung | Region korrigieren und Erreichbarkeit der OpenAPI prüfen |
| Log: `exceeds 20 pages` | Tuya meldet mehr als rund 2.000 Geräte; darüber hinausgehende Geräte werden nicht gelesen | Projektumfang eingrenzen; die Warnung enthält keine IDs |
| Wallbox zeigt `2003` / `2009` | Gerät bot die klassischen `/status`- und `/functions`-Endpunkte nicht an | Erwartet bei IoT-Core-Geräten; die Shadow-Sensoren funktionieren trotzdem |
| Kamera zeigt nur einen Spinner | Tuya-Quelle oder MIME-/Playlist-Problem; historisch uneinheitlich | Stream neu starten; der Proxy erneuert die Quelle. Kein ONVIF/RTSP-Schalter in der App |
| Stream endet mit `404` | Signierte Tuya-URL abgelaufen | Der Proxy allokiert neu; bei Bedarf den Stream neu starten |
| WebRTC-Fehler beim HA-Start | Experimenteller Pfad ohne Antwort des Geräts | Bekannt und harmlos; `enable_webrtc` ist standardmäßig aus. Falls aktiviert, Option deaktivieren und HLS nutzen |

## ⚠️ Bekannte Grenzen

- Nur Cloud-Polling; kein LAN, kein `local_key`, kein Pulsar-Push und keine Geräte-Erkennung über MQTT.
- Für Geräte-, Status- und Shadow-APIs wird `iot-03` nicht verwendet (nicht autorisiert: `28841105`); nur der optionale WebRTC-Pfad holt darüber seine MQTT-Konfiguration.
- Tuya-Rate-Limits gelten pro Projekt; Befehle liegen bei etwa 4 pro Sekunde.
- Die Skalierung der `x_*`-Shadow-Werte stammt aus Community-Referenzen und ist nicht vom Hersteller bestätigt. Unklare Zeiten und Zählerstände bleiben außen vor.
- Die experimentelle WebRTC-Option ist standardmäßig aus; der HLS-Proxy bleibt der wirksame Hauptpfad.
- Ein vollständiges PTZ-Testprotokoll und die Wirkung der gemittelten Ladestromregelung bei echter Ladung sind nicht verifiziert.

## 🧑‍💻 Entwicklung und Mitmachen

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements_test.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check custom_components tests
.venv\Scripts\python -m ruff format --check custom_components tests
```

Hintergründe und Entscheidungen: [Architektur](docs/architektur.de.md), [Machbarkeit](docs/machbarkeit.de.md), [API-Testplan](docs/api-testplan.de.md), [Xtend-Feature-Matrix](docs/xtend-feature-matrix.de.md). Die englischen Fassungen stehen in der [README](README.md).

Bug-Reports und Feature-Wünsche bitte über [GitHub Issues](https://github.com/Ebenhoeh80/tuya_project_cloud/issues). In Logs und Screenshots bitte keine Zugangsdaten, Tokens, Stream-URLs oder Rohgeräte-IDs veröffentlichen. Änderungen an der Dokumentation erfolgen immer in Deutsch **und** Englisch.

## 🗂️ Projektstatus und Aufnahme in den Katalog

Die aktuelle Versionsübersicht steht im [CHANGELOG.md](CHANGELOG.md). Die technischen Voraussetzungen für die Aufnahme in den HACS-/Marketplace-Katalog sind erfüllt:

- ein Repository, eine Integration unter `custom_components/tuya_project_cloud/`;
- `hacs.json` und `manifest.json` mit `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners` und `categories`;
- vollständige `translations/en.json` und `translations/de.json` sowie `icons.json`;
- Brand-Assets unter `custom_components/tuya_project_cloud/brand/`, MIT-Lizenz, Repository-Beschreibung, Topics und aktivierte Issues;
- GitHub Actions für **Hassfest** und **HACS Action** bei jedem Push und Pull Request;
- vollständige GitHub-Releases mit ZIP-Asset (`tuya_project_cloud.zip`) und DE/EN-Release-Notes; Tag und Manifest-Version stimmen überein.

Die Aufnahme selbst erfolgt über einen Pull Request in `hacs/default` (`integration` Liste, alphabetisch sortiert) durch den Repository-Inhaber, mit Links zu den grünen Validierungsläufen und zum neuesten Release. Bis zur Aufnahme kann die Integration als benutzerdefiniertes Repository installiert werden.

## 📄 Lizenz

MIT – siehe [LICENSE](LICENSE).

[badge-hacs]: https://img.shields.io/badge/HACS-Custom-orange.svg
[hacs-action]: https://hacs.xyz/docs/publish/integration/
[badge-release]: https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud
[releases]: https://github.com/Ebenhoeh80/tuya_project_cloud/releases
[badge-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml/badge.svg
[workflow-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml
[badge-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml/badge.svg
[workflow-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml

---

## ❤️ Dieses Projekt unterstützen

<div align="center">

**Ich entwickle und betreue diese Integration in meiner freien Zeit und trage die Entwicklungskosten selbst.**

Wenn sie dir Zeit oder Mühe erspart, hilft ein kleiner freiwilliger Beitrag, das Projekt weiterzuführen. Jeder Beitrag wird geschätzt.

<a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Sponsor%20auf%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor auf GitHub" height="42"></a>
<a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Über%20PayPal%20spenden-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Über PayPal spenden" height="42"></a>
<a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee" height="42"></a>

</div>

</details>

---

## ❤️ Support this project

<div align="center">

**I build and maintain this integration in my free time and cover the development costs out of my own pocket.**

If it saves you time or helps your setup, a small voluntary contribution keeps the project moving. Every contribution is appreciated.

<a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Sponsor%20on%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor on GitHub" height="42"></a>
<a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Donate-PayPal-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate via PayPal" height="42"></a>
<a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee" height="42"></a>

</div>
