"""Human-readable descriptions for Tuya device categories.

The official Home Assistant Tuya integration stores the raw Tuya category in
``DeviceCategory`` and uses ``product_name``/``product_id`` for the device
registry fields ``model``/``model_id``. This module follows the same category
list but adds a localized label that is visible in Home Assistant itself.

Only public category codes are mapped. No account, device, network or token
values are stored here.
"""

from __future__ import annotations

from typing import Any

from .utils import readable_label

# Codes and English wording follow homeassistant/components/tuya/const.py
# (DeviceCategory, Tuya standard description). German labels are added here.
CATEGORY_LABELS: dict[str, tuple[str, str]] = {
    "amy": ("Massagesessel", "Massage chair"),
    "aqcz": ("Einphasiger Stromzähler", "Single-phase power meter"),
    "bgl": ("Wandheizkessel", "Wall-hung boiler"),
    "bh": ("Wasserkocher", "Smart kettle"),
    "bx": ("Kühlschrank", "Refrigerator"),
    "bxx": ("Tresor", "Safe box"),
    "bzyd": ("Weißrauschmaschine", "White noise machine"),
    "cdsxj": ("Sicherheitskamera", "Security camera"),
    "cjkg": ("Szenenschalter", "Scene switch"),
    "ckmkzq": ("Garagentoröffner", "Garage door opener"),
    "ckqdkg": ("Kartenschalter", "Card switch"),
    "cl": ("Rollladen / Vorhang", "Curtain"),
    "clkg": ("Rollladenschalter", "Curtain switch"),
    "cn": ("Milchspender", "Milk dispenser"),
    "co2bj": ("CO₂-Melder", "CO2 detector"),
    "cobj": ("CO-Melder", "CO detector"),
    "cs": ("Entfeuchter", "Dehumidifier"),
    "cwtswsq": ("Leckerli-Spender für Haustiere", "Pet treat feeder"),
    "cwjwq": ("Geruchsentferner", "Smart Odor Eliminator"),
    "cwwqfsq": ("Ballwurfmaschine für Haustiere", "Pet ball thrower"),
    "cwwsq": ("Futterautomat für Haustiere", "Pet feeder"),
    "cwysj": ("Haustierbrunnen", "Pet fountain"),
    "cz": ("Steckdose", "Socket"),
    "dbl": ("Elektrischer Kamin", "Electric fireplace"),
    "dc": ("Lichterkette", "String lights"),
    "dcl": ("Induktionskochfeld", "Induction cooker"),
    "dd": ("LED-Streifen", "Strip lights"),
    "dghsxj": ("Kamera mit geringem Stromverbrauch", "Low-power camera"),
    "dgnbj": ("Multifunktionsalarm", "Multi-functional alarm"),
    "dj": ("Lampe", "Light"),
    "dlq": ("Leistungsschalter", "Circuit breaker"),
    "dr": ("Elektrische Decke", "Electric blanket"),
    "ds": ("Fernseher", "TV set"),
    "dsd": ("Glühfadenlampe", "Filament light"),
    "fs": ("Ventilator", "Fan"),
    "fsd": ("Deckenventilator mit Licht", "Ceiling fan light"),
    "fskg": ("Ventilator-Wandschalter", "Fan wall switch"),
    "fwd": ("Ambiente-Lampe", "Ambiance light"),
    "ggq": ("Bewässerungsgerät", "Irrigator"),
    "gyd": ("Bewegungsmelder-Lampe", "Motion sensor light"),
    "gyms": ("Geschäftsschloss", "Business lock"),
    "hcdd": ("Laufband-Licht", "Chasing tape light"),
    "hjjcy": ("Luftqualitätsmonitor", "Air quality monitor"),
    "hotelms": ("Hotelschloss", "Hotel lock"),
    "hps": ("Anwesenheitssensor", "Human presence sensor"),
    "hwsb": ("Außengerät", "Outdoor equipment"),
    "hxd": ("Wecklampe", "Wake-up light"),
    "jdcljqr": ("Vorhangroboter", "Curtain robot"),
    "jqbj": ("Formaldehydmelder", "Formaldehyde detector"),
    "js": ("Wasserreiniger", "Water purifier"),
    "jsq": ("Luftbefeuchter", "Humidifier"),
    "jtmsbh": ("Smart-Lock (Keep-Alive)", "Smart lock (keep alive)"),
    "jtmspro": ("Smart-Lock Pro", "Residential lock pro"),
    "jwbj": ("Methanmelder", "Methane detector"),
    "kfj": ("Kaffeemaschine", "Coffee maker"),
    "kg": ("Schalter", "Switch"),
    "kj": ("Luftreiniger", "Air purifier"),
    "kqzg": ("Heißluftfritteuse", "Air fryer"),
    "ks": ("Turmventilator", "Tower fan"),
    "kt": ("Klimaanlage", "Air conditioner"),
    "ktkzq": ("Klimaanlagen-Controller", "Air conditioner controller"),
    "ldcg": ("Helligkeitssensor", "Luminance sensor"),
    "liliao": ("Physiotherapiegerät", "Physiotherapy product"),
    "lyj": ("Wäscheständer", "Drying rack"),
    "mal": ("Alarmzentrale", "Alarm host"),
    "mb": ("Brotbackautomat", "Bread maker"),
    "mbd": ("Unbekannte Leuchte", "Unknown light product"),
    "mc": ("Tür-/Fenstercontroller", "Door/window controller"),
    "mcs": ("Tür-/Fensterkontakt", "Contact sensor"),
    "mg": ("Reisschrank", "Rice cabinet"),
    "mjj": ("Handtuchhalter", "Towel rack"),
    "mk": ("Zutrittskontrolle", "Access control"),
    "ms": ("Smart-Lock", "Residential lock"),
    "ms_category": ("Schlosszubehör", "Lock accessories"),
    "msp": ("Katzen-Toilette", "Cat toilet"),
    "mzj": ("Sous-Vide-Garger", "Sous vide cooker"),
    "nnq": ("Flaschenwärmer", "Bottle warmer"),
    "ntq": ("HVAC-System", "HVAC"),
    "pc": ("Steckdosenleiste", "Power strip"),
    "photolock": ("Audio-/Videoschloss", "Audio and video lock"),
    "pir": ("Bewegungsmelder", "Human motion sensor"),
    "pm2.5": ("PM2,5-Melder", "PM2.5 detector"),
    "qn": ("Heizgerät", "Heater"),
    "qccdz": ("AC-Ladestation", "AC charging station"),
    "qjdcz": ("Gerät mit Lichtfunktion", "Product with light capabilities"),
    "qxj": (
        "Temperatur-/Feuchtigkeitssensor mit Fühler",
        "Temperature and humidity sensor with external probe",
    ),
    "rqbj": ("Gasalarm", "Gas alarm"),
    "rs": ("Warmwasserbereiter", "Water heater"),
    "sb": ("Smartwatch / Fitnessband", "Watch/band"),
    "sd": ("Saugroboter", "Robot vacuum"),
    "sf": ("Sofa", "Sofa"),
    "sfkzq": ("Smart-Wasserhahn", "Smart water timer"),
    "sgbj": ("Sirenenalarm", "Siren alarm"),
    "sj": ("Wassermelder", "Water leak detector"),
    "sjz": ("Elektrischer Schreibtisch", "Electric desk"),
    "sos": ("Notruftaste", "Emergency button"),
    "sp": ("Smart-Kamera", "Smart camera"),
    "sz": ("Smart-Indoor-Garten", "Smart indoor garden"),
    "szjcy": ("Wasserqualitätsmesser", "Water tester"),
    "szjqr": ("Fingerbot", "Fingerbot"),
    "swtz": ("Kochthermometer", "Cooking thermometer"),
    "tdq": ("Dimmer", "Dimmer"),
    "tgkg": ("Dimmschalter", "Dimmer switch"),
    "tgq": ("Dimmer", "Dimmer"),
    "tnq": ("Milchkocher", "Smart milk kettle"),
    "tracker": ("Tracker", "Tracker"),
    "ts": ("Smart-Springseil", "Smart jump rope"),
    "tyd": ("Außenflutlicht", "Outdoor flood light"),
    "tyndj": ("Solarlampe", "Solar light"),
    "tyy": ("Projektor", "Projector"),
    "tzc1": ("Körperfettwaage", "Body fat scale"),
    "videolock": ("Videoschloss", "Lock with camera"),
    "voc": ("VOC-Sensor", "Volatile organic compound sensor"),
    "wg2": ("Gateway-Steuerung", "Gateway control"),
    "wk": ("Thermostat", "Thermostat"),
    "wkcz": (
        "Temperatur-/Feuchtigkeitsschalter",
        "Two-way temperature and humidity switch",
    ),
    "wkf": ("Thermostatisches Heizkörperventil", "Thermostatic radiator valve"),
    "wnykq": ("Infrarot-Fernbedienung", "Smart IR remote"),
    "wsdcg": ("Temperatur-/Feuchtigkeitssensor", "Temperature and humidity sensor"),
    "wxkg": ("Drahtloser Schalter", "Wireless switch"),
    "xdd": ("Deckenlampe", "Ceiling light"),
    "xfj": ("Lüftungsanlage", "Ventilation system"),
    "xnyjcn": ("Mikro-Wechselrichter", "Micro storage inverter"),
    "xxj": ("Duftzerstäuber", "Diffuser"),
    "xy": ("Waschmaschine", "Washing machine"),
    "yb": ("Badezimmerheizung", "Bathroom heater"),
    "yg": ("Badewanne", "Bathtub"),
    "ykq": ("Fernbedienung", "Remote control"),
    "ylcg": ("Drucksensor", "Pressure sensor"),
    "ywbj": ("Rauchmelder", "Smoke alarm"),
    "ywcgq": ("Füllstandssensor", "Tank level sensor"),
    "zd": ("Vibrationssensor", "Vibration sensor"),
    "zndb": ("Smart-Stromzähler", "Smart electricity meter"),
    "znfh": ("Bento-Box", "Bento box"),
    "znjxs": ("Fingerbot", "Fingerbot"),
    "znjdq": ("Leistungsschalter", "Circuit breaker"),
    "znnbq": ("Mikro-Wechselrichter", "Micro inverter"),
    "znrb": ("Pool-Wärmepumpe", "Pool heat pump"),
    "znsb": ("Smart-Wasserzähler", "Smart water meter"),
    "znyh": ("Smart-Pillendose", "Smart pill box"),
    "zwjcy": ("Bodenfeuchtesensor", "Soil sensor"),
}

_FALLBACK = ("Tuya-Gerät", "Tuya device")


def category_description(category: str | None, language: str = "de") -> str:
    """Return a localized description for a Tuya category code."""
    code = str(category or "").strip().lower()
    labels = CATEGORY_LABELS.get(code)
    if labels is None:
        return _FALLBACK[0] if language.lower().startswith("de") else _FALLBACK[1]
    return labels[0] if language.lower().startswith("de") else labels[1]


def describe_device(device: Any, language: str = "de") -> str:
    """Return a short, readable device description for UI and diagnostics."""
    category = category_description(getattr(device, "category", ""), language)
    product_name = readable_label(getattr(device, "product_name", ""))
    if not product_name or product_name.casefold() in category.casefold():
        return category
    return f"{product_name} ({category})"


def device_attributes(device: Any, language: str = "de") -> dict[str, Any]:
    """Return non-sensitive metadata attributes for the device-type sensor."""
    category = str(getattr(device, "category", "") or "")
    product_name = readable_label(getattr(device, "product_name", ""))
    product_id = str(getattr(device, "product_id", "") or "").strip()
    attributes: dict[str, Any] = {
        "category": category,
        "category_description": category_description(category, language),
        "description": describe_device(device, language),
    }
    if product_name:
        attributes["product_name"] = product_name
    if product_id:
        attributes["product_id"] = product_id
    return attributes
