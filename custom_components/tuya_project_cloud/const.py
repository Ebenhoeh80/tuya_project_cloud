"""Constants for the Tuya Project Cloud integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "tuya_project_cloud"

# Shared device-registry identifier used by the original Tuya integration and
# Xtend Tuya. HA lists devices with a common identifier under "Linked devices".
TUYA_DEVICE_DOMAIN = "tuya"

CONF_ACCESS_ID = "access_id"
CONF_ACCESS_SECRET = "access_secret"
CONF_REGION = "region"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_ENABLE_CAMERA = "enable_camera"
CONF_ENABLE_SHADOW = "enable_shadow"
CONF_ENABLE_WEBRTC = "enable_webrtc"
CONF_ENABLE_CHARGE_CONTROL = "enable_charge_control"
CONF_USE_ENTITY_CATEGORIES = "use_entity_categories"
CONF_NORMALIZE_UNITS = "normalize_units"

SERVICE_GET_DEVICE_STATUS = "get_device_status"
ATTR_DEVICE_ID = "device_id"
ATTR_INCLUDE_SHADOW = "include_shadow"

DEFAULT_SCAN_INTERVAL = timedelta(seconds=30)
DEFAULT_ENABLE_CAMERA = True
DEFAULT_ENABLE_SHADOW = True
DEFAULT_USE_ENTITY_CATEGORIES = False
DEFAULT_NORMALIZE_UNITS = False
# Experimental until Tuya reliably answers our IPC offers. Keeping it opt-in
# prevents HA from preferring WebRTC over the working HLS fallback by default.
DEFAULT_ENABLE_WEBRTC = False
DEFAULT_ENABLE_CHARGE_CONTROL = True

# Thing shadow data changes while charging; refresh it slower than DPS status.
SHADOW_REFRESH_INTERVAL = 60

# Legacy functions and specifications that the cloud reports as unsupported are
# requested again only after this interval, not on every status refresh.
UNSUPPORTED_METADATA_RETRY_INTERVAL = 3600
CHARGE_SHADOW_STALE_AFTER = 120.0

# Charge-current control: the only shadow code the integration ever writes.
CHARGE_CURRENT_CODE = "x_charge_current"
CHARGE_LEVELS_CODE = "x_adjust_current"
CHARGE_MAX_CODE = "x_max_current_cfg"
CHARGE_CONFIRM_ATTEMPTS = 8
CHARGE_CONFIRM_INTERVAL = 3.0

# Ordered tuples keep unique IDs stable across restarts when a device exposes
# more than one compatible DPS code.
LIGHT_CODES: tuple[str, ...] = ("switch_led", "led_switch", "light", "switch_light")
CONTROL_CODES: tuple[str, ...] = ("control", "control_2", "switch")

REGIONS = {
    "cn": "https://openapi.tuyacn.com",
    "us": "https://openapi.tuyaus.com",
    "us_east": "https://openapi-ueaz.tuyaus.com",
    "eu": "https://openapi.tuyaeu.com",
    "eu_west": "https://openapi-weaz.tuyaeu.com",
    "in": "https://openapi.tuyain.com",
    "sg": "https://openapi-sg.iotbing.com",
}

# Verified working endpoint families (live 2026-11-27).
ENDPOINT_TOKEN = "/v1.0/token"
ENDPOINT_TOKEN_REFRESH = "/v1.0/token/{refresh_token}"
ENDPOINT_ASSOCIATED_DEVICES = "/v1.0/iot-01/associated-users/devices"
ENDPOINT_PROJECT_DEVICES = "/v1.0/devices"
ENDPOINT_DEVICE_STATUS = "/v1.0/devices/{device_id}/status"
ENDPOINT_DEVICE_FUNCTIONS = "/v1.0/devices/{device_id}/functions"
ENDPOINT_DEVICE_SPECIFICATIONS = "/v1.0/devices/{device_id}/specifications"
ENDPOINT_DEVICE_COMMANDS = "/v1.0/devices/{device_id}/commands"
ENDPOINT_THING_SHADOW = "/v2.0/cloud/thing/{device_id}/shadow/properties"
ENDPOINT_THING_SHADOW_ISSUE = "/v2.0/cloud/thing/{device_id}/shadow/properties/issue"
ENDPOINT_STREAM_ALLOCATE = "/v1.0/devices/{device_id}/stream/actions/allocate"
ENDPOINT_USER_STREAM_ALLOCATE = (
    "/v1.0/users/{uid}/devices/{device_id}/stream/actions/allocate"
)
ENDPOINT_WEBRTC_CONFIG = "/v1.0/devices/{device_id}/webrtc-configs"
# Custom-project tokens (grant_type=1) use the iot-03 open-hub endpoint.
ENDPOINT_MQTT_CONFIG = "/v1.0/iot-03/open-hub/access-config"

# WebRTC signalling for Tuya IPC cameras runs over the project's MQTT hub.
WEBRTC_MQTT_TOPICS = "ipc"
WEBRTC_MQTT_KEEPALIVE = 60
# An active WebRTC session without any MQTT traffic for this long means the
# connection is stalled, although paho still reports it as connected.
WEBRTC_MQTT_STALL_TIMEOUT = 120.0
WEBRTC_CONFIG_TTL = 300
WEBRTC_SESSION_TTL = 600
WEBRTC_ANSWER_WAIT = 5.0
# Tuya's MQTT hub can take ~15 s to answer the CONNECT on a cold start.
WEBRTC_MQTT_CONNECT_TIMEOUT = 30.0
WEBRTC_PUBLISH_TIMEOUT = 10.0
WEBRTC_PROTOCOL = 302
WEBRTC_RESOLUTION_PROTOCOL = 312
WEBRTC_MODE = "webrtc"

PLATFORMS = (
    "switch",
    "binary_sensor",
    "sensor",
    "number",
    "select",
    "light",
    "fan",
    "climate",
    "cover",
    "camera",
    "event",
)

# Error codes observed or documented.
ERR_SIGN_INVALID = "sign invalid"
ERR_TOKEN_INVALID = 1010
ERR_ACCESS_TOKEN_EXPIRED = 1011
ERR_NO_PERMISSION = 1106
# IoT Core-only devices reject the legacy device endpoints but serve the thing
# shadow normally. They are expected, not failures.
ERR_FUNCTION_NOT_SUPPORTED = 2003
ERR_DEVICE_NOT_SUPPORTED = 2009
ERR_API_NOT_AUTHORIZED = 28841105

ISSUE_AUTH_FAILED = "auth_failed"
ISSUE_API_NOT_AUTHORIZED = "api_not_authorized"
ISSUE_COMMAND_NOT_AUTHORIZED = "command_not_authorized"
ISSUE_IOT_CORE_NOT_AUTHORIZED = "iot_core_not_authorized"
ISSUE_REGION_MISMATCH = "region_mismatch"
