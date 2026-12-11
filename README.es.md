<p align="center">
  <img src="custom_components/tuya_project_cloud/brand/icon@2x.png" alt="Tuya Project Cloud" width="128">
</p>

<h1 align="center">Tuya Project Cloud para Home Assistant</h1>

<p align="center">
  <a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Patrocinar%20en%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Patrocinar en GitHub"></a>
  <a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Donar%20con%20PayPal-00457C.svg?style=for-the-badge&logo=paypal&logoColor=white" alt="Donar con PayPal"></a>
  <a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00.svg?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
</p>

<p align="center">
  <a href="https://github.com/hacs/default"><img src="https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge" alt="HACS Custom"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/releases"><img src="https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud?style=for-the-badge" alt="Release de GitHub"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/validate.yml?style=for-the-badge&label=Validaci%C3%B3n" alt="Validación"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/tests.yml?style=for-the-badge&label=Tests" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licencia-MIT-green.svg?style=for-the-badge" alt="Licencia: MIT"></a>
</p>

<p align="center"><strong><a href="README.md">English</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · Español</strong></p>

<p align="center"><strong>Controla tus dispositivos Tuya a través de tu propio proyecto cloud, solo con un Access ID y un Access Secret.</strong></p>

<p align="center">Sin inicio de sesión en la app · Sin token de usuario en tiempo de ejecución · Sin inicio de sesión por QR en Home Assistant · <strong>solo sondeo en la nube</strong></p>

---

Esta integración es deliberadamente ligera: consulta la API OpenAPI oficial de Tuya, crea entidades a partir de los puntos de datos (DPS) que los dispositivos informan realmente, y añade valores shadow de IoT Core y cámaras. **No es un reemplazo** de la integración oficial de Tuya, sino una alternativa especializada para cuando la autenticación debe hacerse solo a través de un proyecto cloud.

## ✨ Destacados

| | | |
| --- | --- | --- |
| ☁️ **Proyecto cloud propio** — Access ID y Access Secret, sin cuenta de app en tiempo de ejecución | 🚫 **Autenticación solo en la nube** — sin inicio de sesión por QR ni token de usuario en Home Assistant | 🧩 **Entidades dinámicas** — los dispositivos y puntos de datos crean switches, sensores, números, luces, climatización y persianas |
| 🔋 **Shadow de IoT Core** — valores adicionales de wallbox y dispositivos mediante la API thing-shadow | 📹 **Soporte de cámaras** — RTSP donde sea adecuado, con un proxy HLS local para cámaras de batería | 🌍 **Localización completa** — textos de interfaz, documentación y notas de versión en inglés y alemán |


## Índice

- [Para quién es](#-para-quién-es)
- [Comparación con otras integraciones de Tuya](#-comparación-con-otras-integraciones-de-tuya)
- [Requisitos previos](#-requisitos-previos)
- [Tuya Developer Platform: crear el proyecto y vincular la cuenta de la app](#️-tuya-developer-platform-crear-el-proyecto-y-vincular-la-cuenta-de-la-app)
- [Instalación](#️-instalación)
- [Configuración en Home Assistant](#️-configuración-en-home-assistant)
- [Entidades y servicios](#-entidades-y-servicios)
- [Seguridad y privacidad](#-seguridad-y-privacidad)
- [Solución de problemas](#-solución-de-problemas)
- [Límites conocidos](#️-límites-conocidos)
- [Desarrollo y contribución](#‍-desarrollo-y-contribución)
- [Estado del proyecto e inclusión en el catálogo](#️-estado-del-proyecto-e-inclusión-en-el-catálogo)
- [Licencia](#-licencia)

## ✨ Para quién es

Quieres …

- … usar tus dispositivos Tuya con las credenciales de tu **propio proyecto cloud** sin iniciar sesión con una cuenta de app en tiempo de ejecución.
- … ver valores adicionales que la integración oficial no muestra, por ejemplo datos shadow de IoT Core de una wallbox.
- … ajustar la corriente de carga de una wallbox compatible mediante un único punto de datos muy acotado (`x_charge_current`, confirmado por readback).
- … usar una cámara mediante un proxy HLS local que renueva de forma transparente las URL firmadas de Tuya que caducan.
- … disponer de una interfaz completa en alemán **e** inglés, documentación mantenida e ID de entidades estables: las entidades nuevas siempre se añaden.

Si necesitas sobre todo una amplia cobertura de dispositivos con una configuración mínima, la [integración oficial de Tuya](https://www.home-assistant.io/integrations/tuya/) suele ser la mejor opción. Si lo que más te importa son los valores DPS que faltan y las entidades del panel de energía, echa un vistazo a [Xtend Tuya](https://github.com/azerty9971/xtend_tuya).

## 🔀 Comparación con otras integraciones de Tuya

| Criterio | Integración oficial de Tuya | Xtend Tuya | Tuya Project Cloud |
| --- | --- | --- | --- |
| Inicio de sesión en Home Assistant | Código de usuario desde la app, código QR escaneado en la app | Opcionalmente sin credenciales cloud **junto** a la integración oficial; credenciales cloud posibles para cobertura completa | Solo Access ID + Access Secret de tu propio proyecto cloud |
| Cuenta de app necesaria en tiempo de ejecución | Sí (código de usuario/QR) | No si se usan credenciales cloud; si no, cuenta de app | **No.** La cuenta de app se vincula una sola vez en la consola de Tuya |
| Fuente de datos | SDK de Tuya, push de la nube, categorías de dispositivos compatibles | Añade entidades de la integración oficial y lee DP adicionales; según el [README del proyecto](https://github.com/azerty9971/xtend_tuya) usa en parte «hacks» | API Tuya OpenAPI, sondeo en la nube (10–900 s), más shadow de IoT Core |
| Cobertura de dispositivos | Amplia, pero limitada a las categorías del SDK | Muy amplia, incluidos los DP «ocultos» | Dinámica a partir de `status`/`functions` y las propiedades shadow disponibles; los códigos desconocidos nunca se inventan |
| Sensores adicionales | Solo campos informados por el SDK | Muchos, en parte con autocorrección | Sensores shadow según presencia (potencia por fase, temperaturas, última sesión), cuatro códigos de medición verificados con `scale` |
| Thing shadow de IoT Core | No forma parte de la integración | Sí | Sí, con control de corriente de carga confirmado por readback; todos los demás valores de configuración siguen siendo de solo lectura |
| Vista en directo | Sin proxy propio para URL caducadas | Ruta WebRTC/HLS propia, en parte con tokens vinculados al usuario | RTSP para cámaras alimentadas por red, proxy HLS local para cámaras de batería; WebRTC experimental (opt-in) |
| Control local / `local_key` | No | No en la ruta estándar | **No.** Solo nube, sin LAN ni `local_key` |
| UI en alemán e inglés | Sí | Mayormente inglés | DE/EN completo, incluidas ayudas de formulario, iconos, textos de error y documentación |
| Licencia | Apache-2.0 (Home Assistant Core) | GPL-3.0 | MIT |
| Funcionamiento simultáneo | – | Puede funcionar junto a la integración oficial | Sí; el identificador común `tuya` vincula dispositivos desde HA 2026.8 |

**Importante:** Las tres integraciones tienen objetivos distintos. Este proyecto se dirige a usuarios con su propio proyecto cloud de Tuya que quieren entidades interoperables y estables. Si buscas sobre todo «todos los puntos de datos», Xtend Tuya encaja mejor; si quieres la configuración estándar más sencilla, usa la integración oficial. Una correspondencia técnica detallada de las funciones de Xtend está en la [matriz de funciones de Xtend](docs/xtend-feature-matrix.md).

## 📋 Requisitos previos

- Home Assistant **2026.8.0** o posterior. A partir de esta versión, los dispositivos con un identificador `tuya` compartido se muestran de forma fiable como vinculados; `OptionsFlowWithReload` está disponible desde 2025.8. En instalaciones antiguas, la versión 0.4.35 sigue siendo utilizable.
- Una cuenta en la [Tuya Developer Platform](https://platform.tuya.com/) y una cuenta de la app Smart Life o Tuya con al menos un dispositivo.
- Un proyecto cloud con una clave de autorización (Access ID y Access Secret) y servicios API autorizados.
- HACS o el Marketplace de Home Assistant (ambos listan la integración cuando está en el catálogo).

## 🛠️ Tuya Developer Platform: crear el proyecto y vincular la cuenta de la app

Los siguientes pasos se realizan **una sola vez en la consola de Tuya**. En Home Assistant solo introducirás después las credenciales y la región.

### 1. Crear un proyecto cloud

1. Inicia sesión en [platform.tuya.com](https://platform.tuya.com/).
2. Abre **Cloud → Development** en el menú de la izquierda y elige **Create Cloud Project**.
3. Introduce un nombre de proyecto, selecciona **Smart Home** como **Development Method** y elige el **Data Center** que corresponda a tu cuenta de la app.
4. En el asistente de configuración, autoriza los servicios API ofrecidos. En proyectos Smart Home suelen ser *Smart Home Device Management* (o *Smart Home Basic Service*), *IoT Core* y *Device Status Notification*. Los nombres de los menús varían según el tipo de proyecto y la versión de la consola.
5. Abre el proyecto. En la página **Overview** aparecen el **Access ID** (también llamado *Client ID*) y el **Access Secret** (*Client Secret*) bajo **Authorization Key**. Guárdalos con seguridad; esta guía nunca muestra el secreto.

**Determinar la región:** En la app, consulta **Me → Settings → Account and Security → Region**. El data center del proyecto debe coincidir con esa región; de lo contrario, los dispositivos permanecen invisibles. Asignación: China → `cn`, Western America → `us`, Eastern America → `us_east`, Central Europe → `eu`, Western Europe → `eu_west`, India → `in`, Singapore → `sg`.

### 2. Vincular la cuenta de la app al proyecto

1. Abre la pestaña **Devices** del proyecto.
2. Elige **Link Tuya App Account → Add App Account**. Aparece un código QR.
3. Escanea el código QR con la **app Smart Life o Tuya** y confirma el inicio de sesión en la app (*Confirm login*).
4. En la consola, elige el método de vinculación de dispositivos: para un inicio rápido, selecciona **Automatic Link** con los permisos **Read, Write, Manage**. Confirma con **OK**.
5. Comprueba en **All Devices** si tus dispositivos aparecen en la lista. Solo los dispositivos visibles allí son accesibles mediante la OpenAPI.

Una cuenta de app puede vincularse a dos proyectos como máximo. Para un tercer proyecto, primero debes desvincularla de otro. Después de añadir dispositivos nuevos en la app, revisa la lista de dispositivos del proyecto y renueva la vinculación si es necesario.

> **Diferencia con la integración oficial:** Su configuración pide un **User Code** (app: **Me → ⚙ → Account and Security → User Code**) y hace que la app escanee un código QR mostrado por Home Assistant. Esta integración usa **deliberadamente ningún** User Code ni contraseña de la app. Aun así, la vinculación única de la cuenta de la app en la consola de Tuya es necesaria, porque de lo contrario los dispositivos son invisibles para cualquier proyecto cloud.

### 3. Autorizar los servicios API

1. Abre la pestaña **Service API** del proyecto y elige **Go to Authorize**. Alternativamente, abre **Cloud → Cloud Services**, busca el servicio, suscríbete (prueba gratuita si está disponible) y asígnalo al proyecto.
2. Autoriza los servicios que necesites:
   - **Smart Home Device Management** (o *Smart Home Basic Service*): lista de dispositivos, estado y comandos. Sin él, Tuya responde con `28841105`.
   - **IoT Core**: datos del thing shadow, por ejemplo los valores de la wallbox. Sin él, la API shadow deniega el acceso.
   - **IoT Video Live Stream** (en la referencia de la API también *IoT Live Video Stream*): asignación de streams para cámaras.
3. Confirma con **OK**. Los cambios en los servicios API surten efecto en Home Assistant tras recargar la entrada de la integración.

Las APIs de dispositivos, estado y shadow no usan `iot-03` deliberadamente (no autorizado: `28841105`). La ruta WebRTC opcional usa `/v1.0/iot-03/open-hub/access-config` solo para la configuración MQTT; está desactivada por defecto.

## ⬇️ Instalación

### Marketplace / HACS

1. En Home Assistant, abre el **Marketplace** (desde 2026.11) o **HACS → Integraciones**.
2. Busca **Tuya Project Cloud** e instálalo. ¿Todavía no aparece? En HACS elige **Add custom repository**, URL `https://github.com/Ebenhoeh80/tuya_project_cloud`, categoría **Integration**.
3. Reinicia Home Assistant.
4. Ve a **Ajustes → Dispositivos y servicios → Añadir integración → Tuya Project Cloud**.

### Manual

Copia la carpeta `custom_components/tuya_project_cloud` en `/config/custom_components/` y reinicia Home Assistant. Después, añade la entrada de la integración como se describe arriba.

## ⚙️ Configuración en Home Assistant

| Campo | Significado |
| --- | --- |
| Access ID | Access ID / client ID de **Overview → Authorization Key** del proyecto de Tuya |
| Access Secret | El secreto correspondiente; se introduce oculto en el formulario |
| Región | Data center del proyecto: `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

Los valores pegados se recortan; los valores vacíos o con espacios se rechazan antes de la llamada a la nube (`credentials_format`). Si el secreto se ha rotado, usa el flujo de reautenticación de Home Assistant: **Dispositivos y servicios → Tuya Project Cloud → Reauthenticate**.

| Opción | Predeterminado | Efecto |
| --- | --- | --- |
| Intervalo de sondeo | 30 s | Intervalo de sondeo en la nube, 10–900 s. Los valores shadow se actualizan aproximadamente una vez por minuto |
| Leer shadow de IoT Core | activado | Crea los sensores adicionales de la wallbox |
| Plataforma de cámara | activado | Crea las entidades de cámara |
| WebRTC (experimental) | desactivado | Anuncia hooks nativos de WebRTC; Tuya actualmente no responde de forma fiable, HLS sigue siendo la ruta principal |
| Control de corriente de carga | activado | Permite escribir `x_charge_current` mediante la entidad number |
| Usar categorías de entidad | desactivado | Mueve las entidades de configuración/diagnóstico a las secciones correspondientes |
| Normalizar unidades | desactivado | Aplica las unidades y device classes conocidas de Tuya |

Ambas opciones opt-in (`use_entity_categories`, `normalize_units`) están desactivadas por defecto para que los paneles y el historial existentes no cambien en silencio. Al guardar las opciones se recarga la entrada.

## 🧩 Entidades y servicios

La integración crea entidades dinámicamente a partir de los puntos de datos de los dispositivos. La tabla recoge las reglas de detección principales, no cada combinación. Se añaden entidades nuevas; los entity IDs y unique IDs existentes no cambian.

| Plataforma | Detección |
| --- | --- |
| Switch | Functions con `switch`, `onoff`, `power`, `enable`; se mantienen los códigos Boolean y Enum/Integer/String existentes, se excluyen los códigos light y fan |
| Binary sensor | Solo especificaciones de estado Boolean de lectura; se excluyen los switches y sensores existentes. Además, un sensor de diagnóstico `Connectivity` por dispositivo que sigue el indicador en línea del cloud |
| Sensor | Códigos de estado de solo lectura como `battery`, `temperature`, `humidity`; cuatro códigos de medición verificados (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) con `scale` de las especificaciones y unidades fijas |
| Number | Functions Integer con `min`/`max`/`step`; además, el punto de consigna de corriente de carga de la wallbox |
| Select | Functions Enum con al menos dos opciones (modo de grabación, comportamiento al encender); las opciones siempre proceden del dispositivo |
| Light | `switch_led` / `led_switch`, `bright_value` opcional; los rangos Integer válidos normalizan el brillo y los valores de escritura |
| Fan | Categoría `fs`/`fsd`/`fskg`/`ks` o códigos explícitos `fan_switch`, `fan_speed`, `fan_mode`, `windspeed`; rangos y modos de las especificaciones |
| Climate | Categoría `kt`/`ykq`/`hvac` o `temp_set`; modos HVAC/ventilador/preajuste solo de especificaciones Enum reales |
| Cover | Categoría `cl`/`curtain`/`jc` o `control`/`position` |
| Sensor (shadow) | Propiedades `x_*` de IoT Core disponibles: estado de trabajo, tensiones, corrientes, potencia, energía, corriente de carga, firmware, valores por fase, temperaturas, última sesión |
| Cámara | Categorías `sp`, `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` o códigos de estado / functions típicos de IPC que contienen `stream` |

**Wallbox:** La corriente de carga está disponible como entidad number con los niveles que informa el dispositivo (por ejemplo, 6/8/10/13/16 A). Solo se escribe `x_charge_current`, nunca por encima del máximo de la instalación. El readback confirma el cambio de propiedad informado, no el efecto físico durante una carga activa; ese efecto no está verificado. `x_do_charge`, `x_max_current_cfg` y los ajustes de puesta a tierra, NFC y plug-and-charge **nunca** se escriben. Además existe un objetivo y un interruptor de «control de carga promediado» (desactivado por defecto) que alterna entre niveles vecinos cuando un objetivo no se puede alcanzar exactamente. La ruta de código solo está activa durante la carga; «no verificado» se refiere a la falta de verificación física frente a la corriente de fase medida, no a la falta de una ruta de código. No es un controlador de excedente solar.

**Cámara:** Las cámaras alimentadas por red usan RTSP directamente, con renovación proactiva antes de que caduque la URL. Las cámaras de batería funcionan a través del proxy inverso HLS local con una playlist estable. Históricamente, la mirilla de la puerta ha mostrado tanto vídeo visible tras la normalización MIME como, más tarde, de nuevo problemas de spinner de carga; la causa no está aclarada de forma concluyente. El proxy renueva automáticamente la fuente de Tuya; reiniciar el stream ayuda cuando aparece un spinner. La app Smart Life no tiene ningún interruptor ONVIF ni RTSP.

**Servicio:** `tuya_project_cloud.get_device_status` devuelve datos de estado en caché y anonimizados y, opcionalmente, valores shadow. No envía comandos. Los parámetros son `device_id` e `include_shadow`; la respuesta contiene `name`, `online`, `status` y, con `include_shadow`, un objeto adicional `shadow`.

## 🔒 Seguridad y privacidad

- En tiempo de ejecución solo se usan el Access ID y el Access Secret del proyecto: sin contraseña de la app, sin User Code y sin token de usuario.
- Las credenciales se guardan en la entrada de configuración de Home Assistant y no se cifran adicionalmente allí. El secreto se oculta en el formulario.
- Los diagnósticos y el servicio de estado eliminan tokens, secretos, `local_key`, UID, datos de ubicación, URL de streams y `m3u8`; los ID de dispositivo se seudonimizan.
- Las URL de proxy local contienen un token opaco de 144 bits. Funciona como una clave de acceso al directo y no debe compartirse.
- El proxy solo obtiene hosts http(s) públicos, verifica las redirecciones, limita los tamaños de respuesta y establece cabeceras de seguridad. Los nombres DNS resueltos no se vuelven a comprobar.
- El control de la wallbox es una función física: usa automatizaciones con baja frecuencia de escritura y compruébalas durante una carga real.

Detalles: [SECURITY.md](SECURITY.md).

## 🩺 Solución de problemas

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| No hay dispositivos tras la configuración | Cuenta de app no vinculada o región incorrecta | Comprueba **Devices → Link Tuya App Account** en la consola de Tuya; compara la región con la de la app |
| Error `28841105` | Servicio API no autorizado | Comprueba **Service API → Go to Authorize** o **Cloud → Cloud Services** |
| `invalid_auth` | Secreto incorrecto, rotado o con espacios | Reautentica; copia los valores desde la consola y elimina los espacios |
| `cannot_connect` | Región incorrecta o sin conectividad de red | Corrige la región y comprueba que la OpenAPI sea accesible |
| Log: `exceeds 20 pages` | Tuya informa de más de unos 2.000 dispositivos; los que superan ese número no se leen | Reduce el alcance del proyecto; la advertencia no contiene IDs |
| La wallbox muestra `2003` / `2009` | El dispositivo no ofrece los endpoints heredados `/status` y `/functions` | Esperado en dispositivos IoT Core; los sensores shadow siguen funcionando |
| La cámara solo muestra un spinner | Problema de fuente, MIME o playlist de Tuya; históricamente inconsistente | Reinicia el stream; el proxy renueva la fuente. No hay interruptor ONVIF/RTSP en la app |
| El stream termina con `404` | URL firmada de Tuya caducada | El proxy asigna una fuente nueva; reinicia el stream si es necesario |
| Error de WebRTC al iniciar HA | Ruta experimental sin respuesta del dispositivo | Conocido e inofensivo; `enable_webrtc` está desactivado por defecto. Si está activado, desactívalo y usa HLS |
| Cámara con batería: imagen negra mientras la app muestra imagen | La fuente HLS en la nube de algunos modelos con batería devuelve fotogramas negros; la app del fabricante usa un canal peer-to-peer fuera de la API en la nube | No se puede corregir en la integración. Comprueba actualizaciones de firmware y repórtalo en [#20](https://github.com/Ebenhoeh80/tuya_project_cloud/issues/20) |

## ⚠️ Límites conocidos

- Solo sondeo en la nube; sin LAN, sin `local_key`, sin push de Pulsar y sin descubrimiento de dispositivos por MQTT.
- Las APIs de dispositivos, estado y shadow no usan `iot-03` (no autorizado: `28841105`); solo la ruta WebRTC opcional obtiene desde allí su configuración MQTT.
- Los límites de frecuencia de Tuya se aplican por proyecto; los comandos rondan 4 por segundo.
- La escala de los valores shadow `x_*` procede de referencias de la comunidad y no está confirmada por el fabricante. Los tiempos ambiguos y los contadores brutos se omiten.
- WebRTC es experimental y está desactivado por defecto; el proxy HLS sigue siendo la ruta principal efectiva.
- Un protocolo de prueba PTZ completo y el efecto del control de carga promediado durante una carga activa no están verificados.
- Algunos modelos de cámara con batería devuelven fotogramas negros desde la fuente HLS en la nube de Tuya, mientras que la app del fabricante muestra imagen a través de un canal peer-to-peer que la API en la nube no expone. La reproducción HLS en Home Assistant permanece negra en esos modelos; se ha preguntado al fabricante por el firmware y las condiciones de licencia. Los informes se recopilan en [#20](https://github.com/Ebenhoeh80/tuya_project_cloud/issues/20).

## 🧑‍💻 Desarrollo y contribución

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements_test.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check custom_components tests
.venv\Scripts\python -m ruff format --check custom_components tests
```

Antecedentes y decisiones: [arquitectura](docs/architektur.md), [viabilidad](docs/machbarkeit.md), [plan de pruebas de la API](docs/api-testplan.md), [matriz de funciones de Xtend](docs/xtend-feature-matrix.md). Las versiones en alemán están enlazadas desde el [README en alemán](README.de.md).

Notifica los errores y las solicitudes de funciones a través de las [GitHub Issues](https://github.com/Ebenhoeh80/tuya_project_cloud/issues). No publiques credenciales, tokens, URL de streams ni ID de dispositivo sin procesar en logs o capturas de pantalla. Los cambios en la documentación siempre se hacen en alemán **y** en inglés.

## 🗂️ Estado del proyecto e inclusión en el catálogo

La versión actual se resume en el [CHANGELOG.md](CHANGELOG.md). Los requisitos técnicos para la inclusión en el catálogo de HACS/Marketplace se cumplen:

- un repositorio, una integración en `custom_components/tuya_project_cloud/`;
- `hacs.json` y `manifest.json` con `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners` y `categories`;
- `translations/en.json` y `translations/de.json` completos, además de `icons.json`;
- recursos de marca en `custom_components/tuya_project_cloud/brand/`, licencia MIT, descripción del repositorio, topics e issues activadas;
- GitHub Actions para **Hassfest** y **HACS Action** en cada push y pull request;
- releases completas de GitHub con un asset ZIP (`tuya_project_cloud.zip`) y notas de versión en DE/EN; el tag y la versión del manifest coinciden.

La inclusión en sí se realiza mediante un pull request a la lista `integration` de `hacs/default` (orden alfabético) por el propietario del repositorio, con enlaces a las ejecuciones de validación en verde y a la última release. Hasta entonces, la integración se puede instalar como repositorio personalizado.

## 📄 Licencia

MIT – ver [LICENSE](LICENSE).

[badge-hacs]: https://img.shields.io/badge/HACS-Custom-orange.svg
[hacs-action]: https://hacs.xyz/docs/publish/integration/
[badge-release]: https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud
[releases]: https://github.com/Ebenhoeh80/tuya_project_cloud/releases
[badge-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml/badge.svg
[workflow-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml
[badge-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml/badge.svg
[workflow-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml

---

## ❤️ Apoyar este proyecto

<div align="center">

**Desarrollo y mantengo esta integración en mi tiempo libre y asumo yo mismo los costes de desarrollo.**

Si te ahorra tiempo o facilita tu configuración, una pequeña contribución voluntaria ayuda a que el proyecto siga avanzando. Cada aportación es bienvenida.

<a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Patrocinar%20en%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Patrocinar en GitHub" height="42"></a>
<a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Donar%20con%20PayPal-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Donar con PayPal" height="42"></a>
<a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee" height="42"></a>

</div>
