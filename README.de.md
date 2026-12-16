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

<p align="center"><strong><a href="README.md">English</a> · Deutsch · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></strong></p>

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

- [Für wen geeignet](#-für-wen-geeignet)
- [Vergleich mit anderen Tuya-Integrationen](#-vergleich-mit-anderen-tuya-integrationen)
- [Voraussetzungen](#-voraussetzungen)
- [Tuya Developer Platform: Projekt und App-Konto einrichten](#️-tuya-developer-platform-projekt-und-app-konto-einrichten)
- [Installation](#️-installation)
- [Konfiguration in Home Assistant](#️-konfiguration-in-home-assistant)
- [Entitäten und Dienste](#-entitäten-und-dienste)
- [Sicherheit und Datenschutz](#-sicherheit-und-datenschutz)
- [Fehlerbehebung](#-fehlerbehebung)
- [Bekannte Grenzen](#️-bekannte-grenzen)
- [Entwicklung und Mitmachen](#‍-entwicklung-und-mitmachen)
- [Projektstatus und Aufnahme in den Katalog](#️-projektstatus-und-aufnahme-in-den-katalog)
- [Lizenz](#-lizenz)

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
| Gleichzeitiger Betrieb | – | Kann neben der offiziellen Integration laufen | Ja; eigene `tuya_project_cloud`-Device-Identifier vermeiden Kollisionen mit Core-Tuya-/Xtend-Registry-Einträgen |

**Wichtig:** Die drei Integrationen haben unterschiedliche Ziele. Dieses Projekt richtet sich an Nutzer mit eigenem Tuya-Cloud-Projekt und interoperablen, stabilen Entitäten. Wer nur „möglichst alle Datenpunkte“ will, ist bei Xtend Tuya besser aufgehoben; wer eine möglichst einfache Standardeinrichtung will, bei der offiziellen Integration. Eine detaillierte, technische Abbildung der Xtend-Funktionen findest du in [Xtend-Feature-Matrix](docs/xtend-feature-matrix.de.md).

## 📋 Voraussetzungen

- Home Assistant **2026.8.0** oder neuer. Geräte-Einträge verwenden nur den eigenen `tuya_project_cloud`-Identifier und vermeiden so Kollisionen mit Core-Tuya- und Xtend-Tuya-Einträgen; `OptionsFlowWithReload` ist bereits seit 2025.8 verfügbar.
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
| Switch | Functions mit `switch`, `onoff`, `power`, `enable`; Boolean- und bestehende Enum-/Integer-/String-Codes bleiben erhalten, Light- und Fan-Codes sind ausgeschlossen |
| Binärsensor | Nur lesbare Boolean-Status-Spezifikationen; bestehende Switches und Sensoren werden ausgeschlossen. Dazu pro Gerät ein diagnostischer `Verbindung`-Sensor, der dem Online-Flag der Cloud folgt |
| Sensor | Lesbare Statuscodes wie `battery`, `temperature`, `humidity`; vier verifizierte Messcodes (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) mit `scale` aus den Specifications und festen Einheiten |
| Number | Integer-Functions mit `min`/`max`/`step`; zusätzlich der Ladestrom-Sollwert der Wallbox |
| Select | Enum-Functions mit mindestens zwei Optionen (z. B. Aufnahmemodus, Verhalten nach Stromausfall); Optionen kommen immer vom Gerät |
| Light | `switch_led` / `led_switch`, optional `bright_value`; gültige Integer-Ranges normalisieren Helligkeit und Schreibwerte |
| Fan | Kategorie `fs`/`fsd`/`fskg`/`ks` oder eindeutige Codes `fan_switch`, `fan_speed`, `fan_mode`, `windspeed`; Ranges und Modi kommen aus Specifications |
| Climate | Kategorie `kt`/`ykq`/`hvac` oder `temp_set`; HVAC-/Fan-/Preset-Modi nur aus echten Enum-Spezifikationen |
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
| Akku-Kamera zeigt schwarzes Bild, die App ein Bild | Die Cloud-HLS-Quelle mancher Akku-Modelle liefert schwarze Frames; die Hersteller-App nutzt einen Peer-to-Peer-Kanal außerhalb der Cloud-API | In der Integration nicht lösbar. Auf Firmware-Updates achten und den Fall in [#20](https://github.com/Ebenhoeh80/tuya_project_cloud/issues/20) melden |

## ⚠️ Bekannte Grenzen

- Nur Cloud-Polling; kein LAN, kein `local_key`, kein Pulsar-Push und keine Geräte-Erkennung über MQTT.
- Für Geräte-, Status- und Shadow-APIs wird `iot-03` nicht verwendet (nicht autorisiert: `28841105`); nur der optionale WebRTC-Pfad holt darüber seine MQTT-Konfiguration.
- Tuya-Rate-Limits gelten pro Projekt; Befehle liegen bei etwa 4 pro Sekunde.
- Die Skalierung der `x_*`-Shadow-Werte stammt aus Community-Referenzen und ist nicht vom Hersteller bestätigt. Unklare Zeiten und Zählerstände bleiben außen vor.
- Die experimentelle WebRTC-Option ist standardmäßig aus; der HLS-Proxy bleibt der wirksame Hauptpfad.
- Ein vollständiges PTZ-Testprotokoll und die Wirkung der gemittelten Ladestromregelung bei echter Ladung sind nicht verifiziert.
- Manche akkubetriebenen Kameramodelle liefern schwarze Frames aus der Tuya-Cloud-HLS-Quelle, während die Hersteller-App über einen Peer-to-Peer-Kanal ein Bild zeigt, den die Cloud-API nicht bereitstellt. Die HLS-Wiedergabe in Home Assistant bleibt bei diesen Modellen schwarz; der Hersteller wurde zu Firmware und Lizenzbedingungen gefragt. Berichte werden in [#20](https://github.com/Ebenhoeh80/tuya_project_cloud/issues/20) gesammelt.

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
